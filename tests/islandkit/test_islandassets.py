"""What the island editor keeps of its models (``islandkit.islandassets``): a texture's mean colour and a part's box are
made once, kept under their key, and not kept for what a mod holds."""

from __future__ import annotations

import io
import threading

import pytest

Image = pytest.importorskip("PIL.Image")

from tests.ddsfiles import dx10, header  # noqa: E402

from annotoolbox.islandkit import islandassets  # noqa: E402
from annotoolbox.models import fileresolve  # noqa: E402


def _png(colors: list[tuple[int, int, int]]) -> bytes:
    out = io.BytesIO()
    picture = Image.new("RGB", (len(colors), 1))
    picture.putdata(colors)
    picture.save(out, "PNG")
    return out.getvalue()


def _mipped_dds(size_px: int) -> bytes:
    """A DX10 R8G8B8A8 file of a smooth, slightly noisy picture with every mip down to 1 texel (box filtered)."""
    import numpy as np

    rng = np.random.default_rng(3)
    ramp = np.linspace(0, 255, size_px)
    rgb = np.stack(
        [np.add.outer(ramp, ramp) / 2, np.add.outer(ramp, ramp[::-1]) / 2, np.full((size_px,) * 2, 90.0)], -1
    )
    picture = Image.fromarray(np.clip(rgb + rng.normal(0, 6, rgb.shape), 0, 255).astype(np.uint8), "RGB").convert(
        "RGBA"
    )
    levels, side = [], size_px
    while True:
        levels.append(np.asarray(picture.resize((side, side), Image.Resampling.BOX)).tobytes())
        if side == 1:
            break
        side //= 2
    return header(size_px, size_px, len(levels)) + dx10(28) + b"".join(levels)


class FakeFiles:
    """``where`` over a set of paths a mod holds, and ``read`` over the textures it was given; it counts the reads."""

    def __init__(self, in_mod: frozenset[str] = frozenset(), textures: dict[str, bytes] | None = None) -> None:
        self.m_in_mod, self.m_textures, self.m_reads = in_mod, textures or {}, 0

    def where(self, path: str) -> str:
        return "mod" if path in self.m_in_mod else "game"

    def read(self, path: str) -> bytes:
        self.m_reads += 1
        return self.m_textures[path]


class FakeAssets(islandassets.CIslandAssets):
    """The mixin over a folder for its cache and a PNG per texture; it counts the PNGs made."""

    def __init__(self, folder, in_mod: frozenset[str] = frozenset(), textures: dict[str, bytes] | None = None) -> None:
        self.m_folder, self.m_files, self.m_pngs, self.m_lock = folder, FakeFiles(in_mod, textures), 0, threading.Lock()

    def _cached(self, key: str, suffix: str):
        return self.m_folder / (str(abs(hash(key))) + suffix)

    def _lock(self, path):
        return self.m_lock

    def texture_file(self, name: str) -> str:
        return name

    def texture_png(self, psd: str, **_options) -> bytes:
        self.m_pngs += 1
        return _png([(10, 20, 30), (30, 40, 50)])


def test_the_mean_color_is_the_box_filtered_one():
    assert islandassets.mean_color(_png([(10, 20, 30), (30, 40, 50)])) == (20, 30, 40)


def test_a_mean_color_is_made_once_and_a_damaged_entry_is_made_again(tmp_path):
    assets = FakeAssets(tmp_path, textures={"a.psd": _mipped_dds(128)})
    first = assets.plain_color("a.psd")
    assert assets.m_files.m_reads == 1 and assets.m_pngs == 0  # decoded from the file, no PNG made
    assert assets.plain_color("a.psd") == first and assets.m_files.m_reads == 1
    for entry in tmp_path.glob("*.rgb"):
        entry.write_bytes(b"xy")  # not three bytes
    assert assets.plain_color("a.psd") == first and assets.m_files.m_reads == 2


def test_a_mean_color_from_a_small_mip_is_near_the_one_of_the_whole_map():
    """Stated tolerance: each channel of the mean within 3 of 255 of the one over the 512 px level (the mips are the
    box filter of it, so only the 8-bit rounding of each mip differs)."""
    dds = _mipped_dds(512)
    whole = fileresolve.decode(dds, 512)
    old = islandassets.mean_of(Image.fromarray(whole[..., :3], "RGB"))
    new = FakeAssets(None, textures={"a.psd": dds})._small_picture("a.psd", islandassets.MEAN_MIP_PX)
    assert new.size == (64, 64)
    assert max(abs(a - b) for a, b in zip(old, islandassets.mean_of(new), strict=True)) <= 3


def test_a_swatch_is_made_from_a_small_mip_and_looks_like_the_one_from_the_whole_map(tmp_path):
    """Stated tolerance, between the 44 px swatch from the 512 px level (the old way: PNG, resize) and the new one from
    the 64 px mip: on this smooth picture the mean over the pixels is within 1 of 255 and none is off by more than 6
    (measured 0.3 and 2; another filter, the same picture; a real texture with fine detail differs more)."""
    import numpy as np

    dds = _mipped_dds(512)
    assets = FakeAssets(tmp_path, textures={"a.psd": dds})
    raw = assets.swatch_rgb("a.psd", 44)
    whole = Image.fromarray(fileresolve.decode(dds, 512)[..., :3], "RGB").resize((44, 44))
    difference = np.abs(np.frombuffer(raw, np.uint8).astype(int) - np.frombuffer(whole.tobytes(), np.uint8).astype(int))
    assert len(raw) == 44 * 44 * 3 and assets.m_pngs == 0
    assert difference.mean() <= 1 and difference.max() <= 6
    assert assets.swatch_rgb("a.psd", 44) == raw and assets.m_files.m_reads == 1  # kept


def test_a_file_the_decoders_do_not_read_goes_through_the_png(tmp_path):
    assets = FakeAssets(tmp_path, textures={"a.psd": b"DDS " + bytes(8)})  # a header too short to decode
    assert assets.plain_color("a.psd") == (20, 30, 40) and assets.m_pngs == 1


def test_a_picture_that_does_not_decode_raises_and_keeps_nothing(tmp_path):
    assets = FakeAssets(tmp_path, textures={"a.psd": b"not a picture"})
    assets.texture_png = lambda _psd, **_options: b"not a picture"
    with pytest.raises(OSError):
        assets.plain_color("a.psd")
    assert not list(tmp_path.glob("*.rgb"))


def test_a_box_is_kept_by_key_and_not_for_a_mod_mesh(tmp_path):
    assets = FakeAssets(tmp_path, frozenset({"mod.rdm"}))
    assert assets.kept_box("glb:a.rdm", "a.rdm") is None
    assets.keep_box("glb:a.rdm", "a.rdm", b"box")
    assert assets.kept_box("glb:a.rdm", "a.rdm") == b"box" and assets.kept_box("glb:b.rdm", "b.rdm") is None
    assets.keep_box("glb:mod.rdm", "mod.rdm", b"box")
    assert assets.kept_box("glb:mod.rdm", "mod.rdm") is None
    assert len(list(tmp_path.glob("*.box"))) == 1


def test_a_box_that_cannot_be_written_is_not_an_error(tmp_path, monkeypatch):
    """A full disk or a cache folder that is gone must not leave the model unready: nothing is kept, nothing raises."""

    def refuse(*_args, **_kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(islandassets, "write_atomic", refuse)
    assets = FakeAssets(tmp_path)
    assets.keep_box("glb:a.rdm", "a.rdm", b"box")
    assert assets.kept_box("glb:a.rdm", "a.rdm") is None
