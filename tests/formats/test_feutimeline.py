import os
import struct
from pathlib import Path

import pytest
from tests.flashui.flashuifakes import place_tag

from annotoolbox.formats import feuread, feutext, feutimeline
from annotoolbox.formats.feuread import SColorTransform, SMatrix, STag
from annotoolbox.formats.feuwrite import encode_rect


def _label(name: str) -> STag:
    return STag(feuread.FRAME_LABEL, name.encode() + b"\0")


SHOW = STag(feuread.SHOW_FRAME, b"")


def _state_sprite() -> list[STag]:
    """Three states of a button: ``up`` shows a face (2 frames), ``over`` moves it and tints it, ``off`` removes it."""
    return [
        _label("up"),
        place_tag(1, 7, matrix=SMatrix(tx=100), name="face"),
        SHOW,
        SHOW,
        _label("over"),
        place_tag(1, move=True, matrix=SMatrix(tx=140), cxform=((128,) * 4, (0, 0, 0, 0)), visible=False),
        place_tag(2, 8, ratio=3, clip_depth=4, blend=2, cache=True),
        SHOW,
        _label("off"),
        STag(feuread.REMOVE_OBJECT2, struct.pack("<H", 1)),
        SHOW,
    ]


def test_a_timeline_is_played_frame_by_frame_and_its_labels_become_ranges():
    timeline = feutimeline.frames(_state_sprite())
    assert [(f.number, f.labels, [o.depth for o in f.objects]) for f in timeline] == [
        (1, ("up",), [1]),
        (2, (), [1]),
        (3, ("over",), [1, 2]),
        (4, ("off",), [2]),
    ]
    face = timeline[0].objects[0]
    assert (face.char_id, face.name, face.matrix.tx, face.visible, face.cxform) == (7, "face", 100, True, None)
    moved, extra = timeline[2].objects
    assert (moved.char_id, moved.name, moved.matrix.tx, moved.visible) == (7, "face", 140, False)  # the rest is kept
    assert moved.cxform == SColorTransform((0.5,) * 4, (0, 0, 0, 0))
    assert (extra.ratio, extra.clip_depth, extra.blend, extra.cache_as_bitmap) == (3, 4, 2, True)
    ranges = feutimeline.label_ranges(timeline)
    assert [(r.label, r.first, r.last) for r in ranges] == [("up", 1, 2), ("over", 3, 3), ("off", 4, 4)]
    assert [o.depth for o in feutimeline.objects_at(timeline, "over")] == [1, 2]
    assert feutimeline.label_ranges(feutimeline.frames([SHOW])) == []
    with pytest.raises(KeyError):
        feutimeline.objects_at(timeline, "missing")


def test_a_timeline_that_moves_removes_or_places_wrongly_is_refused():
    for tags, message in (
        ([place_tag(1, move=True, matrix=SMatrix()), SHOW], "moved while empty"),
        ([STag(feuread.REMOVE_OBJECT2, struct.pack("<H", 3)), SHOW], "removed while empty"),
        ([place_tag(1, matrix=SMatrix()), SHOW], "without a character"),
        ([STag(feuread.REMOVE_OBJECT2, b"\x01"), SHOW], "remove tag is cut off"),
    ):
        with pytest.raises(feuread.CFeuError, match=message):
            feutimeline.frames(tags)


def test_a_placement_keeps_its_transform_ratio_visibility_cache_and_blend():
    tag = place_tag(5, 9, matrix=SMatrix(tx=3), cxform=((256, 128, 64, 32), (1, -2, 3, -4)), ratio=7, name="n",
                    clip_depth=9, blend=4, cache=False, visible=True)  # fmt: skip
    placement = feuread.read_placement(tag)
    assert placement.cxform == SColorTransform((1.0, 0.5, 0.25, 0.125), (1, -2, 3, -4))
    assert (placement.ratio, placement.name, placement.clip_depth, placement.blend) == (7, "n", 9, 4)
    assert (placement.visible, placement.cache_as_bitmap) == (True, False)
    plain = feuread.read_placement(place_tag(1, 2))
    assert (plain.cxform, plain.ratio, plain.visible, plain.cache_as_bitmap) == (None, None, None, None)
    cut = STag(tag.code, tag.body[:-1])
    with pytest.raises(feuread.CFeuError, match="ends before"):
        feuread.read_placement(cut)


def test_a_long_tag_length_cut_off_by_the_end_of_the_file_is_refused():
    from tests.flashui.flashuifakes import movie_bytes

    raw = bytearray(movie_bytes())
    position = len(raw) - 2  # the End tag's two bytes: make them a tag whose long length does not fit
    raw[position : position + 2] = struct.pack("<H", (1 << 6) | 0x3F)
    raw[position + 2 :] = b"\x01"
    raw[4:8] = struct.pack("<I", len(raw))
    with pytest.raises(feuread.CFeuError, match="cut off in its length"):
        feuread.read(bytes(raw))


def test_the_scaling_grid_and_the_scene_labels_decode_into_records():
    grid = feuread.read_scaling_grid(STag(feuread.SCALING_GRID, struct.pack("<H", 21) + encode_rect((10, 200, -5, 90))))
    assert grid == feuread.SScalingGrid(21, (10, 200, -5, 90))
    with pytest.raises(feuread.CFeuError, match="scaling grid cut off"):
        feuread.read_scaling_grid(STag(feuread.SCALING_GRID, b"\x15"))
    body = b"\x02\x00Scene 1\x00\x01Other\x00\x01\x00Start\x00"
    labels = feuread.read_scene_labels(STag(feuread.SCENE_LABELS, body))
    assert labels == feuread.SSceneLabels(((0, "Scene 1"), (1, "Other")), ((0, "Start"),))
    with pytest.raises(feuread.CFeuError, match="terminator"):
        feuread.read_scene_labels(STag(feuread.SCENE_LABELS, body[:-3]))
    with pytest.raises(feuread.CFeuError, match="cut off"):
        feuread.read_scene_labels(STag(feuread.SCENE_LABELS, b"\x02"))
    assert feuread.NAMES[64] == "EnableDebugger2" and feuread.NAMES[65] == "ScriptLimits"


def test_a_texts_html_markup_gives_paragraphs_and_runs():
    markup = (
        '<p align="center"><font face="Roboto Light" size="22" color="#e6e6e6" letterSpacing="-1.000000" kerning="0">'
        '50 &amp; 5%</font></p><p align="left"></p>'
    )
    first, second = feutext.parse(markup)
    assert first.align == "center" and second.align == "left" and second.runs == ()
    run = first.runs[0]
    assert (run.text, run.face, run.size, run.color, run.letter_spacing, run.kerning) == (
        "50 & 5%", "Roboto Light", 22.0, (230, 230, 230), -1.0, False
    )  # fmt: skip
    assert feutext.plain(markup) == "50 & 5%\n"
    for broken in ("<b>x</b>", "<p>loose</p>", '<p align="left"><font size="x">a</font></p>', '<p align="left">'):
        with pytest.raises(feuread.CFeuError):
            feutext.parse(broken)


GAME = os.environ.get("ANNO2205_DIR")


@pytest.mark.skipif(not GAME, reason="needs the installed game: ANNO2205_DIR")
def test_every_sprite_of_the_install_plays_and_every_grid_label_and_markup_reads():
    from annotoolbox.othergames import ui2205
    from annotoolbox.othergames.installs import GAMES

    ui = ui2205.CUiFiles(GAMES["anno2205"].tree(Path(GAME)))
    sprites = grids = markups = 0
    for path in ui.movies():
        movie = ui.movie(path)
        assert len(feutimeline.frames(movie.tags)) == 1, path
        for _, tag in feuread.walk(movie.tags):
            if tag.code == feuread.DEFINE_SPRITE:
                feutimeline.label_ranges(feutimeline.frames(tag.children or []))
                sprites += 1
            elif tag.code == feuread.SCALING_GRID:
                feuread.read_scaling_grid(tag)
                grids += 1
            elif tag.code == feuread.SCENE_LABELS:
                feuread.read_scene_labels(tag)
            elif tag.code == feuread.DEFINE_EDIT_TEXT and feuread.read_edit_text(tag).flags & feuread.EDIT_HTML:
                feutext.parse(feuread.read_edit_text(tag).text or "")
                markups += 1
    assert (sprites, grids, markups) == (3607, 410, 42)
