"""What the island editor keeps of its models (``editor.islandassets``): a texture's mean colour and a part's box are
made once, kept under their key, and not kept for what a mod holds."""

from __future__ import annotations

import io
import threading

import pytest

Image = pytest.importorskip("PIL.Image")

from annotoolbox.editor import islandassets  # noqa: E402


def _png(colors: list[tuple[int, int, int]]) -> bytes:
    out = io.BytesIO()
    picture = Image.new("RGB", (len(colors), 1))
    picture.putdata(colors)
    picture.save(out, "PNG")
    return out.getvalue()


class FakeFiles:
    """``where`` over a set of paths a mod holds."""

    def __init__(self, in_mod: frozenset[str] = frozenset()) -> None:
        self.m_in_mod = in_mod

    def where(self, path: str) -> str:
        return "mod" if path in self.m_in_mod else "game"


class FakeAssets(islandassets.CIslandAssets):
    """The mixin over a folder for its cache and a PNG per texture; it counts the PNGs made."""

    def __init__(self, folder, in_mod: frozenset[str] = frozenset()) -> None:
        self.m_folder, self.m_files, self.m_pngs, self.m_lock = folder, FakeFiles(in_mod), 0, threading.Lock()

    def _cached(self, key: str, suffix: str):
        return self.m_folder / (str(abs(hash(key))) + suffix)

    def _lock(self, path):
        return self.m_lock

    def texture_png(self, psd: str, **_options) -> bytes:
        self.m_pngs += 1
        return _png([(10, 20, 30), (30, 40, 50)])


def test_the_mean_color_is_the_box_filtered_one():
    assert islandassets.mean_color(_png([(10, 20, 30), (30, 40, 50)])) == (20, 30, 40)


def test_a_mean_color_is_made_once_and_a_damaged_entry_is_made_again(tmp_path):
    assets = FakeAssets(tmp_path)
    assert assets.plain_color("a.psd") == (20, 30, 40) and assets.m_pngs == 1
    assert assets.plain_color("a.psd") == (20, 30, 40) and assets.m_pngs == 1
    for entry in tmp_path.glob("*.rgb"):
        entry.write_bytes(b"xy")  # not three bytes
    assert assets.plain_color("a.psd") == (20, 30, 40) and assets.m_pngs == 2


def test_a_picture_that_does_not_decode_raises_and_keeps_nothing(tmp_path):
    assets = FakeAssets(tmp_path)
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
