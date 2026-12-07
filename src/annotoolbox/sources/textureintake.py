"""Higher-resolution replacements of a game's texture files, keyed by the game path each replaces: a folder or one
``.rda`` archive, with an optional ``intake.json`` (docs/texture-intake.md). ``CTextureIntake.accepted`` checks a
replacement against the game's file and gives its scale; ``overlay.CSourceTree(..., intake=...)`` reads through it.
The core knows no game: a game part gives ``is_texture`` and ``map_kind`` (``textureintake2070``).
"""

from __future__ import annotations

import io
import json
import os
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from ..formats.rda import CRdaArchive, CRdaError
from ..infra import buildcache
from ..models.textures.imagehead import CImageHeadError, SImageHead, kind_of, read_head
from .overlay import normalize

ENV = "ANNO_TEXTURE_INTAKE_DIR"
METADATA_FILE = "intake.json"
LIKENESS_TOLERANCE = 24.0  # [I] mean difference per channel (of 255) a same picture keeps after an upscale
NORMAL_TOLERANCE = 12.0  # [I] the same on a normal map's red and green, whose values are directions
NORMAL, COLOR = "normal", "colour"


class CIntakeError(ValueError):
    """An intake folder that cannot be read (its ``intake.json``, its archive), or a replacement that fails a check."""


@dataclass(frozen=True)
class SReplacementInfo:
    """What ``intake.json`` says of one file: its stated original size and scale (checked, never taken), whether it
    is repainted on purpose, and where it comes from."""

    original_size: tuple[int, int] | None = None
    scale: int | None = None
    is_repainted: bool = False
    origin: str = ""
    license: str = ""


@dataclass(frozen=True)
class SReplacement:
    """One file of the set and its state: used at ``scale`` (``problem`` None) or refused for ``problem``."""

    key: str
    source: str
    size_px: tuple[int, int] = (0, 0)
    original_size_px: tuple[int, int] = (0, 0)
    scale: int = 1
    origin: str = ""
    license: str = ""
    problem: str | None = None

    @property
    def is_used(self) -> bool:
        return self.problem is None


def scale_box(
    box: tuple[float, float, float, float], picture_size_px: tuple[int, int], original_size_px: tuple[int, int]
) -> tuple[int, int, int, int]:
    """``box`` (x, y, w, h in the original's pixels) in the pixels of a picture of ``picture_size_px``: the decoded
    picture over the original's size, so a replacement and a smaller mip level both cut the same piece."""
    ratio_x = picture_size_px[0] / original_size_px[0] if original_size_px[0] else 1.0
    ratio_y = picture_size_px[1] / original_size_px[1] if original_size_px[1] else 1.0
    x, y, width, height = box
    return round(x * ratio_x), round(y * ratio_y), round(width * ratio_x), round(height * ratio_y)


def check_heads(original: SImageHead, replacement: SImageHead, map_kind: str) -> int:
    """The whole-number scale of ``replacement`` over ``original``; ``CIntakeError`` naming the first failed check
    (docs/texture-intake.md "The checks", 1 to 8)."""
    if replacement.kind != original.kind:
        raise CIntakeError(f"a {replacement.kind} for a {original.kind}: give it as the original's file kind")
    if replacement.faces != original.faces:
        raise CIntakeError(f"{replacement.faces} faces for the original's {original.faces}")
    scale = _whole_scale(original.size_px, replacement.size_px)
    for side, new_side in zip(original.size_px, replacement.size_px, strict=True):
        if _is_power_of_two(side) and not _is_power_of_two(new_side):
            raise CIntakeError(f"a side of {new_side} px where the original's {side} is a power of two")
    if replacement.is_block_compressed and (replacement.width_px % 4 or replacement.height_px % 4):
        raise CIntakeError(f"block-compressed at {replacement.width_px} x {replacement.height_px}: not whole blocks")
    if replacement.is_srgb != original.is_srgb:
        raise CIntakeError("the colour space differs from the original's (sRGB or not)")
    if original.has_alpha and not replacement.has_alpha:
        raise CIntakeError(f"{replacement.texel_format} keeps no alpha; the original's {original.texel_format} does")
    if map_kind == NORMAL and replacement.texel_format != original.texel_format:
        raise CIntakeError(f"a normal map in {replacement.texel_format}; the original's is {original.texel_format}")
    return scale


def _whole_scale(original_px: tuple[int, int], replacement_px: tuple[int, int]) -> int:
    width_px, height_px = original_px
    new_width_px, new_height_px = replacement_px
    if not width_px or not height_px or new_width_px % width_px or new_height_px % height_px:
        raise CIntakeError(f"{new_width_px} x {new_height_px} is no whole multiple of {width_px} x {height_px}")
    scale = new_width_px // width_px
    if scale < 1 or new_height_px // height_px != scale:
        raise CIntakeError(f"{new_width_px} x {new_height_px} is not {width_px} x {height_px} scaled alike")
    return scale


def _is_power_of_two(value: int) -> bool:
    return value > 0 and value & (value - 1) == 0


def check_likeness(original_rgba, replacement_rgba, scale: int, map_kind: str, is_repainted: bool) -> None:
    """``CIntakeError`` when the replacement, reduced by ``scale``, is not the original's picture (docs/texture-intake.md
    "The checks", 9). Both are ``(h, w, 4)`` uint8 arrays."""
    import numpy as np  # an optional extra, as every texture conversion needs it

    height_px, width_px = original_rgba.shape[:2]
    if replacement_rgba.shape[:2] != (height_px * scale, width_px * scale):
        raise CIntakeError(f"decoded at {replacement_rgba.shape[1]} x {replacement_rgba.shape[0]}, not its head's size")
    reduced = replacement_rgba.astype(np.float64).reshape(height_px, scale, width_px, scale, 4).mean(axis=(1, 3))
    difference = np.abs(reduced - original_rgba.astype(np.float64)).mean(axis=(0, 1))
    if map_kind == NORMAL and max(difference[:2]) > NORMAL_TOLERANCE:
        raise CIntakeError(f"not the original's normals (red, green off by {difference[0]:.1f}, {difference[1]:.1f})")
    if map_kind != NORMAL and not is_repainted and max(difference[:3]) > LIKENESS_TOLERANCE:
        raise CIntakeError(f"not the original's picture (a channel off by {max(difference[:3]):.1f} of 255)")
    if original_rgba[..., 3].min() < 255 and replacement_rgba[..., 3].min() == 255:
        raise CIntakeError("the original uses its alpha; the replacement is opaque throughout")


def decode(data: bytes, kind: str):
    """The top level of a picture as ``(h, w, 4)`` uint8 RGBA (a cube's first face); ``CIntakeError`` when it does
    not decode."""
    import numpy as np  # optional extras: numpy, Pillow

    if kind == "dds":
        from ..models.textures import ddsdecode

        try:
            return ddsdecode.CDdsFile(data).level(0)
        except (ddsdecode.CUnsupportedDds, ValueError, IndexError) as error:
            raise CIntakeError(f"the DDS does not decode: {error}") from error
    from PIL import Image, UnidentifiedImageError

    try:
        with Image.open(io.BytesIO(data)) as image:
            return np.asarray(image.convert("RGBA"), np.uint8)
    except (UnidentifiedImageError, OSError) as error:
        raise CIntakeError(f"the {kind} does not decode: {error}") from error


def read_metadata(data: bytes) -> tuple[SReplacementInfo, dict[str, SReplacementInfo]]:
    """``intake.json``: the set's defaults and each file's entry by its normalised game path."""
    try:
        document = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CIntakeError(f"{METADATA_FILE}: not JSON ({error})") from error
    if not isinstance(document, dict) or not isinstance(document.get("textures", {}), dict):
        raise CIntakeError(f'{METADATA_FILE}: not an object with a "textures" object')
    whole_set = _info(document, SReplacementInfo(), "the set")
    defaults = SReplacementInfo(origin=whole_set.origin, license=whole_set.license)  # sizes belong to one file
    entries = document.get("textures", {})
    return defaults, {normalize(path): _info(entry, defaults, path) for path, entry in entries.items()}


def _info(entry, defaults: SReplacementInfo, where: str) -> SReplacementInfo:
    """One entry of ``intake.json`` over ``defaults``; ``CIntakeError`` for a value of the wrong type."""
    if not isinstance(entry, dict):
        raise CIntakeError(f"{METADATA_FILE}: {where} is not an object")
    size, scale = entry.get("original_size"), entry.get("scale")
    is_size = isinstance(size, list) and len(size) == 2 and all(type(side) is int and side > 0 for side in size)
    if size is not None and not is_size:
        raise CIntakeError(f"{METADATA_FILE}: {where}: original_size is not [width, height]")
    if scale is not None and not (type(scale) is int and scale > 0):
        raise CIntakeError(f"{METADATA_FILE}: {where}: scale is not a whole number above 0")
    origin, license_text = entry.get("origin", defaults.origin), entry.get("license", defaults.license)
    is_repainted = entry.get("is_repainted", False)
    if not isinstance(origin, str) or not isinstance(license_text, str) or not isinstance(is_repainted, bool):
        raise CIntakeError(f"{METADATA_FILE}: {where}: origin and license are texts, is_repainted true or false")
    return SReplacementInfo(tuple(size) if size else None, scale, is_repainted, origin, license_text)


def _keep_all(_key: str) -> bool:
    return True


def _color(_key: str) -> str:
    return COLOR


class CTextureIntake:
    """The files of one set of replacements, checked against the game's on first ask (docs/texture-intake.md).
    ``is_texture(key)`` and ``map_kind(key)`` come from the game part; ``cache_dir`` receives an archive's files when
    a reader needs a real path."""

    def __init__(
        self,
        root: Path,
        *,
        is_texture: Callable[[str], bool] = _keep_all,
        map_kind: Callable[[str], str] = _color,
        cache_dir: Path | None = None,
    ) -> None:
        self.m_root = Path(root)
        self.m_is_texture, self.m_map_kind = is_texture, map_kind
        self.m_cache_dir = (
            cache_dir or buildcache.cache_base() / "texture-intake" / buildcache.digest(str(self.m_root))[:12]
        )
        self._m_archive: CRdaArchive | None = None
        self._m_files: dict[str, str] = {}  # key -> the file's path (a folder) or its stored path (an archive)
        self._m_checked: dict[str, SReplacement] = {}
        metadata = self._index()
        self.m_defaults, self.m_infos = read_metadata(metadata) if metadata is not None else (SReplacementInfo(), {})

    def __reduce__(self):
        """A worker process opens the set again from where it is, with the same game part."""
        return _opened, (self.m_root, self.m_is_texture, self.m_map_kind, self.m_cache_dir)

    def _index(self) -> bytes | None:
        """Every file of the folder or archive by key; the bytes of ``intake.json``, None without one."""
        if self.m_root.is_file():
            try:
                self._m_archive = CRdaArchive(self.m_root, cache_dir=self.m_cache_dir / "index")
                self._m_files = {normalize(entry.path): entry.path for entry in self._m_archive}
                stored = self._m_files.pop(METADATA_FILE, None)
                return self._m_archive.read(stored) if stored is not None else None
            except (CRdaError, OSError) as error:
                raise CIntakeError(f"{self.m_root}: not an archive that reads ({error})") from error
        if not self.m_root.is_dir():
            raise FileNotFoundError(f"texture intake: {self.m_root} is neither a folder nor an archive")
        self._m_files = {
            normalize(path.relative_to(self.m_root).as_posix()): str(path)
            for path in self.m_root.rglob("*")
            if path.is_file()
        }
        stored = self._m_files.pop(METADATA_FILE, None)
        return Path(stored).read_bytes() if stored is not None else None

    def keys(self) -> list[str]:
        """Every file of the set by its game path, sorted (``intake.json`` not among them)."""
        return sorted(self._m_files)

    def read_bytes(self, key: str) -> bytes:
        """The replacement's bytes; ``FileNotFoundError`` when the set has none for ``key``."""
        stored = self._m_files.get(key)
        if stored is None:
            raise FileNotFoundError(key)
        return self._m_archive.read(stored) if self._m_archive is not None else Path(stored).read_bytes()

    def path(self, key: str) -> Path:
        """A real file of the replacement: the folder's own, or the archive's copied into the cache folder."""
        if self._m_archive is None:
            return Path(self._m_files[key])
        target = self.m_cache_dir / "files" / key
        if not target.is_file():
            buildcache.write_atomic(target, self.read_bytes(key))
        return target

    def accepted(self, key: str, read_original: Callable[[], bytes]) -> SReplacement | None:
        """The replacement of ``key`` when the set has one and it passes every check; None otherwise. Checked once:
        ``read_original()`` gives the game's file."""
        if key not in self._m_files:
            return None
        if key not in self._m_checked:
            self._m_checked[key] = self.check(key, read_original())
        found = self._m_checked[key]
        return found if found.is_used else None

    def check(self, key: str, original: bytes) -> SReplacement:
        """The state of the replacement of ``key`` against the game's file ``original``: used, or refused and why."""
        info = self.m_infos.get(key, self.m_defaults)
        record = SReplacement(key, self.describe(key), origin=info.origin, license=info.license)
        kind = kind_of(key)
        if kind is None or not self.m_is_texture(key):
            return replace(record, problem="not a texture the game part takes")
        try:
            original_head, data = read_head(original, kind), self.read_bytes(key)
            head = read_head(data, kind)
            record = replace(record, size_px=head.size_px, original_size_px=original_head.size_px)
            scale = check_heads(original_head, head, self.m_map_kind(key))
            _check_stated(info, original_head.size_px, scale)
            check_likeness(decode(original, kind), decode(data, kind), scale, self.m_map_kind(key), info.is_repainted)
        except (CImageHeadError, CIntakeError, OSError) as error:
            return replace(record, problem=str(error))
        return replace(record, scale=scale)

    def describe(self, key: str) -> str:
        """Where the replacement is read from: ``<archive>!<stored path>`` or the folder's file."""
        stored = self._m_files.get(key, key)
        return f"{self.m_root.name}!{stored}" if self._m_archive is not None else stored

    def report(self, read_original: Callable[[str], bytes | None]) -> list[SReplacement]:
        """Every file of the set with its state; ``read_original(key)`` gives the game's file, None where the game
        has none (such a file is refused, never added)."""
        out = []
        for key in self.keys():
            if key not in self._m_checked:
                original = read_original(key)
                if original is None:
                    out.append(SReplacement(key, self.describe(key), problem="the game has no file at this path"))
                    continue
                self._m_checked[key] = self.check(key, original)
            out.append(self._m_checked[key])
        return out

    def fingerprint(self) -> str:
        """What changes when the set does: each file's path, size and time, or the archive's (a run's fingerprint)."""
        if self._m_archive is not None:
            return buildcache.fingerprint([self.m_root])
        parts: list[str | int] = []
        for key in self.keys():
            stat = Path(self._m_files[key]).stat()
            parts += [key, stat.st_size, stat.st_mtime_ns]
        metadata = self.m_root / METADATA_FILE
        return buildcache.digest(*parts, metadata.read_bytes() if metadata.is_file() else None)


def _opened(root: Path, is_texture, map_kind, cache_dir: Path) -> CTextureIntake:
    return CTextureIntake(root, is_texture=is_texture, map_kind=map_kind, cache_dir=cache_dir)


def summary(records: list[SReplacement]) -> str:
    """The one line a run says about the set."""
    used = sum(record.is_used for record in records)
    return f"texture intake: {used} used, {len(records) - used} refused"


def report_document(root: Path, records: list[SReplacement]) -> dict:
    """Every file of the set with its state, as data: used (its scale, sizes, origin, license) or refused and why."""
    used = [record for record in records if record.is_used]
    return {
        "set": str(root),
        "used": len(used),
        "refused": len(records) - len(used),
        "files": [asdict(record) for record in records],
    }


def write_report(path: Path, root: Path, records: list[SReplacement]) -> dict:
    """``report_document`` written whole to ``path``; returns it."""
    document = report_document(root, records)
    buildcache.write_atomic(path, (json.dumps(document, indent=1) + "\n").encode("utf-8"))
    return document


def _check_stated(info: SReplacementInfo, original_size_px: tuple[int, int], scale: int) -> None:
    """``intake.json``'s stated original size and scale against the measured ones (checked, never taken)."""
    if info.original_size is not None and info.original_size != original_size_px:
        size = f"{original_size_px[0]} x {original_size_px[1]}"
        raise CIntakeError(
            f"made for an original of {info.original_size[0]} x {info.original_size[1]}; the game's is {size}"
        )
    if info.scale is not None and info.scale != scale:
        raise CIntakeError(f"stated scale {info.scale}, measured {scale}")


def from_option(
    path: Path | None, *, is_texture: Callable[[str], bool] = _keep_all, map_kind: Callable[[str], str] = _color
) -> CTextureIntake | None:
    """The set the option names, else ``ANNO_TEXTURE_INTAKE_DIR``; None when neither names one (the intake is off)."""
    chosen = path or (Path(os.environ[ENV]) if os.environ.get(ENV) else None)
    if chosen is None:
        return None
    return CTextureIntake(Path(chosen), is_texture=is_texture, map_kind=map_kind)
