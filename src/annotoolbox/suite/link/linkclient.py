"""The live link's transport on the Toolbox's side: the pipe, the handshake, requests with timeouts, events, reconnect.

``CPipeLink`` is a ``livelink.CLiveLink`` over a ``IChannel`` (the named pipe of the running game, or any other byte
channel: tests use a socket). ``connect_game`` reads the session file and returns a connected link; it is registered as
the Toolbox's connector, and ``CAutoConnect`` retries it every few seconds so a game started later is found and a lost
one is found again. The messages and the framing are ``linkprotocol``. docs/guides/live-link.md sections 3 and 8.
"""

from __future__ import annotations

import itertools
import logging
import os
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Protocol

from ...infra.i18n import tr
from ...modloader import loadlog
from ...sources import gametree
from ..apps import features
from . import linkprotocol as proto
from . import linkscenes, livelink
from .livelink import SLinkStatus, SReply, SSent

log = logging.getLogger(__name__)

CLIENT = {"name": "anno-toolbox", "version": "1"}
REQUEST_TIMEOUT = 10.0  # seconds a request may wait for its answer
RELOAD_TIMEOUT = 180.0  # a reload answers after the game's confirmation: a big mod's pass takes half a minute
HANDSHAKE_TIMEOUT = 5.0
PING_AFTER = 15.0  # idle seconds before a ping
PING_WAIT = 8.0  # seconds a ping may stay unanswered before the link counts as lost
POLL = 0.005  # seconds between looks at an idle pipe
RETRY = 3.0  # seconds between CAutoConnect's attempts


class CChannelClosed(OSError):
    """The other end is gone (or the channel was closed here)."""


class IChannel(Protocol):
    """A byte stream both ends can use from two threads (one reading, any writing)."""

    def read(self, timeout_s: float) -> bytes:
        """Up to a buffer of bytes; ``b""`` when none came within ``timeout_s``; ``CChannelClosed`` at the end."""

    def write(self, data: bytes) -> None: ...

    def close(self) -> None: ...


class IPipeCalls(Protocol):
    """What ``CPipeChannel`` asks of the system for a handle (a test stands in for it)."""

    def available(self, handle: int) -> int | None:
        """The bytes that wait to be read, without waiting; None when the pipe is broken."""

    def read(self, handle: int, count: int) -> bytes | None: ...

    def write(self, handle: int, data: bytes) -> bool: ...

    def close(self, handle: int) -> None: ...


class CWin32Pipe:
    """``IPipeCalls`` on kernel32."""

    def __init__(self) -> None:
        import ctypes
        from ctypes import wintypes

        self._m_byref, self._m_buffer, self._m_dword = ctypes.byref, ctypes.create_string_buffer, wintypes.DWORD
        self._m_kernel = kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        count = ctypes.POINTER(wintypes.DWORD)
        kernel.PeekNamedPipe.argtypes = [
            wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD, wintypes.LPVOID, count, wintypes.LPVOID,
        ]  # fmt: skip
        kernel.ReadFile.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD, count, wintypes.LPVOID]
        kernel.WriteFile.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, wintypes.DWORD, count, wintypes.LPVOID]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.CreateFileW.restype = wintypes.HANDLE
        kernel.CreateFileW.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
            wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
        ]  # fmt: skip

    def open(self, name: str) -> int:
        """The pipe ``name`` opened as a client; ``CChannelClosed`` when there is none."""
        import ctypes
        from ctypes import wintypes

        generic_read_write, open_existing = 0xC0000000, 3
        # SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION: the game may learn who we are, never act as us
        flags = 0x00100000 | 0x00010000
        handle = self._m_kernel.CreateFileW(name, generic_read_write, 0, None, open_existing, flags, None)
        if handle in (None, wintypes.HANDLE(-1).value):
            raise CChannelClosed(f"cannot open {name}: error {ctypes.get_last_error()}")
        return handle

    def available(self, handle: int) -> int | None:
        left = self._m_dword(0)
        succeeded = self._m_kernel.PeekNamedPipe(handle, None, 0, None, self._m_byref(left), None)
        return left.value if succeeded else None

    def read(self, handle: int, count: int) -> bytes | None:
        buffer, got = self._m_buffer(count), self._m_dword(0)
        succeeded = self._m_kernel.ReadFile(handle, buffer, count, self._m_byref(got), None)
        return buffer.raw[: got.value] if succeeded else None

    def write(self, handle: int, data: bytes) -> bool:
        written = self._m_dword(0)
        return bool(self._m_kernel.WriteFile(handle, data, len(data), self._m_byref(written), None))

    def close(self, handle: int) -> None:
        self._m_kernel.CloseHandle(handle)


class CPipeChannel:
    """A Windows named pipe as a ``IChannel``. A pipe handle opened without overlapped I/O serialises its calls, so a
    read waiting in one thread would block every write: the reader asks how many bytes are there first and reads only
    those, which never waits (``POLL`` seconds is the latency of an idle pipe). ``close`` waits for the call that is
    under way: a closed handle's number is given out again, and a late read would take another object's bytes."""

    def __init__(self, handle: int, calls: IPipeCalls | None = None) -> None:
        self._m_handle = handle
        self._m_calls = calls or CWin32Pipe()
        self._m_write_lock = threading.Lock()
        self._m_read_lock = threading.Lock()  # held for a look and the read after it, never while waiting
        self._m_is_closed = False

    @classmethod
    def connect(cls, name: str) -> CPipeChannel:
        """Open the pipe ``name`` as a client; ``CChannelClosed`` when there is none (the game is not running)."""
        calls = CWin32Pipe()
        return cls(calls.open(name), calls)

    def read(self, timeout_s: float) -> bytes:
        deadline = time.monotonic() + timeout_s
        while True:
            data = self._read_ready()
            if data:
                return data
            if time.monotonic() >= deadline:
                return b""
            time.sleep(POLL)

    def _read_ready(self) -> bytes:
        """The bytes that are there now (``b""`` for none); ``CChannelClosed`` once closed, here or by the game."""
        with self._m_read_lock:
            if self._m_is_closed:
                raise CChannelClosed("the pipe is closed")
            ready = self._m_calls.available(self._m_handle)
            if ready is None:
                raise CChannelClosed("the pipe is closed by the other end")
            if not ready:
                return b""
            data = self._m_calls.read(self._m_handle, min(ready, 1 << 16))
            if data is None:
                raise CChannelClosed("the pipe broke while reading")
            return data

    def write(self, data: bytes) -> None:
        with self._m_write_lock:
            if self._m_is_closed:
                raise CChannelClosed("the pipe is closed")
            if not self._m_calls.write(self._m_handle, data):
                raise CChannelClosed("the pipe broke while writing")

    def close(self) -> None:
        with self._m_write_lock, self._m_read_lock:
            if not self._m_is_closed:
                self._m_is_closed = True
                self._m_calls.close(self._m_handle)


@dataclass
class _SPending:
    done: threading.Event = field(default_factory=threading.Event)
    reply: SReply | None = None


class CPipeLink(livelink.CLiveLink):
    """A link to one running game over a ``IChannel``. ``open`` does the handshake and starts the reader thread; the
    request methods are the interface's. The reader emits the game's events on its own thread."""

    def __init__(self, channel: IChannel) -> None:
        super().__init__()
        self._m_channel = channel
        self._m_ids = itertools.count(1)
        self._m_pending: dict[int, _SPending] = {}
        self._m_lock = threading.Lock()
        self._m_reader: threading.Thread | None = None
        self.m_mods: list[dict] = []  # the enabled mods the game named: {"id", "folder"}
        self.m_mods_dir: Path | None = None  # where the game's mod loader writes its log (Anno 117)
        self.m_welcome: dict = {}
        self._m_last_rx = time.monotonic()
        self._m_early: list[dict] = []  # frames read past the one the handshake wanted

    # connecting

    def open(self, session: proto.SSessionInfo, timeout_s: float = HANDSHAKE_TIMEOUT) -> bool:
        """Do the handshake (the game's challenge, our proof, the game's proof of the token in turn); True when the link
        is up. On any failure the channel is closed and the status stays not connected."""
        try:
            reader = proto.CFrameReader()
            first = self._next_frame(reader, timeout_s)
            challenge = first.get("challenge")
            if first.get("protocol") != proto.PROTOCOL or not isinstance(challenge, str):
                raise proto.CFrameError("not the live link's greeting")
            nonce = proto.new_secret()
            hello_arguments = {
                "protocol": proto.PROTOCOL,
                "client": CLIENT,
                "nonce": nonce,
                "proof": proto.proof(session.token, "client", challenge),
            }
            self._m_channel.write(proto.encode_frame(proto.request_frame(0, "hello", hello_arguments)))
            answer = self._next_frame(reader, timeout_s)
            data = _object(answer.get("data"))
            if answer.get("status") != livelink.OK or not proto.verify(session.token, "game", nonce, data.get("proof")):
                raise proto.CFrameError(answer.get("message") or "the game refused the handshake")
            if (
                session.game and data.get("game") != session.game
            ):  # the welcome names the game: it must be the session's
                raise proto.CFrameError(f"the session file says {session.game}, the game says {data.get('game')!r}")
        except (OSError, proto.CFrameError) as error:
            log.info("live link: no handshake: %s", error)
            self._m_channel.close()
            return False
        self.m_welcome = data
        self.m_mods = [mod for mod in _array(data.get("mods")) if isinstance(mod, dict)]
        known = {*livelink.CAPABILITIES, *features.extensions(features.LINK_KINDS).values()}
        kinds = frozenset(k for k in _array(data.get("kinds")) if isinstance(k, str) and k in known)
        self._m_reader = threading.Thread(target=self._read_loop, args=(reader,), name="live-link", daemon=True)
        self._m_reader.start()
        self.set_status(SLinkStatus(True, str(data.get("game", "")), str(data.get("build", "")), kinds))
        self.subscribe([livelink.SELECTION, livelink.RELOAD, livelink.SESSION_EVENT])
        return True

    def close(self) -> None:
        """Say goodbye and drop the link (the game closes the pipe on its side too)."""
        if self.connected:
            self._send(proto.request_frame(next(self._m_ids), "bye", {}))
        self._lost("closed")

    # the transport

    def _transmit(self, request: SSent) -> SReply:
        request = SSent(request.name, self._with_effect_files(request))
        if request.name == "reload.scenes":
            request = SSent(request.name, self._with_scene_states(request.args))
            if not request.args.get("states"):
                return SReply(livelink.SKIPPED, tr("common.no_ui_state_game_shows"))
        paths = request.args.get("paths")
        if request.name in proto.CHUNKED and isinstance(paths, list) and len(paths) > proto.MAX_PATHS:
            step = (
                proto.MAX_PATHS
            )  # a first install names thousands of files: the game takes a request's worth at a time
            parts = [{**request.args, "paths": paths[i : i + step]} for i in range(0, len(paths), step)]
            return self._say_no_mod(request.name, _merge([self._exchange(SSent(request.name, part)) for part in parts]))
        return self._say_no_mod(request.name, self._exchange(request))

    def _say_no_mod(self, name: str, reply: SReply) -> SReply:
        """A reload the game did not take, said plainly when its loader's log says no mod is enabled: the loader then
        writes no end line, and the game's reason would be that it did not run the pass."""
        is_mod_reload = name.startswith("reload.") and name != "reload.session"
        if not is_mod_reload or reply.status not in (livelink.SKIPPED, livelink.REFUSED) or self.m_mods_dir is None:
            return reply
        found = loadlog.read_log(self.m_mods_dir)
        if found is None or found.enabled != 0:
            return reply
        return SReply(reply.status, tr("common.no_mod_enabled_nothing_reload"), reply.data)

    def _exchange(self, request: SSent) -> SReply:
        why = proto.check_request(request.name, request.args)
        if why:
            return SReply(livelink.REFUSED, why)
        slot = _SPending()
        request_id = next(self._m_ids)
        with self._m_lock:
            self._m_pending[request_id] = slot
        try:
            self._m_channel.write(proto.encode_frame(proto.request_frame(request_id, request.name, request.args)))
        except (OSError, proto.CFrameError) as error:
            self._forget(request_id)
            self._lost(str(error))
            return SReply(livelink.NOT_CONNECTED, tr("common.game_link_not_connected_lower"))
        is_long = request.name.startswith("reload.") or request.name in proto.LONG_REQUESTS
        limit_s = RELOAD_TIMEOUT if is_long else REQUEST_TIMEOUT
        limit_s += request.args.get("delay_ms", 0) / 1000  # a request with a delay answers after it
        if not slot.done.wait(limit_s):
            self._forget(request_id)
            return SReply(livelink.UNAVAILABLE, tr("common.game_not_answer_s", seconds=int(limit_s)))
        return slot.reply or SReply(livelink.NOT_CONNECTED, tr("common.game_link_not_connected_lower"))

    def _with_effect_files(self, request: SSent) -> dict:
        """An include named for an effect reload becomes the effect files that include it."""
        arguments = request.args
        if request.name != "reload.effects" or not any(path.endswith(".fxh") for path in arguments.get("paths", [])):
            return arguments
        folder = next(
            (mod["folder"] for mod in self.m_mods if mod.get("id") == arguments.get("mod") and "folder" in mod), None
        )
        paths = [path for path in arguments["paths"] if not path.endswith(".fxh")]
        if folder:
            paths += proto.effects_including(
                Path(folder), [path for path in arguments["paths"] if path.endswith(".fxh")]
            )
        return {**arguments, "paths": list(dict.fromkeys(paths))}

    @staticmethod
    def _with_scene_states(arguments: dict) -> dict:
        """The UI states whose scenes show the changed files (``suite/link/linkscenes``), added to the request."""
        states = list(dict.fromkeys([*arguments.get("states", []), *linkscenes.states_for(arguments.get("paths", []))]))
        return {**arguments, "states": states}

    def _send(self, message: dict) -> None:
        try:
            self._m_channel.write(proto.encode_frame(message))
        except (OSError, proto.CFrameError):
            pass

    def _next_frame(self, reader: proto.CFrameReader, timeout_s: float) -> dict:
        deadline = time.monotonic() + timeout_s
        while not self._m_early and time.monotonic() < deadline:
            self._m_early.extend(reader.feed(self._m_channel.read(min(0.2, timeout_s))))
        if not self._m_early:
            raise proto.CFrameError("the game did not answer in time")
        return self._m_early.pop(0)

    def _read_loop(self, reader: proto.CFrameReader) -> None:
        ping_sent = 0.0
        try:
            for frame in self._m_early:  # sent in the same read as the welcome
                self._frame(frame)
            self._m_early.clear()
            while True:
                data = self._m_channel.read(0.25)
                now = time.monotonic()
                if data:
                    self._m_last_rx, ping_sent = now, 0.0
                    for frame in reader.feed(data):
                        self._frame(frame)
                elif ping_sent and now - ping_sent > PING_WAIT:
                    raise CChannelClosed("no answer to a ping")
                elif not ping_sent and now - self._m_last_rx > PING_AFTER:
                    ping_sent = now
                    self._send(proto.request_frame(next(self._m_ids), "ping", {}))
        except (OSError, proto.CFrameError) as error:
            self._lost(str(error))
        except Exception as error:  # a reader that ended any other way must not leave the link "connected"
            log.exception("live link: the reader failed")
            self._lost(str(error))

    def _frame(self, frame: dict) -> None:
        """One frame of the game: an event to the handlers, an answer to the request that waits for it. A frame of
        another shape (an id that is no number, data that is no object) is dropped, never the reader's end."""
        data = _object(frame.get("data"))
        if "event" in frame:
            if frame["event"] == livelink.STALLED:
                self._note(tr("common.game_seems_hang_asset_load"))
            self.emit(str(frame["event"]), data)
            return
        self._note("")  # the game answers: it lives
        request_id = frame.get("id")
        with self._m_lock:
            slot = self._m_pending.pop(request_id, None) if isinstance(request_id, int) else None
        if slot is not None:
            slot.reply = SReply(str(frame.get("status", proto.ERROR)), str(frame.get("message", "")), data)
            slot.done.set()

    def _note(self, text: str) -> None:
        """Put the game's warning after the connection in the status (empty: take it away)."""
        status = self.status()
        if status.is_connected and status.note != text:
            self.set_status(replace(status, note=text))

    def _forget(self, request_id: int) -> None:
        with self._m_lock:
            self._m_pending.pop(request_id, None)

    def _lost(self, why: str) -> None:
        """The link ended: every waiting request is answered, the channel closed, the status not connected."""
        was = self.connected
        self._m_channel.close()
        with self._m_lock:
            waiting, self._m_pending = list(self._m_pending.values()), {}
        for slot in waiting:
            slot.reply = SReply(livelink.NOT_CONNECTED, tr("common.game_link_not_connected_lower"))
            slot.done.set()
        if was:
            log.info("live link lost: %s", why)
            self.set_status(SLinkStatus())


def _object(value: object) -> dict:
    """``value`` when it is a JSON object, else an empty one (what the game sends is never trusted to have a shape)."""
    return value if isinstance(value, dict) else {}


def _array(value: object) -> list:
    return value if isinstance(value, list) else []


def _merge(replies: list[SReply]) -> SReply:
    """One answer for the parts of a long request: the first that was not taken decides the status, what the parts
    report (``needs`` per path, ``files``) is put together."""
    failed = next((candidate for candidate in replies if not candidate.is_ok), None)
    lead = failed or replies[-1]
    data: dict = {}
    for reply in replies:
        for key, value in reply.data.items():
            if isinstance(value, dict):
                data.setdefault(key, {}).update(value)
            elif isinstance(value, list):
                data.setdefault(key, []).extend(value)
            else:
                data[key] = value
    return SReply(lead.status, lead.message, data)


# finding the game


def connect_game(
    user_dir: Path | None = None,
    opener: Callable[[str], IChannel] | None = None,
    game: str = "",
    local_dir: Path | None = None,
) -> livelink.CLiveLink | None:
    """The connector: read the session file of ``game`` (none: of each of ``LINK_GAMES`` in turn, the first that
    answers wins; ``user_dir`` and ``local_dir``, a test's, belong to the one game named or Anno 117), open its pipe,
    do the handshake;
    None when no game answers (and with the default pipe opener always off Windows: ``supported``)."""
    if opener is None:
        if not supported():
            return None
        opener = CPipeChannel.connect
    for each in (game,) if game else (proto.DEFAULT_GAME,) if user_dir else proto.LINK_GAMES:
        link = _connect_one(each, user_dir, opener, local_dir)
        if link is not None:
            return link
    return None


def _connect_one(
    game: str, user_dir: Path | None, opener: Callable[[str], IChannel], local_dir: Path | None
) -> livelink.CLiveLink | None:
    session = proto.read_session(user_dir, game, local_dir)
    if session is None:
        return None
    try:
        channel = opener(session.pipe)
    except OSError:
        return None  # a session file left by a game that crashed: no pipe behind it
    link = CPipeLink(channel)
    if game == proto.DEFAULT_GAME:
        link.m_mods_dir = (user_dir or gametree.user_dir(game)) / "mods"
    return link if link.open(session) else None


class CAutoConnect:
    """Tries the registered connectors every ``RETRY`` seconds while the Toolbox has no game connected, so a game that
    starts later is found, and one that was lost is found again. One daemon thread; ``stop`` ends it."""

    def __init__(self, interval_s: float = RETRY) -> None:
        self._m_interval_s = interval_s
        self._m_stop = threading.Event()
        self._m_thread = threading.Thread(target=self._run, name="live-link-connect", daemon=True)

    def start(self) -> CAutoConnect:
        self._m_thread.start()
        return self

    def stop(self) -> None:
        self._m_stop.set()

    def _run(self) -> None:
        while not self._m_stop.wait(self._m_interval_s):
            if not livelink.current().connected:
                try:
                    livelink.connect()
                except Exception:
                    log.exception("live link: a connector failed")


def supported() -> bool:
    """Whether the live link can run here: its transport is a Windows named pipe, so only on Windows (docs/linux.md
    section 5: the link is off in the Toolbox on Linux)."""
    return os.name == "nt"


def autoconnect() -> CAutoConnect | None:
    """Start the retry thread for the Toolbox's window; None when ``ANNO_LIVE_LINK=0`` (a machine or a test that must
    not look for a game) or the link is not supported here (``supported``)."""
    if os.environ.get("ANNO_LIVE_LINK", "1") == "0" or not supported():
        return None
    return CAutoConnect().start()


def _register() -> None:
    """Make ``connect_game`` the Toolbox's connector (once)."""
    livelink.register_connector(connect_game)


_register()
