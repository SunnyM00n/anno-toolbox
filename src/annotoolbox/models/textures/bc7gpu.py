"""BC7 on the graphics card: texconv's DirectCompute encoder for the large pictures (docs/texture-pipeline.md, "GPU
encoder").

Its bytes depend on the input alone: an NVIDIA and an AMD adapter and WARP (Windows' software adapter) write the
same file, so WARP is the fallback when the card fails and a texture never changes with the machine's state.
``adapters()`` probes once and publishes the result in the environment, so every worker a run starts shares it. At
most ``jobs()`` encodes run on the machine at once (lock files in the cache); a worker waits for a slot rather than
encode on the CPU, which would write other bytes.
"""

from __future__ import annotations

import contextlib
import os
import platform
import re
import struct
import tempfile
import time
from pathlib import Path

from ...infra import buildcache
from ...infra.tools import TEXCONV_TIMEOUT_S, find_tool, run_tool
from . import texbackend

ADAPTERS_ENV = "ANNO_BC7_GPU"  # texconv adapter numbers to try in order ("0,2"), or "none"; set by the probe
JOBS_ENV = "ANNO_BC7_GPU_JOBS"  # GPU encodes at once on the machine
DEFAULT_JOBS = 8  # throughput levels off at 12 concurrent encodes (texture-pipeline "GPU encoder")
MIN_TEXELS = 1024 * 1024  # smaller levels encode faster on the CPU than texconv starts
SETTINGS_VERSION = 1  # bumped when the arguments or the header handling change what comes out
WARP = "Microsoft Basic Render Driver"
MAX_ADAPTERS = 8
PROBE_FILE = "gpu-probe.json"  # in the cache's bc7 folder: the probe's answer for this texconv and machine
PROBE_KEPT_S = 12 * 3600.0  # [I] a kept answer older than this is probed again (a driver or card may have changed)
SLOT_WAIT = 0.05
_USING = re.compile(r'Using DirectCompute [\d.]+ on "([^"]*)"')


class CGpuError(RuntimeError):
    """Every adapter failed on a texture."""


def _texconv() -> Path | None:
    return find_tool("texconv") if os.name == "nt" and texbackend.mode() != "builtin" else None


def _dds_in(width_px: int, height_px: int, data: bytes, is_srgb: bool) -> bytes:
    """One uncompressed R8G8B8A8 level as a DX10 DDS (what the probe encodes)."""
    head = struct.pack("<4sIIIIIII", b"DDS ", 124, 0x100F, height_px, width_px, width_px * 4, 1, 1) + bytes(44)
    head += struct.pack("<II4s5I", 32, 0x4, b"DX10", 0, 0, 0, 0, 0)
    head += struct.pack("<5I", 0x1000, 0, 0, 0, 0)
    return head + struct.pack("<5I", 29 if is_srgb else 28, 3, 0, 1, 0) + data


def run_encode(texconv: Path, index: int, dds: bytes, is_srgb: bool) -> tuple[str | None, bytes | None]:
    """``dds`` (uncompressed, its mips included) as texconv's BC7 on adapter ``index``: the adapter's name and the
    file, or None for each when the encode did not run on that adapter (texconv silently takes its CPU codec)."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True, prefix="a2070_gpu_") as temp_dir:
        source, out = Path(temp_dir) / "levels.dds", Path(temp_dir) / "out"
        out.mkdir()
        source.write_bytes(dds)
        pixel_format = "BC7_UNORM_SRGB" if is_srgb else "BC7_UNORM"
        result = run_tool(
            texconv,
            ["-gpu", str(index), "-f", pixel_format, "-ft", "dds", "-o", str(out), "-y", "-nologo", str(source)],
            timeout_s=TEXCONV_TIMEOUT_S,
        )
        produced = out / "levels.dds"
        used = _USING.search(result.stdout or "")
        if not result.ok or used is None or not produced.is_file():
            return None, None
        return used.group(1), produced.read_bytes()


def _probe_image() -> bytes:
    """A fixed 64x64 picture with every BC7 mode's case in it (edges, gradients, alpha), from integers only."""
    out = bytearray()
    for y in range(64):
        for x in range(64):
            out += bytes(((x * 37 + y * 11) & 255, (x * y * 5) & 255, (255 - 4 * y) & 255, 255 if x < 48 else 4 * x))
    return bytes(out)


def probe(texconv: Path | None = None) -> str:
    """The adapters to use, in the ``ADAPTERS_ENV`` form: the first hardware adapter, then WARP; "none" when there
    is no texconv or hardware adapter, or when the hardware adapter's bytes differ between two runs or from WARP's."""
    texconv = texconv or _texconv()
    if texconv is None:
        return "none"
    dds = _dds_in(64, 64, _probe_image(), False)
    names: dict[int, tuple[str, bytes]] = {}
    for index in range(MAX_ADAPTERS):
        name, data = run_encode(texconv, index, dds, False)
        if name is None:
            break
        names[index] = (name, data)
    hardware = next((i for i, (adapter_name, _) in names.items() if adapter_name != WARP), None)
    warp = next((i for i, (adapter_name, _) in names.items() if adapter_name == WARP), None)
    if hardware is None:
        return "none"  # WARP alone is slower than the CPU encoder
    first = names[hardware][1]
    if run_encode(texconv, hardware, dds, False)[1] != first or (warp is not None and names[warp][1] != first):
        return "none"
    return ",".join(str(i) for i in (hardware, warp) if i is not None)


def _probe_file() -> Path:
    return buildcache.cache_base() / "bc7" / PROBE_FILE


def _probe_identity(texconv: Path) -> dict:
    return {"texconv": buildcache.file_digest(texconv), "machine": platform.node()}


def probed() -> str:
    """``probe``'s answer, from the file an earlier process kept (a part of the same build, the run before) or made
    by running it: texconv runs about five times for it, so each process of a build asking again cost seconds."""
    texconv = _texconv()
    if texconv is None or not buildcache.enabled():
        return probe()
    identity = _probe_identity(texconv)
    saved = buildcache.read_kept(_probe_file(), identity)
    if saved and isinstance(saved.get("value"), str) and time.time() - saved.get("written", 0) <= PROBE_KEPT_S:
        return saved["value"]
    value = probe()
    try:
        buildcache.write_kept(_probe_file(), {**identity, "written": time.time(), "value": value})
    except OSError:  # the next process probes again
        pass
    return value


def adapters() -> list[int]:
    """The adapters this run encodes on (empty: no GPU), probed once (``probed``) and kept in the environment for the
    workers."""
    value = os.environ.get(ADAPTERS_ENV)
    if value is None:
        value = probed()
        os.environ[ADAPTERS_ENV] = value
    if value.strip().lower() in ("", "none", "off"):
        return []
    try:
        return [int(adapter_index) for adapter_index in value.split(",") if adapter_index.strip()]
    except ValueError:
        return []


def identity() -> str:
    """What decides the GPU encoder's bytes: the texconv build, the size limit and the settings (not the adapter)."""
    texconv = _texconv()
    digest = buildcache.file_digest(texconv)[:16] if texconv else "?"
    return f"texconv-dc-{digest}-min{MIN_TEXELS}-s{SETTINGS_VERSION}"


def jobs() -> int:
    try:
        return max(1, int(os.environ.get(JOBS_ENV, DEFAULT_JOBS)))
    except ValueError:
        return DEFAULT_JOBS


def _try_lock(handle) -> bool:
    try:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def _unlock(handle) -> None:
    if os.name == "nt":
        import msvcrt

        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle, fcntl.LOCK_UN)


def slot_folder() -> Path:
    from ...infra.buildcache import cache_base

    return cache_base() / "gpu-slots"


@contextlib.contextmanager
def slot():
    """One of the machine's ``jobs()`` GPU slots, waited for; the operating system frees it when a process dies."""
    folder = slot_folder()
    folder.mkdir(parents=True, exist_ok=True)
    while True:
        for i in range(jobs()):
            handle = open(folder / f"slot{i}.lock", "a+b")  # noqa: SIM115 - held for the encode
            if _try_lock(handle):
                try:
                    yield i
                finally:
                    _unlock(handle)
                    handle.close()
                return
            handle.close()
        time.sleep(SLOT_WAIT)


def wanted(width_px: int, height_px: int) -> bool:
    """Whether a picture of this top level goes to the GPU (vector data never does: texture-pipeline "GPU encoder")."""
    return width_px * height_px >= MIN_TEXELS and bool(adapters())


def encode(dds: bytes, is_srgb: bool) -> bytes:
    """``dds`` (our uncompressed mip levels) as a BC7 file, on the first adapter that runs it. The header is the
    tail texconv writes after its own: the alpha mode it notes is left at 0, as the CPU encoder writes it."""
    from .bc7encode import dds_header

    texconv = _texconv()
    if texconv is None:
        raise CGpuError("texconv is not there")
    height, width = struct.unpack_from("<II", dds, 12)
    mip_count = struct.unpack_from("<I", dds, 28)[0]
    with slot():
        for index in adapters():
            _name, data = run_encode(texconv, index, dds, is_srgb)
            if data is not None and data[84:88] == b"DX10" and len(data) > 148:
                return dds_header(width, height, max(1, mip_count), is_srgb) + data[148:]
    raise CGpuError(f"no adapter of {adapters()} encoded the texture")
