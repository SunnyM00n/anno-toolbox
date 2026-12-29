"""The texture layer: DDS read to pixels, mip chains built, BC7 and BC4 written in-process, the formats of existing
files matched (docs/texture-pipeline.md; engine-notes "Texture formats": which kind gets which BC7 format). A game's
own map synthesis builds on it. The large pictures go to the graphics card (``bc7gpu``). texconv is the fallback for a
DDS numpy does not read and for a machine without the encoder.
"""

from __future__ import annotations

import contextlib
import contextvars
import functools
import os
import struct
import tempfile
import warnings
from pathlib import Path
from typing import TYPE_CHECKING

from ...infra import buildcache
from ...infra.tools import TEXCONV_TIMEOUT_S, require_tool, run_tool
from . import bc7encode, bc7gpu, bc7simple, ddsdecode, mipchain, texbackend

if TYPE_CHECKING:
    import numpy as np

# "cpu": no GPU encoder; "texconv": texconv on the CPU for every texture even when the in-process encoder is installed;
# "simple": the numpy mode-6 encoder even when etcpak is installed
ENCODER_ENV = "ANNO_BC7_ENCODER"
_VECTORS = contextvars.ContextVar("bc7_vectors", default=False)
CACHE: Path | None = None  # another folder for the BC7 results (the tests); the run's own is cache_base() / "bc7"


class CTextureConversionError(RuntimeError):
    pass


def read_pixels(data: bytes) -> np.ndarray:
    """The top mip of any DDS the in-process decoders read (2070's, the DX10 formats BC7 and BC6H, cubes' first face)
    as ``(h, w, 4)`` uint8; ``ddsdecode.CUnsupportedDds`` for the rest."""
    try:
        return ddsdecode.read_dds(data)
    except ddsdecode.CUnsupportedDds:
        if (mended := ddsdecode.without_text_copy(data)) is not None:
            return read_pixels(mended)
        try:
            return ddsdecode.CDdsFile(data).level(0)
        except IndexError as exc:
            raise ddsdecode.CUnsupportedDds(str(exc)) from exc


@functools.lru_cache(maxsize=4)
def _cached_pixels(path: str, mtime_ns: int, size_bytes: int) -> np.ndarray:
    pixels = read_pixels(Path(path).read_bytes())
    pixels.setflags(write=False)
    return pixels


def _decoded_pixels(source: Path) -> np.ndarray:
    """``read_pixels`` of a file, kept for the last few files read: a texture a cfg's maps are all made from (a
    gloss, a dye mask, a decal crop of one picture) is decoded once, not once per map. Read-only."""
    stat = source.stat()
    return _cached_pixels(str(source), stat.st_mtime_ns, stat.st_size)


def dds_to_png(source: Path, out_dir: Path) -> Path:
    """``source`` as a PNG of the stored values: numpy decodes every format it reads (``read_pixels``), texconv the rest
    (``CTextureConversionError`` when texconv is not there either)."""
    from PIL import Image

    out_dir.mkdir(parents=True, exist_ok=True)
    png = out_dir / (source.stem + ".png")
    try:
        Image.fromarray(_decoded_pixels(source), "RGBA").save(png)
        return png
    except (ddsdecode.CUnsupportedDds, OSError) as exc:
        reason = exc
    texconv = texbackend.texconv()
    if texconv is None:
        raise CTextureConversionError(f"{source}: a DDS the built-in decoder does not read ({reason}) and no texconv")
    result = run_tool(
        texconv, ["-ft", "png", "-o", str(out_dir), "-y", "-nologo", str(source)], timeout_s=TEXCONV_TIMEOUT_S
    )
    if not result.ok or not png.is_file():
        raise CTextureConversionError(f"texconv failed on {source}:\n{result.stderr or result.stdout}")
    return png


def bc7_engine() -> str:
    """Which encoder writes BC7: ``etcpak`` (installed), ``texconv`` (forced, or etcpak is missing and texconv is
    found) or ``simple`` (``bc7simple``, numpy only). ``ANNO_BC7_ENCODER`` and ``ANNO_TEXTURE_BACKEND`` force one."""
    choice = os.environ.get(ENCODER_ENV, "")
    if choice in ("texconv", "simple"):
        return choice
    if texbackend.mode() == "texconv":
        return "texconv"
    if bc7encode.available():
        return "etcpak"
    return "texconv" if texbackend.texconv() else "simple"


def is_gpu_enabled() -> bool:
    """Whether this run sends its large pictures to the graphics card (``bc7gpu``; ``ANNO_BC7_ENCODER`` set to
    anything else, or no texconv, not)."""
    allowed = not os.environ.get(ENCODER_ENV) and texbackend.mode() == "auto"
    return allowed and bool(bc7gpu.adapters())


def encoder_id() -> str:
    """What the cache keys hold of the encoder: its build and settings, or the texconv build, and the GPU encoder's
    when it takes the large pictures (a texture's bytes depend on which encoder ran: never one key for both)."""
    engine = bc7_engine()
    if engine == "etcpak":
        cpu = bc7encode.identity()
    elif engine == "simple":
        cpu = bc7simple.identity()
    else:
        cpu = f"texconv-cpu-{buildcache.file_digest(require_tool('texconv'))[:16]}-s{bc7encode.SETTINGS_VERSION}"
    return f"{cpu}+{bc7gpu.identity()}" if is_gpu_enabled() else cpu


@contextlib.contextmanager
def vector_data():
    """The textures written inside hold vectors (normal maps, ripples), not a picture: always the CPU encoder, whose
    error is 4 to 10 dB lower on them (texture-pipeline "GPU encoder")."""
    token = _VECTORS.set(True)
    try:
        yield
    finally:
        _VECTORS.reset(token)


def _cache_file(key: str) -> Path:
    from ...infra.buildcache import cache_base

    return (CACHE or cache_base() / "bc7") / key[:2] / f"{key}.dds"


def _cache_key(kind: str, source: bytes, is_srgb: bool, is_srgb_input: bool, mip_count: int) -> str:
    """By the source bytes, the format, the mip count, the encoder, the decoder that read the source (a fix to it changes
    the pixels), whether the data is vectors (the CPU encoder only) and the filter version (build-cache.md)."""
    return buildcache.digest(
        "bc7",
        kind,
        encoder_id(),
        buildcache.code_version("models.textures.ddsdecode"),
        _VECTORS.get(),
        is_srgb,
        is_srgb_input,
        mip_count,
        mipchain.FILTER_VERSION,
        source,
    )


def _rgba_dds(levels, is_srgb: bool) -> bytes:
    """The mip levels as an uncompressed R8G8B8A8 DDS (texconv keeps the levels it is given)."""
    height, width = levels[0].shape[:2]
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | 0x8 | (0x20000 if len(levels) > 1 else 0)
    head = struct.pack("<4sIIIIIII", b"DDS ", 124, flags, height, width, width * 4, 1, len(levels)) + bytes(44)
    head += struct.pack("<II4s5I", 32, 0x4, b"DX10", 0, 0, 0, 0, 0)
    head += struct.pack("<5I", 0x1000 | (0x400008 if len(levels) > 1 else 0), 0, 0, 0, 0)
    head += struct.pack("<5I", 29 if is_srgb else 28, 3, 0, 1, 0)  # R8G8B8A8_UNORM(_SRGB)
    return head + b"".join(level.tobytes() for level in levels)


def _texconv_bc7(levels, is_srgb: bool) -> bytes:
    """The fallback: our mip levels compressed by texconv on the CPU (the GPU path is not deterministic)."""
    texconv = require_tool("texconv")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True, prefix="a2070_tex_") as temp_folder:
        levels_dds, out = Path(temp_folder) / "levels.dds", Path(temp_folder) / "out"
        out.mkdir()
        levels_dds.write_bytes(_rgba_dds(levels, is_srgb))
        texconv_format = "BC7_UNORM_SRGB" if is_srgb else "BC7_UNORM"
        arguments = [
            "-nogpu",
            "-f",
            texconv_format,
            *([] if is_srgb else ["-bc", "u"]),
            "-ft",
            "dds",
            "-o",
            str(out),
            "-y",
            "-nologo",
        ]
        result = run_tool(texconv, [*arguments, str(levels_dds)], timeout_s=TEXCONV_TIMEOUT_S)
        produced = out / "levels.dds"
        if not result.ok or not produced.is_file():
            raise CTextureConversionError(f"texconv failed:\n{result.stderr or result.stdout}")
        return produced.read_bytes()


def rgba_to_bc7(pixels, is_srgb: bool = False, is_srgb_input: bool = False, mip_count: int = 0) -> bytes:
    """``pixels`` (``(h, w, 4)`` uint8) as a BC7 DDS with ``mip_count`` levels (0: the full chain). With ``is_srgb``
    the DDS is BC7_UNORM_SRGB; ``is_srgb_input`` says ``pixels`` already holds the stored sRGB values (filtered in
    linear light), else ``pixels`` is linear and stored gamma-encoded (120 reads back as 183). UI textures are sRGB
    (always with ``is_srgb_input``), the world's maps and particles are UNORM (engine-notes "Texture formats")."""
    return _encode(pixels, is_srgb, is_srgb_input, mip_count)[0]


def _encode(pixels, is_srgb: bool, is_srgb_input: bool, mip_count: int, is_color: bool = False) -> tuple[bytes, bool]:
    """``rgba_to_bc7``'s bytes, and whether they are what this run's encoder writes (False: the GPU failed on every
    adapter and the CPU encoder stood in, a file no cache may keep under the run's key). `is_color`: the pixels are a
    colour picture whose values are sRGB-stored in a UNORM file: its mips are filtered in linear light too."""
    levels = mipchain.mip_chain(
        pixels,
        mip_count,
        is_gamma=(is_srgb and is_srgb_input) or (is_color and not _VECTORS.get()),  # vectors are never gamma-filtered
        is_srgb_target=is_srgb and not is_srgb_input,
    )
    height, width = levels[0].shape[:2]
    if not _VECTORS.get() and is_gpu_enabled() and bc7gpu.wanted(width, height):
        try:
            return bc7gpu.encode(_rgba_dds(levels, is_srgb), is_srgb), True
        except bc7gpu.CGpuError as exc:
            warnings.warn(f"BC7 on the CPU for a {width}x{height} texture: {exc}", RuntimeWarning, stacklevel=2)
            return _cpu_bc7(levels, is_srgb), False
    return _cpu_bc7(levels, is_srgb), True


def _cpu_bc7(levels, is_srgb: bool) -> bytes:
    engine = bc7_engine()
    if engine == "etcpak":
        return bc7encode.encode_dds(levels, is_srgb, is_perceptual=is_srgb)
    if engine == "simple":
        return bc7simple.encode_dds(levels, is_srgb)
    return _texconv_bc7(levels, is_srgb)


def _cached_bc7(
    kind: str,
    source: bytes,
    make,
    destination: Path,
    is_srgb: bool,
    is_srgb_input: bool,
    mip_count: int,
    should_use_cache: bool,
) -> Path:
    """``make()`` (the BC7 bytes and whether the run's encoder wrote them, ``_encode``) written to ``destination``,
    kept in the BC7 cache by the key of its source. Both whole or not at all: the callers skip a ``destination`` that
    exists, so a run stopped mid-write must not leave half a texture."""
    cached = (
        _cache_file(_cache_key(kind, source, is_srgb, is_srgb_input, mip_count))
        if should_use_cache and buildcache.enabled()
        else None
    )
    if cached is not None and cached.is_file():
        buildcache.write_atomic(destination, cached.read_bytes())
        return destination
    data, exact = make()
    buildcache.write_atomic(destination, data)
    if cached is not None and exact:
        buildcache.write_atomic(cached, data)
    return destination


def png_to_bc7(
    source: Path,
    destination: Path,
    is_srgb: bool = False,
    should_use_cache: bool = True,
    mip_count: int = 0,
    is_srgb_input: bool = False,
    is_color: bool = False,
) -> Path:
    """``source`` (a PNG) as a BC7 DDS at ``destination`` (``rgba_to_bc7`` says how ``is_srgb`` and ``is_srgb_input``
    read the values). ``is_color``: a colour map, whose mips are filtered in linear light (``convert_dds``)."""

    def make() -> tuple[bytes, bool]:
        import numpy as np
        from PIL import Image

        try:
            with Image.open(source) as image:
                pixels = np.asarray(image.convert("RGBA"), np.uint8)
        except OSError as exc:
            raise CTextureConversionError(f"{source} is not an image: {exc}") from exc
        return _encode(pixels, is_srgb, is_srgb_input, mip_count, is_color)

    return _cached_bc7(
        "png-color" if is_color else "png",
        source.read_bytes(),
        make,
        destination,
        is_srgb,
        is_srgb_input,
        mip_count,
        should_use_cache,
    )


def solid_bc7(destination: Path, rgba: tuple[int, int, int, int], size_px: int = 4) -> Path:
    """A one-colour BC7 texture of ``size_px`` squared with its full mip chain: an exact block where the colour has a
    7-bit form (no encoder, no cache needed), else encoded."""
    exact = bc7encode.solid_dds(rgba, size_px)
    if exact is not None:
        buildcache.write_atomic(destination, exact)
        return destination
    import numpy as np

    pixels = np.empty((size_px, size_px, 4), np.uint8)
    pixels[:] = rgba
    return _cached_bc7(
        "solid", pixels.tobytes(), lambda: _encode(pixels, False, False, 0), destination, False, False, 0, True
    )


def grey_to_bc4(grey, destination: Path, should_use_half_size: bool = True) -> Path:
    """A ``(h, w)`` float map (0..1) as a BC4 DDS with its full mip chain, at half size with ``should_use_half_size``."""
    import numpy as np

    from . import bc4encode

    values = np.round(np.clip(grey, 0, 1) * 255).astype(np.uint8)
    rgba = np.repeat(values[..., None], 4, axis=2)
    levels = mipchain.mip_chain(rgba)
    if should_use_half_size and len(levels) > 1 and min(levels[1].shape[:2]) >= 64:
        levels = levels[1:]
    buildcache.write_atomic(destination, bc4encode.encode_dds([level[..., 0] for level in levels]))
    return destination


def png_to_bc4(source: Path, destination: Path) -> Path:
    """The red channel of a PNG as a BC4_UNORM DDS with its full mip chain (the ground materials' height maps):
    always ``bc4encode`` with our own mips (the DX10 header), so the bytes never depend on texconv being installed."""
    import numpy as np
    from PIL import Image

    from . import bc4encode

    try:
        with Image.open(source) as image:
            pixels = np.asarray(image.convert("RGBA"), np.uint8)
    except OSError as exc:
        raise CTextureConversionError(f"{source} is not an image: {exc}") from exc
    levels = mipchain.mip_chain(pixels)
    buildcache.write_atomic(
        destination, bc4encode.encode_dds([level[..., 0] for level in levels], has_dx10_header=True)
    )
    return destination


def load_rgba(source: Path, dtype=None):
    """An image's RGBA pixels as a writable array (``uint8`` unless ``dtype``)."""
    import numpy as np
    from PIL import Image

    with Image.open(source) as image:
        return np.array(image.convert("RGBA"), dtype or np.uint8)


def save_rgba(pixels, destination: Path) -> Path:
    """RGBA ``uint8`` pixels as the image ``destination`` (its folder made)."""
    from PIL import Image

    destination.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels, "RGBA").save(destination)
    return destination


def flip_normal_png(normal_png: Path, is_u_flipped: bool, is_v_flipped: bool, destination: Path) -> Path:
    """A normal map cropped with a mirrored axis: the slope along that axis negated (red for u, green for v)."""
    pixels = load_rgba(normal_png)
    for flip, channel in ((is_u_flipped, 0), (is_v_flipped, 1)):
        if flip:
            pixels[..., channel] = 255 - pixels[..., channel]
    return save_rgba(pixels, destination)


def painted_share(png: Path, min_uv: tuple[float, float], max_uv: tuple[float, float], chroma: float = 0.15) -> float:
    """Share of the texels in a UV rectangle (``v`` down, as 2070 stores it) whose colour spread
    (max - min of r, g, b) exceeds ``chroma``: how much of a banner is painted, not grey cloth."""
    import numpy as np
    from PIL import Image

    with Image.open(png) as image:
        rgb = np.asarray(image.convert("RGB"), np.float32) / 255
    height, width = rgb.shape[:2]
    min_x, max_x = int(max(0.0, min_uv[0]) * width), int(min(1.0, max_uv[0]) * width) + 1
    min_y, max_y = int(max(0.0, min_uv[1]) * height), int(min(1.0, max_uv[1]) * height) + 1
    region = rgb[min_y:max_y, min_x:max_x]
    if region.size == 0:
        return 0.0
    return float(((region.max(-1) - region.min(-1)) > chroma).mean())


DXGI_R8G8B8A8_UNORM = 28


def write_solid_dds(destination: Path, rgba: tuple[int, int, int, int], size_px: int = 4) -> Path:
    """An uncompressed one-colour texture (DX10 header, R8G8B8A8_UNORM, full mip chain); needs no
    texconv. 117 takes a path ending in ``.dds`` as it is."""
    mip_count = size_px.bit_length()  # 4 -> 4, 2, 1
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x8  # caps, height, width, pixel format, mips, pitch
    header = struct.pack("<4sII", b"DDS ", 124, flags) + struct.pack(
        "<IIIII", size_px, size_px, size_px * 4, 0, mip_count
    )
    header += b"\0" * 44 + struct.pack("<II4s5I", 32, 0x4, b"DX10", 0, 0, 0, 0, 0)  # FOURCC
    header += struct.pack("<5I", 0x1000 | 0x8 | 0x400000, 0, 0, 0, 0)  # texture, complex, mipmap
    header += struct.pack("<5I", DXGI_R8G8B8A8_UNORM, 3, 0, 1, 0)  # 2D, one image
    pixels = b"".join(bytes(rgba) * (max(1, size_px >> mip) ** 2) for mip in range(mip_count))
    buildcache.write_atomic(destination, header + pixels)
    return destination


DXGI_BC7 = 98  # BC7_UNORM
DXGI_BC7_SRGB = 99  # BC7_UNORM_SRGB: 117's UI textures


def dds_info(data: bytes) -> tuple[int, int, int, int | None]:
    """Width, height, mip count and the DXGI format (None for a legacy header) of a DDS."""
    height, width = struct.unpack_from("<II", data, 12)
    mip_count = max(1, struct.unpack_from("<I", data, 28)[0])
    dxgi = struct.unpack_from("<I", data, 128)[0] if data[84:88] == b"DX10" else None
    return width, height, mip_count, dxgi


def bc7_like(pixels, original: bytes) -> bytes:
    """``pixels`` (``uint8`` RGBA) as a BC7 DDS in the format of ``original``, the 117 file it replaces: the same
    DXGI format (UNORM or sRGB), mip count and size. 117 reads its UI textures compressed; an uncompressed
    one draws as noise (known-issues-buildings "Uncompressed UI textures")."""
    from PIL import Image

    width, height, mip_count, dxgi = dds_info(original)
    if dxgi not in (DXGI_BC7, DXGI_BC7_SRGB):
        raise CTextureConversionError(f"the original is not BC7 (DXGI format {dxgi})")
    if pixels.shape[:2] != (height, width):
        raise CTextureConversionError(f"{pixels.shape[1]}x{pixels.shape[0]} pixels for a {width}x{height} original")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True, prefix="a2070_like_") as temp_folder:
        png = Path(temp_folder) / "texture.png"
        Image.fromarray(pixels, "RGBA").save(png)
        is_srgb = dxgi == DXGI_BC7_SRGB  # the PNG holds the values the original stores: no gamma step
        return png_to_bc7(
            png, Path(temp_folder) / "texture_0.dds", is_srgb=is_srgb, is_srgb_input=is_srgb, mip_count=mip_count
        ).read_bytes()


def format_problem(original: bytes, written: bytes) -> str | None:
    """What differs between a replacement and the file it replaces (size, mips, DXGI format), or None."""
    want, got = dds_info(original), dds_info(written)
    if want == got:
        return None
    names = ("width", "height", "mips", "DXGI format")
    return ", ".join(
        f"{name} {wanted_value} -> {got_value}"
        for name, wanted_value, got_value in zip(names, want, got, strict=True)
        if wanted_value != got_value
    )


def convert_dds(source: Path, destination: Path, is_srgb: bool = False, is_color: bool = False) -> Path:
    """DDS to BC7 DDS with a full mip chain, numpy decode to encoder with no PNG in between. The decoded values are the
    stored ones (no gamma step), so an sRGB output keeps them. A DDS seen before is found by its bytes. A format numpy
    does not read goes through texconv and a PNG. `is_color`: a colour map stored UNORM with sRGB content (an albedo,
    a particle's picture): its mips are filtered in linear light, not on the stored values."""
    data = source.read_bytes()

    def make() -> tuple[bytes, bool]:
        return _encode(read_pixels(data), is_srgb, is_srgb, 0, is_color)  # mends a text copy's line breaks too

    try:
        return _cached_bc7("dds-color" if is_color else "dds", data, make, destination, is_srgb, is_srgb, 0, True)
    except ddsdecode.CUnsupportedDds:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True, prefix="a2070_tex_") as temp_folder:
            return png_to_bc7(
                dds_to_png(source, Path(temp_folder)),
                destination,
                is_srgb=is_srgb,
                is_srgb_input=is_srgb,
                is_color=is_color,
            )
