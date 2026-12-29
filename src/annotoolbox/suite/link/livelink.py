"""The live link's client interface (no transport): typed requests, events, the registry of the one link.

``CLiveLink`` has a method per request (``files_changed``, ``reload``, ``select``, ``jump``, ``read``, ``subscribe``)
and an ``on_*`` per event; every answer is a ``SReply``. Not connected, it answers ``NOT_CONNECTED`` with the manual
route as the message. The transport is the extension point ``register_connector``; ``current``/``use`` are the
registry. docs/guides/live-link.md, "Toolbox side".
"""

from __future__ import annotations

import logging
import re
from collections import deque
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from ...infra.i18n import N_, tr

log = logging.getLogger(__name__)

# What can be reloaded (``reload.<kind>``; docs/guides/live-link.md section 4).
ASSETS, TEXTS, SCENES, AMBIENT = "assets", "texts", "scenes", "ambient"
MODELS, EFFECTS, BANKS, SESSION = "models", "effects", "banks", "session"
KINDS = (ASSETS, TEXTS, SCENES, AMBIENT, MODELS, EFFECTS, BANKS, SESSION)
DEBUG = "debug"  # not a reload: a game that takes the console commands says so in its welcome (live_link_commands=1)
VALUES = "values"  # not a reload: a game that answers ``ui.values`` (the live widget values) says so in its welcome
FOLLOW = "follow"  # not a reload: a game that sends the ``ui.scene`` event says so in its welcome
CAPABILITIES = (*KINDS, DEBUG, VALUES, FOLLOW)  # what a welcome may list; ``features.LINK_KINDS`` adds more

# The events of the game and the topics ``subscribe`` takes for them.
SELECTION, EDIT_REQUEST, RELOAD, SESSION_EVENT, LOG = "selection", "edit.request", "reload", "session", "log"
SCENE = "ui.scene"  # a UI scene opened or closed (docs/guides/live-link.md section 18); also its topic
STALLED = "stalled"  # the game drew no UI frame for a long while after an asset request (always sent, no topic)
EVENTS = (SELECTION, EDIT_REQUEST, RELOAD, SESSION_EVENT, LOG, SCENE, STALLED)

# The answers (``SReply.status``).
OK, DONE, SKIPPED, BUSY, UNAVAILABLE, REFUSED, NOT_CONNECTED = (
    "ok", "done", "skipped", "busy", "unavailable", "refused", "not connected",
)  # fmt: skip

# What a modder does without the link, per kind (docs/guides/live-link.md sections 1 and 6).
MANUAL = {
    ASSETS: N_("common.press_shift_plus_f3_game"),
    TEXTS: N_("common.press_shift_plus_f3_game"),
    SCENES: N_("common.restart_game"),
    AMBIENT: N_("common.restart_game"),
    MODELS: N_("common.restart_game_switch_live_reload"),
    EFFECTS: N_("common.restart_game_switch_live_reload"),
    BANKS: N_("common.restart_game"),
    SESSION: N_("common.save_game_load_again"),
}
# The manual route of the other games (``manual``): Anno 1800 has the mod list at its title screen, Anno 2205 a data
# reload a key can be bound to (neither is tried in the game yet); everything else is a restart or a save and load.
_ASSETS_1800, _ASSETS_2205 = N_("common.manual_1800_mod_list"), N_("common.manual_2205_data_reload")
_RESTART, _RELOAD_SAVE = N_("common.restart_game"), N_("common.save_game_load_again")
MANUAL_OTHER = {
    "anno1800": {ASSETS: _ASSETS_1800, TEXTS: _ASSETS_1800},
    "anno2205": {ASSETS: _ASSETS_2205, TEXTS: _ASSETS_2205},
}
# What an asset reload cannot do and what makes it safer (docs/guides/live-link.md section 5, "Asset reloads").
STALE_NOTE = N_("common.objects_already_placed_keep_data")
PAUSE_NOTE = N_("common.session_game_paused_reload_set")
DEBUG_OFF = N_("common.game_takes_no_debug_commands")
VALUES_OFF = N_("common.game_gives_no_live_values")
TEXTURE_NOTE = N_("common.changed_texture_shows_after_shift")

_SAFE = re.compile(r"[A-Za-z0-9_./-]+")


def game_name(game: str) -> str:
    """The name the Toolbox shows for a game key (``anno1800``: "Anno 1800"); the key itself for one it does not know."""
    from ...othergames import installs

    record = installs.GAMES.get(game)
    return record.name if record else game


def manual(kind: str, game: str = "") -> str:
    """What a modder does by hand for the reload ``kind`` in ``game`` (none: Anno 117), in the interface language."""
    if game in MANUAL_OTHER:
        return tr(MANUAL_OTHER[game].get(kind) or (_RELOAD_SAVE if kind == SESSION else _RESTART))
    return tr(MANUAL.get(kind, _RESTART))


@dataclass(frozen=True)
class SReply:
    """The answer to one request: ``status`` (one of the constants above), a sentence for the modder, the data."""

    status: str
    message: str = ""
    data: dict = field(default_factory=dict)

    @property
    def is_ok(self) -> bool:
        return self.status in (OK, DONE)

    @property
    def sent(self) -> bool:
        """Whether the request reached a game (a refusal before sending and a missing link did not)."""
        return self.status not in (NOT_CONNECTED, REFUSED)


@dataclass(frozen=True)
class SSent:
    """One request as it goes (or would go) to the game: the protocol's name and its arguments."""

    name: str
    args: dict


@dataclass(frozen=True)
class SLinkStatus:
    """What the Toolbox's window shows: whether a game is connected, which one, its build and the reload kinds it takes."""

    is_connected: bool = False
    game: str = ""
    build: str = ""
    kinds: frozenset[str] = frozenset()
    note: str = ""  # a warning from the game (it seems to hang), shown after the connection until the next answer

    @property
    def text(self) -> str:
        if not self.is_connected:
            return tr("common.game_link_not_connected")
        name = game_name(self.game)
        text = (
            tr("common.game_link_linked_build", game=name, build=self.build)
            if self.build
            else tr("common.game_link_linked", game=name)
        )
        return f"{text} - {self.note}" if self.note else text


def check_paths(paths: Iterable[str]) -> str:
    """ "" when every path is relative to a mod folder and made of safe characters, else why not (the link's own rule
    before anything is sent: docs/guides/live-link.md section 5)."""
    for path in paths:
        if not _SAFE.fullmatch(path) or path.startswith(("/", "./")) or ".." in path.split("/") or ":" in path:
            return tr("common.not_path_inside_mods_folder", path=repr(path))
    return ""


class CLiveLink:
    """The interface. A transport subclasses it and sets ``_transmit`` (and ``set_status``); everything else is here.

    Methods are safe to call from any thread; events arrive on the transport's thread, so a window marshals them
    (a Qt signal) before it touches widgets.
    """

    def __init__(self) -> None:
        self._m_status = SLinkStatus()
        self._m_handlers: dict[str, list[Callable]] = {name: [] for name in EVENTS}
        self._m_status_handlers: list[Callable[[SLinkStatus], None]] = []
        self.m_sent: deque[SSent] = deque(maxlen=500)  # what was sent, or would have been (not connected)

    # status and capabilities
    def status(self) -> SLinkStatus:
        return self._m_status

    @property
    def connected(self) -> bool:
        return self._m_status.is_connected

    def supports(self, kind: str) -> bool:
        """Whether the connected game takes ``reload(kind)``; False when not connected."""
        return self._m_status.is_connected and kind in self._m_status.kinds

    def capabilities(self) -> frozenset[str]:
        return self._m_status.kinds if self._m_status.is_connected else frozenset()

    def set_status(self, status: SLinkStatus) -> None:
        """For a transport: the connection changed (connected, lost, a new game build)."""
        self._m_status = status
        for handler in list(self._m_status_handlers):
            handler(status)

    def on_status(self, handler: Callable[[SLinkStatus], None]) -> Callable[[], None]:
        return _add(self._m_status_handlers, handler)

    # requests (docs/guides/live-link.md section 4)
    def files_changed(self, paths: Iterable[str], mod: str = "") -> SReply:
        """The mod's files at ``paths`` (relative to its folder) were written; the answer says what each needs."""
        paths = list(paths)
        return self._request("files.changed", _given(mod=mod or None, paths=paths), paths)  # no mod: none on the wire

    def reload(self, kind: str, paths: Iterable[str] = (), mod: str = "", **arguments) -> SReply:
        """Ask for the reload ``kind`` (``KINDS``); ``paths`` for models, effects and scenes, ``banks`` and ``mode``
        (``full`` or ``rebuild``, for assets) in ``args``."""
        if kind not in KINDS:
            raise ValueError(f"unknown reload kind {kind!r}")
        paths = list(paths)
        if (
            kind == BANKS and paths and "banks" not in arguments
        ):  # a bank is named, not placed: its file's name is its name
            names = sorted({PurePosixPath(path).stem for path in paths if path.lower().endswith(".bnk")})
            if not names:
                return SReply(REFUSED, tr("common.sound_file_reloads_bank_name"))
            arguments = {**arguments, "banks": names}
            paths = []
            body = {**arguments, **({"mod": mod} if mod else {})}
        else:
            body = {
                **arguments,
                **(_given(mod=mod or None, paths=paths) if paths else {}),
            }  # an asset reload names no mod
        return self._request(f"reload.{kind}", body, paths, kind)

    def select(self, guid: int | None = None, object: int | None = None) -> SReply:
        """Select an object of the game: ``object`` an object id, or ``guid`` the first (next) object of an asset."""
        return self._request("select", _given(guid=guid, object=object))

    def jump(self, object: int | None = None, session: str = "", position: tuple | None = None) -> SReply:
        """Move the camera to an object, or to a ``position`` in a ``session``."""
        where = list(position) if position is not None else None  # a list is what the wire carries
        return self._request("jump", _given(object=object, session=session or None, position=where))

    def read(self, guid: int | None = None, fields: Iterable[str] = (), object: int | None = None) -> SReply:
        """The values the game holds now: ``fields`` (value paths such as ``Building/BuildCost``) of an asset
        ``guid``, or of an ``object``; they come back in ``SReply.data``."""
        fields = list(fields)
        return self._request("read", _given(guid=guid, object=object, fields=fields), fields)

    def ui_values(self, states: Iterable[str], file: str = "") -> SReply:
        """What the widgets of an open UI scene show now (docs/guides/live-link.md section 17): of the UI ``states`` whose
        scene is open, the widgets of the widget file whose GUID is ``file`` (none: the scene file's own widgets).
        ``SReply.data["scenes"]`` holds per scene its ``state`` and ``widgets``, each with ``guid``, ``crc``, ``name``,
        ``visible`` and, where it shows one, ``text``, ``image`` and ``values`` (its own properties by UniqueId)."""
        states = list(states)
        if not states:
            return SReply(REFUSED, tr("common.no_ui_state_shows_file"))
        if self.connected and not self.supports(VALUES):
            return SReply(UNAVAILABLE, tr(VALUES_OFF))
        return self._request("ui.values", _given(states=states, file=file or None))

    def debug_list(self) -> SReply:
        """Which console commands the game binds right now (``data["commands"]``: id to ``available`` and ``state``) and
        the cheats it registers itself (``data["cheats"]``). docs/debug-palette.md."""
        return self._debug("debug.list", {})

    def debug_run(self, command: str, values: dict | None = None) -> SReply:
        """Run a command of the catalogue (``debugcommands``) with typed ``values``; a command or value the catalogue does
        not know is refused here and never sent. A toggle's new state comes back in ``data["state"]``."""
        from .console import debugcommands

        found = debugcommands.commands(self.status().game or debugcommands.GAME).get(command)
        if found is None:
            return SReply(REFUSED, tr("common.not_debug_command_catalogue", command=command))
        typed, why = debugcommands.check_values(found, dict(values or {}))
        if why:
            return SReply(REFUSED, why)
        return self._debug("debug.run", _given(command=command, values=typed or None))

    def debug_cheat(self, name: str) -> SReply:
        """Trigger one of the cheats the game registers itself; the game checks the name against its own list."""
        return self._debug("debug.cheat", {"name": name})

    def modules_list(self) -> SReply:
        """The game side's modules (``data["modules"]``: each with ``name``, ``class`` - game, dev or experimental -,
        ``on``, ``switchable`` and ``why`` not); behind the console commands' switch. docs/guides/live-link.md section 14."""
        return self._debug("modules.list", {})

    def modules_set(self, module: str, is_enabled: bool) -> SReply:
        """Switch one module while the game runs; the game refuses one that cannot be switched, and says why."""
        return self._debug("modules.set", {"module": module, "on": bool(is_enabled)})

    def _debug(self, name: str, arguments: dict) -> SReply:
        if self.connected and not self.supports(DEBUG):
            return SReply(UNAVAILABLE, tr(DEBUG_OFF))
        return self._request(name, arguments)

    def subscribe(self, topics: Iterable[str]) -> SReply:
        return self._request("subscribe", {"topics": list(topics)})

    def unsubscribe(self, topics: Iterable[str]) -> SReply:
        return self._request("unsubscribe", {"topics": list(topics)})

    # events from the game
    def on(self, event: str, handler: Callable[[dict], None]) -> Callable[[], None]:
        """``handler(payload)`` for each event ``event`` of ``EVENTS`` (``SELECTION``: the selected objects, id, GUID,
        name, session; ``EDIT_REQUEST``: ``guid``, ``object``, ``game``, ``file``, ...); returns the remover."""
        if event not in self._m_handlers:
            raise ValueError(f"unknown event {event!r}")
        return _add(self._m_handlers[event], handler)

    def emit(self, event: str, payload: dict) -> None:
        """For a transport (and a test): an event came in from the game."""
        for handler in list(self._m_handlers.get(event, ())):
            _call(handler, payload, event)

    # the one place a transport differs
    def _request(self, name: str, arguments: dict, paths: Iterable[str] = (), kind: str = "") -> SReply:
        bad = (
            check_paths(paths) if name in ("files.changed", "reload.models", "reload.effects", "reload.scenes") else ""
        )
        if bad:
            return SReply(REFUSED, bad)
        if not self.connected:
            self.m_sent.append(SSent(name, arguments))
            log.info("live link not connected: would send %s %s", name, arguments)
            how = manual(kind, target_game()) if kind in MANUAL else tr("common.game_link_not_connected_lower")
            return SReply(NOT_CONNECTED, how)
        if kind and not self.supports(kind):
            how = manual(kind, self.status().game)
            return SReply(UNAVAILABLE, tr("common.game_build_cannot_reload", kind=kind, how=how))
        self.m_sent.append(SSent(name, arguments))
        return self._transmit(SSent(name, arguments))

    def _transmit(self, request: SSent) -> SReply:
        """EXTENSION POINT (the transport, later): send ``request`` over the pipe after the handshake, return the
        game's answer as a ``SReply``. Called only when connected and the kind is supported."""
        return SReply(UNAVAILABLE, tr("common.no_transport"))


class CNotConnected(CLiveLink):
    """The link of a suite with no game connected: nothing leaves, every request is recorded in ``sent`` and logged."""


def _given(**fields) -> dict:
    return {k: value for k, value in fields.items() if value is not None}


def _add(handlers: list, handler: Callable) -> Callable[[], None]:
    handlers.append(handler)

    def remove() -> None:
        if handler in handlers:
            handlers.remove(handler)

    return remove


# The registry: every app takes the same link object, and the window's indicator follows it.
_g_connectors: list[Callable[[], CLiveLink | None]] = []
_g_state: dict = {"link": CNotConnected(), "dispatch": []}
_listeners: dict[str, list[Callable]] = {name: [] for name in (*EVENTS, "status")}


def current() -> CLiveLink:
    """The Toolbox's one link (``CNotConnected`` until a transport is connected)."""
    return _g_state["link"]


def use(link: CLiveLink) -> CLiveLink:
    """Make ``link`` the Toolbox's link: the window's status and the apps' event handlers follow it from now on."""
    for remove in _g_state["dispatch"]:
        remove()
    _g_state["link"] = link
    _g_state["dispatch"] = [link.on(name, lambda payload, n=name: _dispatch(n, payload)) for name in EVENTS]
    _g_state["dispatch"].append(link.on_status(lambda status: _dispatch("status", status)))
    _dispatch("status", link.status())
    return link


def set_target_game(game: str) -> None:
    """The game the Toolbox works on now (a project's): it picks the words of the manual route while none is linked."""
    _g_state["game"] = game


def target_game() -> str:
    """The linked game, else the one the Toolbox works on (``set_target_game``), else "" (Anno 117's words)."""
    status = current().status()
    return status.game if status.is_connected else _g_state.get("game", "")


def reset() -> CLiveLink:
    """Back to a link that is not connected (the start, a closed game, a test)."""
    return use(CNotConnected())


def on(event: str, handler: Callable) -> Callable[[], None]:
    """``handler`` for an event of whichever link is current (``EVENTS``), or ``"status"`` (a ``SLinkStatus``)."""
    if event not in _listeners:
        raise ValueError(f"unknown event {event!r}")
    return _add(_listeners[event], handler)


def _dispatch(event: str, payload) -> None:
    for handler in list(_listeners[event]):
        _call(handler, payload, event)


def _call(handler: Callable, payload, event: str) -> None:
    """One handler of an event: a handler that fails is logged and the others still run (the transport's thread must
    not die on a bad request from the game)."""
    try:
        handler(payload)
    except Exception:
        log.exception("a handler of the live link event %s failed", event)


def register_connector(connector: Callable[[], CLiveLink | None]) -> None:
    """EXTENSION POINT (the transport, later): ``connector()`` reads the game's session file, does the handshake and
    returns a connected ``CLiveLink``, or None when no game is there."""
    if connector not in _g_connectors:
        _g_connectors.append(connector)


def connect() -> CLiveLink:
    """Try the registered connectors; the first link that answers becomes current. Without one (today) the link stays
    not connected."""
    for connector in _g_connectors:
        found = connector()
        if found is not None and found.connected:
            return use(found)
    return current()


use(_g_state["link"])
