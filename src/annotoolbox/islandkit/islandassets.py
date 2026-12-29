"""The island editor's models as files: a mesh as glTF, a texture as PNG, an effect's texture, a banner's cards.

``CIslandAssets`` is the mixin ``IslandEditor`` takes these from; it needs the editor's ``files``, ``texture_file``,
``texture_failure`` store and its cache (``_cached``, ``_lock``). Meshes and textures are converted once and kept in
the cache (``docs/apps/island-editor.md``).
"""

from __future__ import annotations

import io
import tempfile
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import numpy as np

from ..infra.buildcache import write_atomic
from ..models import fileresolve
from ..render.particlefx import load_rdp

MEAN_MIP_PX = 64  # the mip a mean colour is taken from: the mean of a box-filtered mip is the full map's, near enough


@contextmanager
def whole_file(out: Path) -> Iterator[Path]:
    """A scratch path to make a cached file at: ``out`` appears whole when the block ends, so a killed editor never
    leaves half a file that later reads take for a finished one."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True, prefix="a2070_cache_") as temp_dir:
        scratch = Path(temp_dir) / out.name
        yield scratch
        write_atomic(out, scratch.read_bytes())


class CIslandAssets:
    """The island editor's models as files (see the module)."""

    m_files: Any  # the game's files the island's models come from (``CIslandEditor`` sets them)

    # what ``CIslandEditor`` gives: a cached file's path by key, its lock, a texture's file
    def _cached(self, key: str, suffix: str) -> Path:
        raise NotImplementedError

    def _lock(self, path: Path) -> threading.Lock:
        raise NotImplementedError

    def texture_file(self, name: str) -> str:
        raise NotImplementedError

    def banner(self, rdm: str) -> dict:
        """A banner-leaf mesh's cards (``rdmbanner.read_banner``): the view turns them to the camera."""
        from ..formats.rdmbanner import read_banner

        return read_banner(self.m_files.read(rdm))

    def mesh_glb(self, rdm: str, material: int | None = None) -> bytes:
        """The mesh as binary glTF, converted once (the key names the writer: an older cache holds other files);
        with ``material``, only its submeshes drawn with that material number."""
        out = self._cached(rdm + "|rdmglb" + (f"|{material}" if material is not None else ""), ".glb")
        with self._lock(out):
            if not out.is_file():
                self._convert_mesh(rdm, out, material)
        return out.read_bytes()

    def kept_box(self, key: str, rdm: str) -> bytes | None:
        """The box kept for a part's mesh (``key``: its mesh key), or None: not made yet, or the mod holds the mesh
        (a mod's mesh can change under its name, so its box is not kept)."""
        if self.m_files.where(rdm) == "mod":
            return None
        out = self._cached(f"{key}|box1", ".box")
        try:
            return out.read_bytes()
        except OSError:
            return None

    def keep_box(self, key: str, rdm: str, data: bytes) -> None:
        """Keep a part's box (``kept_box``); a table that cannot be written (a full disk, a folder gone) keeps nothing
        and the model is made ready all the same."""
        if self.m_files.where(rdm) != "mod":
            try:
                write_atomic(self._cached(f"{key}|box1", ".box"), data)
            except OSError:
                pass

    def _convert_mesh(self, rdm: str, out: Path, material: int | None = None) -> None:
        from ..formats.rdmglb import rdm_to_glb
        from ..formats.rdmread import CRdmReadError

        try:
            write_atomic(out, rdm_to_glb(self.m_files.read(rdm), material))
        except CRdmReadError as error:
            raise FileNotFoundError(f"cannot read the mesh {rdm}: {error}") from error

    def texture_png(
        self, psd: str, is_normal_map: bool = False, is_opaque: bool = False, use_alpha: bool = False
    ) -> bytes:
        """A texture as PNG; ``is_normal_map``: as a plain normal map (``full_normal``); ``is_opaque``: without
        its alpha (a ground texture's alpha is a blend weight, not transparency); ``use_alpha``: only that
        alpha, as grey (the game's blend mask, rendering/terrain-materials 1.3)."""
        out = self._cached(
            psd + ("|normal" if is_normal_map else "|opaque" if is_opaque else "|alpha" if use_alpha else ""), ".png"
        )
        with self._lock(out):
            if not out.is_file():
                try:
                    with whole_file(out) as scratch:
                        self._convert_texture(psd, scratch)
                        finish_png(scratch, is_normal_map, is_opaque, use_alpha)
                except (OSError, KeyError, ValueError) as error:  # listed in the Checks tab, drawn as missing
                    self.texture_failure(psd, error)
                    raise
        return out.read_bytes()

    def swatch_rgb(self, psd: str, side_px: int) -> bytes:
        """A texture's colours without its alpha as a ``side_px`` square of RGB bytes (the Material Gallery's
        pictures), made once from a small mip: decoded whole at every open it held the interpreter for a minute
        (performance.md 6, item 5)."""
        out = self._cached(f"{psd}|swatch{side_px}|mip", ".rgb")
        with self._lock(out):
            if out.is_file():
                raw = out.read_bytes()
                if len(raw) == side_px * side_px * 3:
                    return raw
            raw = self._small_picture(psd, side_px).resize((side_px, side_px)).tobytes()
            write_atomic(out, raw)
        return raw

    def plain_color(self, psd: str) -> tuple[int, int, int]:
        """A texture's mean colour (``mean_of`` a small mip), kept: the plain ground of the game's islands decoded
        every material's whole map at each open."""
        out = self._cached(f"{psd}|meancolor|mip", ".rgb")
        with self._lock(out):
            if out.is_file():
                raw = out.read_bytes()
                if len(raw) == 3:
                    return raw[0], raw[1], raw[2]
            color = mean_of(self._small_picture(psd, MEAN_MIP_PX))
            write_atomic(out, bytes(color))
        return color

    def _small_picture(self, psd: str, side_px: int):
        """A texture's colours without its alpha as a PIL image decoded from the smallest mip that covers
        ``side_px`` (a swatch needs no more than that, and the full map's decode and PNG are the open's cost). A file
        the decoders do not read goes the long way, through ``texture_png``, which also records why it failed."""
        from PIL import Image

        try:
            rgba = fileresolve.decode(self.m_files.read(self.texture_file(psd)), 1 << max(0, side_px - 1).bit_length())
        except (fileresolve.CDecodeError, OSError, KeyError):
            return Image.open(io.BytesIO(self.texture_png(psd, is_opaque=True))).convert("RGB")
        return Image.fromarray(np.ascontiguousarray(rgba[..., :3]), "RGB")

    def texture_failure(self, name: str, error: Exception) -> None:
        """Keep why a texture did not load (``file_problems``)."""
        self.__dict__.setdefault("m_texture_failures", {})[name] = f"{type(error).__name__}: {error}"

    def effect(self, path: str) -> list:
        """The effects of a baked particle file (``particlefx``), read from the mod first, then the game."""
        return [load_rdp(self.m_files.read(path), path)]

    def effect_texture_png(self, dds: str) -> bytes:
        """The texture of an effect (the file the game loads for its reference) as PNG, made once."""
        out = self._cached(dds + "|effect", ".png")
        with self._lock(out):
            if not out.is_file():
                try:
                    with whole_file(out) as scratch:
                        self._dds_to_png(self.texture_file(dds), scratch)
                except (OSError, KeyError, ValueError) as error:
                    self.texture_failure(dds, error)
                    raise
        return out.read_bytes()

    def _convert_texture(self, psd: str, out: Path) -> None:
        self._dds_to_png(self.texture_file(psd), out)

    def _dds_to_png(self, dds: str, out: Path) -> None:
        """A texture file as PNG, decoded in process (``fileresolve.decode``: every format the games use); texconv
        only for a file those decoders do not read."""
        from PIL import Image

        from ..models.textures.texturelayer import dds_to_png

        data = self.m_files.read(dds)
        try:
            Image.fromarray(fileresolve.decode(data), "RGBA").save(out, "PNG")
            return
        except fileresolve.CDecodeError:
            pass
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True, prefix="a2070_editor_") as temp_dir:
            source = Path(temp_dir) / Path(dds).name
            source.write_bytes(data)
            dds_to_png(source, Path(temp_dir)).replace(out)


def mean_of(image) -> tuple[int, int, int]:
    """The mean colour of a PIL image: its RGB averaged over the whole by a box filter, as 8-bit values."""
    from PIL import Image

    red, green, blue = image.convert("RGB").resize((1, 1), Image.Resampling.BOX).tobytes()
    return red, green, blue


def mean_color(png: bytes) -> tuple[int, int, int]:
    """The mean colour of a PNG's picture (``mean_of``)."""
    from PIL import Image

    with Image.open(io.BytesIO(png)) as image:
        return mean_of(image)


def finish_png(png: Path, is_normal_map: bool, is_opaque: bool, should_use_alpha: bool = False) -> None:
    from PIL import Image

    if is_normal_map or is_opaque or should_use_alpha:
        with Image.open(png) as image:
            done = finish_image(image, is_normal_map, is_opaque, should_use_alpha)
        done.save(png, "PNG")


def finish_image(image, is_normal_map: bool, is_opaque: bool, should_use_alpha: bool = False):
    """``finish_png`` on a PIL image in memory: a plain normal map (``full_normal``), opaque RGB or the alpha as RGB."""
    if is_normal_map:
        return full_normal(image)
    if is_opaque:
        return image.convert("RGB")
    if should_use_alpha:
        return image.convert("RGBA").getchannel("A").convert("RGB")
    return image


def full_normal(image):
    """An Anno normal map (RG normal, B empty, A gloss) as a plain one: B rebuilt, A opaque. An image
    decoded with premultiplied alpha blacked out the whole normal where the gloss was near 0."""
    from PIL import Image

    rgba = np.asarray(image.convert("RGBA"), np.float32)
    normal_xy = rgba[..., :2] / 127.5 - 1
    z = np.sqrt(np.clip(1 - (normal_xy**2).sum(axis=-1), 0, 1))
    rgb = np.dstack([rgba[..., :2], (z + 1) * 127.5])
    return Image.fromarray(np.clip(np.round(rgb), 0, 255).astype(np.uint8), "RGB")
