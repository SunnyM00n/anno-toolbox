"""Find the assets Anno 2205 shares with Anno 2070: by name, and by what a texture looks like.

2205 reuses and refines some of 2070's assets (docs/rendering/assets-from-2205.md). ``asset_name`` and
``name_twins`` pair the two games' files by the folder name of the asset; ``dds_info`` and ``dds_signature`` read a
texture's size and a 16 x 16 grey thumbnail (from the smallest mip, so a large file costs no full decode), and
``signature_similarity`` compares two thumbnails. Pillow and numpy are needed for the thumbnails only.
"""

from __future__ import annotations

import io
import struct
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

# the folders an asset keeps its files in; the asset is the folder above them
PART_FOLDERS = frozenset({"rdm", "maps", "anim", "anims", "lod0", "lod1", "lod2", "textures"})
GAME_ROOTS = ("addondata/", "data/")
BLOCK_BYTES = {b"DXT1": 8, b"ATI1": 8, b"BC4U": 8, b"DXT3": 16, b"DXT5": 16, b"ATI2": 16, b"BC5U": 16}
DXGI_BLOCK_BYTES = {70: 8, 71: 8, 72: 8, 73: 16, 74: 16, 75: 16, 76: 16, 77: 16, 78: 16, 79: 8, 80: 8, 81: 8}
DXGI_BLOCK_BYTES.update({82: 16, 83: 16, 84: 16})
DXGI_BLOCK_BYTES.update({94: 16, 95: 16, 96: 16, 97: 16, 98: 16, 99: 16})
THUMBNAIL = 16


@dataclass(frozen=True)
class SDdsInfo:
    width: int
    height: int
    mips: int
    format: str  # the FourCC, the DXGI number of a DX10 file, or "RGBA" for an uncompressed one
    block: int  # bytes per 4 x 4 block, 0 for an uncompressed file
    bits: int  # bits per pixel of an uncompressed file


@dataclass(frozen=True)
class STwin:
    name: str  # the asset's folder name
    path_a: str  # its folder in the first game
    path_b: str
    shared: int  # file names both folders hold


def strip_root(path: str) -> str:
    """A game path without ``data/`` or ``addondata/`` in front, lower case."""
    path = path.lower().replace("\\", "/")
    for root in GAME_ROOTS:
        if path.startswith(root):
            return path[len(root) :]
    return path


def asset_folder(path: str) -> str:
    """The folder of the asset a file belongs to (``.../x/rdm/x_lod0.rdm`` -> ``.../x``)."""
    parts = strip_root(path).split("/")[:-1]
    while parts and parts[-1] in PART_FOLDERS:
        parts.pop()
    return "/".join(parts)


def asset_name(path: str) -> str:
    return asset_folder(path).rsplit("/", 1)[-1]


def name_twins(paths_a: Iterable[str], paths_b: Iterable[str], min_shared: int = 1) -> list[STwin]:
    """Asset folders of the two games with the same folder name that also hold a file of the same name."""
    folders: list[dict[str, dict[str, set[str]]]] = []
    for paths in (paths_a, paths_b):
        found: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
        for path in paths:
            folder = asset_folder(path)
            if folder:
                found[folder.rsplit("/", 1)[-1]][folder].add(path.lower().rsplit("/", 1)[-1])
        folders.append(found)
    out = []
    for name in sorted(set(folders[0]) & set(folders[1])):
        for folder_a, files_a in folders[0][name].items():
            for folder_b, files_b in folders[1][name].items():
                shared = len(files_a & files_b)
                if shared >= min_shared:
                    out.append(STwin(name, folder_a, folder_b, shared))
    return out


def dds_info(data: bytes) -> SDdsInfo | None:
    if len(data) < 128 or data[:4] != b"DDS ":
        return None
    height, width = struct.unpack_from("<2I", data, 12)
    mips = max(1, struct.unpack_from("<I", data, 28)[0])
    flags, fourcc, bits = struct.unpack_from("<I4sI", data, 80)
    if fourcc == b"DX10" and len(data) >= 148:
        dxgi = struct.unpack_from("<I", data, 128)[0]
        return SDdsInfo(width, height, mips, f"DXGI{dxgi}", DXGI_BLOCK_BYTES.get(dxgi, 16), 0)
    if flags & 4:  # the pixel format carries a FourCC
        return SDdsInfo(width, height, mips, fourcc.decode("latin-1"), BLOCK_BYTES.get(fourcc, 16), 0)
    return SDdsInfo(width, height, mips, "RGBA", 0, bits)


def _level_bytes(info: SDdsInfo, width: int, height: int) -> int:
    if info.block:
        return max(1, (width + 3) // 4) * max(1, (height + 3) // 4) * info.block
    return width * height * info.bits // 8


def small_level(data: bytes, info: SDdsInfo, target: int = 32) -> tuple[int, int, int, int] | None:
    """(level, width, height, offset) of the first mip whose short side is at most ``target``, None when the
    chain runs out of the file before one is found."""
    offset = 148 if info.format.startswith("DXGI") else 128
    width, height = info.width, info.height
    for level in range(info.mips):
        size = _level_bytes(info, width, height)
        if min(width, height) <= target or level == info.mips - 1:
            return (level, width, height, offset) if offset + size <= len(data) else None
        offset += size
        width, height = max(1, width // 2), max(1, height // 2)
    return None


def dds_signature(data: bytes) -> bytes | None:
    """A 16 x 16 grey thumbnail of a texture (256 bytes), made from a small mip; None for what Pillow cannot decode."""
    info = dds_info(data)
    if info is None:
        return None
    level = small_level(data, info)
    if level is None:
        return None
    _, width, height, offset = level
    head = bytearray(data[: 148 if info.format.startswith("DXGI") else 128])
    struct.pack_into("<2I", head, 12, height, width)
    struct.pack_into("<I", head, 20, _level_bytes(info, width, height))
    struct.pack_into("<I", head, 28, 1)
    try:
        from PIL import Image

        image = Image.open(io.BytesIO(bytes(head) + data[offset : offset + _level_bytes(info, width, height)]))
        image = image.convert("RGBA")
        grey = image.convert("L").resize((THUMBNAIL, THUMBNAIL), Image.Resampling.BILINEAR)
        return grey.tobytes()
    except Exception:  # an unsupported format or a damaged file: no signature
        return None


@dataclass(frozen=True)
class SMeshStats:
    triangles: int
    vertices: int
    bones: int  # joints of the first skeleton, 0 for a static mesh
    clips: int  # animations the file holds
    box: tuple[float, float, float]  # size of the stored bounding boxes joined (x, y, z)


def mesh_stats(data: bytes) -> SMeshStats | None:
    """What two ``.rdm`` files of one asset are compared by; None for a file the reader rejects."""
    from ..formats.rdmread import CRdmReadError, read_rdm

    try:
        rdm = read_rdm(data)
    except (CRdmReadError, ValueError, struct.error, IndexError):
        return None
    triangles = sum(len(mesh.indices) for mesh in rdm.meshes) // 3
    vertices = sum(mesh.vertex_count for mesh in rdm.meshes)
    boxes = [mesh.bbox for mesh in rdm.meshes if any(mesh.bbox)]
    low = [min(box[k] for box in boxes) for k in range(3)] if boxes else [0.0] * 3
    high = [max(box[k + 3] for box in boxes) for k in range(3)] if boxes else [0.0] * 3
    bones = len(rdm.skeletons[0].joints) if rdm.skeletons else 0
    return SMeshStats(
        triangles, vertices, bones, len(rdm.animations), (high[0] - low[0], high[1] - low[1], high[2] - low[2])
    )


def signature_similarity(a: bytes, b: bytes) -> float:
    """The correlation of two thumbnails, -1 to 1 (1 for the same picture, whatever its brightness and contrast);
    0 when one of them is a flat colour."""
    import numpy as np

    x = np.frombuffer(a, dtype=np.uint8).astype(np.float64)
    y = np.frombuffer(b, dtype=np.uint8).astype(np.float64)
    x -= x.mean()
    y -= y.mean()
    norm = float(np.sqrt((x * x).sum() * (y * y).sum()))
    return float((x * y).sum() / norm) if norm > 1e-9 else 0.0
