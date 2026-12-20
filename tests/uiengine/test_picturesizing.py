"""``DynamicImageSizing`` and ``FillMode``: a picture that replaces another at run time is sized by the ratio of its size
to the first picture's; a picture drawn first, or any in the design view, keeps its box."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import image_node

from annotoolbox.formats import phoenix, phoenixedit, phoenixread, phoenixwrite
from annotoolbox.uicore.drawlist import SDrawItem
from annotoolbox.uiengine import picturesizing as p

FIRST_PATH, SECOND_PATH = "data/ui/a_16x16.png", "data/ui/b_32x8.png"
KEYS = {FIRST_PATH: (str(uuid.uuid5(uuid.NAMESPACE_URL, "first")), (16.0, 16.0)),
        SECOND_PATH: (str(uuid.uuid5(uuid.NAMESPACE_URL, "second")), (32.0, 8.0))}  # fmt: skip


class _Files:
    """A game with two image files."""

    def __init__(self) -> None:
        self.m_roots = {}
        for path, (key, size) in KEYS.items():
            asset = phoenixedit.image_asset(SCHEMA, key, path, size, VERSIONS)
            self.m_roots[key] = phoenixread.load(phoenixwrite.write_file(SCHEMA, "IM", asset, VERSIONS), SCHEMA).m_root

    def of_kind(self, kind: str):
        return [SimpleNamespace(key=key) for key in self.m_roots]

    def root(self, key: str):
        return self.m_roots.get(key)


def _ctx(is_playing: bool = True) -> SimpleNamespace:
    files = _Files()
    return SimpleNamespace(m_play={} if is_playing else None, m_first_pictures={}, m_files=files,
                           root=files.root)  # fmt: skip


def _node(sizing: int = 1, fill: int = 0, path: str = FIRST_PATH) -> dict:
    """A picture holding the ``Image`` asset of ``path``."""
    node = image_node("Picture")
    phoenixedit.set_raw(node, "Image", phoenix.ref_bytes(phoenixedit.IMAGE_ASSET, KEYS[path][0]))
    phoenixedit.set_field(node, "DynamicImageSizing", sizing)
    phoenixedit.set_field(node, "FillMode", fill)
    return node


def _item() -> SDrawItem:
    return SDrawItem("image", (2.0, 0.0, 0.0, 2.0, 100.0, 50.0), (16.0, 16.0))


def test_own_size_scales_the_box_by_the_ratio_of_the_pictures():
    found = p.quad(p.OWN_SIZE, (16.0, 16.0), (16.0, 16.0), (32.0, 8.0), (1.0, 1.0), (1.0, 1.0))
    assert found == p.SQuad((0.0, 0.0), (32.0, 8.0))


def test_keeping_the_aspect_gives_one_factor_and_centres_the_other_axis():
    found = p.quad(p.KEEP_ASPECT, (16.0, 16.0), (16.0, 16.0), (32.0, 8.0), (1.0, 1.0), (1.0, 1.0))
    assert found.size == (8.0, 8.0) and found.offset == (4.0, 0.0)  # the axis of the smaller ratio keeps its own
    scaled = p.quad(p.KEEP_ASPECT, (16.0, 16.0), (16.0, 16.0), (32.0, 8.0), (1.0, 2.0), (1.0, 2.0))
    assert scaled.size == (16.0, 8.0) and scaled.offset == (0.0, 0.0)  # r x scale is (2, 1): y keeps r, x gets 1


def test_cover_crops_the_axis_of_the_smaller_ratio_to_the_pictures_aspect():
    found = p.quad(p.COVER, (16.0, 16.0), (16.0, 16.0), (32.0, 8.0), (1.0, 1.0), (1.0, 1.0))
    assert found.size == (32.0, 8.0) and found.crop == (1.0, 0.25)


@pytest.mark.parametrize("first", [(0.0, 16.0), (16.0, -1.0)])
def test_a_first_picture_without_a_size_changes_nothing(first):
    assert p.quad(p.OWN_SIZE, (16.0, 16.0), first, (32.0, 8.0), (1.0, 1.0), (1.0, 1.0)).size == (16.0, 16.0)


def test_the_asset_applied_first_keeps_the_box_and_a_swapped_asset_is_sized():
    ctx, item = _ctx(), _item()
    p.resize(ctx, ("k",), item, _node(), {}, (2.0, 2.0), (2.0, 2.0))
    assert item.size == (16.0, 16.0) and ctx.m_first_pictures == {("k",): (16.0, 16.0)}
    p.resize(ctx, ("k",), item, _node(path=SECOND_PATH), {}, (2.0, 2.0), (2.0, 2.0))
    assert item.size == (32.0, 8.0)


def test_a_dynamic_image_id_picture_never_changes_the_ratio():
    """The running game's 316 pictures of another size than the designed one: the file's asset is the designed one, so r = 1."""
    ctx, item = _ctx(), _item()
    shown = {(phoenixedit.BUILTIN["DynamicImageId"],): SECOND_PATH}
    for _ in range(2):
        p.resize(ctx, ("k",), item, _node(), shown, (2.0, 2.0), (2.0, 2.0))
    assert item.size == (16.0, 16.0)


def test_mode_0_and_the_design_view_keep_the_box():
    item = _item()
    ctx = _ctx()
    p.resize(ctx, ("k",), item, _node(0), {}, (1.0, 1.0), (1.0, 1.0))
    p.resize(ctx, ("k",), item, _node(0, path=SECOND_PATH), {}, (1.0, 1.0), (1.0, 1.0))
    design = _ctx(is_playing=False)
    p.resize(design, ("k",), item, _node(), {}, (1.0, 1.0), (1.0, 1.0))
    p.resize(design, ("k",), item, _node(path=SECOND_PATH), {}, (1.0, 1.0), (1.0, 1.0))
    assert item.size == (16.0, 16.0) and not design.m_first_pictures


def test_the_centred_quad_moves_the_items_matrix_in_the_boxs_units():
    ctx, item = _ctx(), _item()
    p.resize(ctx, ("k",), item, _node(fill=p.KEEP_ASPECT), {}, (1.0, 1.0), (1.0, 1.0))
    p.resize(ctx, ("k",), item, _node(fill=p.KEEP_ASPECT, path=SECOND_PATH), {}, (1.0, 1.0), (1.0, 1.0))
    assert item.size == (8.0, 8.0) and item.matrix[4:] == (108.0, 50.0)  # 4 box units at the matrix's scale of 2
