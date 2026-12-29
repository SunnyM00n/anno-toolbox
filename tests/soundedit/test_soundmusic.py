"""The sound editor's music edits: a segment's markers, a container's transition rules, and the segment and markers
fitted to a track's clip of another length. Synthetic banks of Anno 117's layout (172) only."""

from __future__ import annotations

import array
import re
import struct

import pytest
from tests.soundedit.soundeditfakes import BANK_VERSIONS as VERSIONS
from tests.soundedit.soundeditfakes import bank_bytes

from annotoolbox.formats import bnk, bnkmusic
from annotoolbox.infra.i18n import tr
from annotoolbox.soundedit import musicedits
from annotoolbox.soundedit.bankdoc import CBankDoc
from annotoolbox.soundedit.registry import CEditError

ENTRY, EXIT, CUSTOM = musicedits.CUE_ENTRY, musicedits.CUE_EXIT, bnk.fnv1_32("Verse")
NODE_BASE = bytes(4) + struct.pack("<II", 0, 0) + bytes(3) + bytes(2) + struct.pack("<I", 0) + bytes(6) + bytes(4)
METER = bnkmusic.SMeterInfo(1000.0, 0.0, 120.0, 4, 4, 0)


def rule(sync: int = 7, fade: int = 3000, src=(0xFFFFFFFF,), dst=(0xFFFFFFFF,)) -> bnkmusic.STransRule:
    return bnkmusic.STransRule(list(src), list(dst), fade, 4, 0, sync, 0, 1, 0, 4, 0, 0, 0, 0, 0, 1, 0, b"")


def track(oid: int, media: int, play_at: float, begin: float, end: float, source: float) -> bnkmusic.CMusicTrack:
    item = bnkmusic.SPlaylistItem(oid, media, 0, play_at, begin, end, source)
    src = bnkmusic.STrackSource(bnk.PCM_PLUGIN, 2, media, 3000, 0)
    return bnkmusic.CMusicTrack(oid, [src], 0, [item], 0, struct.pack("<I", 0), NODE_BASE, 0, b"", 0)


def segment(oid: int, children: list[int], duration: float, markers: list[tuple[int, float, bytes]]):
    marks = [bnkmusic.SMarker(i, p, n) for i, p, n in markers]
    return bnkmusic.CMusicSegment(oid, 0, NODE_BASE, children, METER, struct.pack("<I", 0), duration, marks)


def music(rules: list[bnkmusic.STransRule] | None = None, version: int = 172) -> CBankDoc:
    """Segment 30 (10 s, markers at 0, 4 s, 10 s) over track 31 (a 12 s clip trimmed 1 s at the start and 1 s at the
    end), segment 40 over the two tracks 41 (10 s) and 42 (6 s), a playlist 50 with ``rules``, a switch container 60."""
    marks = [(ENTRY, 0.0, b""), (CUSTOM, 4000.0, b"Verse"), (EXIT, 10000.0, b"")]
    nodes = [bnkmusic.SPlaylistNode(30, 70, 0, 0xFFFFFFFF, 1, 0, 0, 50, 0, 1, 0)]
    playlist = bnkmusic.SMusicPlaylist(
        50, 0, NODE_BASE, [30], METER, struct.pack("<I", 0), bnkmusic.render_trans_rules(rules or []), nodes
    )
    objs = [
        bnkmusic.render_track(track(31, 77, -1000.0, 1000.0, -1000.0, 12000.0)),
        bnkmusic.render_segment(segment(30, [31], 10000.0, marks)),
        bnkmusic.render_track(track(41, 78, 0.0, 0.0, 0.0, 10000.0)),
        bnkmusic.render_track(track(42, 79, 0.0, 0.0, 0.0, 6000.0)),
        bnkmusic.render_segment(segment(40, [41, 42], 10000.0, [(ENTRY, 0.0, b""), (EXIT, 10000.0, b"")])),
        bnkmusic.render_playlist(playlist),
    ]
    head = bnk.SChunk(b"BKHD", struct.pack("<III", version, 5, 0))
    return CBankDoc(bnk.write(bnk.SSoundBank([head, bnk.SChunk(b"HIRC", b"")], objs, [])))


def clip(seconds: float) -> bytes:
    return bnk.pcm_wem(array.array("h", [i % 900 for i in range(round(48000 * seconds))]), 48000, 1)


def markers_of(doc: CBankDoc, segment_id: int = 30) -> list[tuple[int, float]]:
    return [(m.id, round(m.position, 3)) for m in bnkmusic.parse_segment(doc.hirc_object(segment_id)).m_markers]


def test_the_cue_ids_are_the_hashes_of_their_names():
    assert (ENTRY, EXIT) == (bnk.fnv1_32("Entry Cue"), bnk.fnv1_32("Exit Cue"))


def test_the_document_reads_a_segments_markers_and_none_for_an_object_that_is_not_one():
    doc = music()
    assert [(m.id, m.position) for m in doc.segment_markers(30)] == [(ENTRY, 0.0), (CUSTOM, 4000.0), (EXIT, 10000.0)]
    assert doc.segment_markers(31) == [] and doc.segment_markers(999) == []  # a track, an id the bank lacks


def test_a_marker_is_moved_renamed_added_and_removed():
    doc = music()
    doc.do("set_marker", segment=30, marker=CUSTOM, position=5500.0, label="Chorus")
    seg = bnkmusic.parse_segment(doc.hirc_object(30))
    assert [(m.id, m.position, m.name) for m in seg.m_markers][1] == (CUSTOM, 5500.0, b"Chorus")
    extra = bnk.fnv1_32("Bridge")
    doc.do("add_marker", segment=30, marker=extra, position=7000.0, label="Bridge")
    assert [i for i, _p in markers_of(doc)] == [ENTRY, CUSTOM, extra, EXIT]  # before the exit cue
    doc.do("remove_marker", segment=30, marker=CUSTOM)
    assert [i for i, _p in markers_of(doc)] == [ENTRY, extra, EXIT]
    for _ in range(3):
        doc.undo()
    assert markers_of(doc) == [(ENTRY, 0.0), (CUSTOM, 4000.0), (EXIT, 10000.0)] and not doc.changed


def test_markers_are_refused_outside_the_segment_without_the_cues_or_twice():
    doc = music()
    before = bnk.write(doc.m_bank)
    for name, args in (
        ("set_marker", {"segment": 30, "marker": CUSTOM, "position": 10001.0}),
        ("set_marker", {"segment": 30, "marker": CUSTOM, "position": -1.0}),
        ("set_marker", {"segment": 30, "marker": CUSTOM, "position": float("nan")}),
        ("set_marker", {"segment": 30, "marker": 5, "position": 1.0}),
        ("remove_marker", {"segment": 30, "marker": EXIT}),
        ("remove_marker", {"segment": 30, "marker": ENTRY}),
        ("add_marker", {"segment": 30, "marker": CUSTOM, "position": 1.0}),
        ("set_markers", {"segment": 30, "markers": [(ENTRY, 0.0, "")]}),
        ("set_marker", {"segment": 31, "marker": ENTRY, "position": 1.0}),
    ):
        with pytest.raises(CEditError):
            doc.do(name, **args)
    assert bnk.write(doc.m_bank) == before and not doc.changed


def test_a_clip_of_another_length_scales_the_trims_the_segment_and_its_markers():
    doc = music()
    note = doc.do("replace_track_audio", track=31, index=0, wem=clip(6.0), media=77)  # 12 s -> 6 s: half
    item = bnkmusic.parse_track(doc.hirc_object(31)).m_playlist[0]
    assert (item.source_duration_ms, item.begin_trim, item.end_trim, item.play_at) == (
        pytest.approx(6000.0),
        pytest.approx(500.0),
        pytest.approx(-500.0),
        pytest.approx(-500.0),
    )
    assert bnkmusic.parse_segment(doc.hirc_object(30)).m_duration == pytest.approx(5000.0)
    assert markers_of(doc) == [(ENTRY, 0.0), (CUSTOM, 2000.0), (EXIT, 5000.0)]
    assert note == tr("common.segment_now_ms_long_markers", segment=30, length=5000, count=3)
    doc.undo()
    assert markers_of(doc) == [(ENTRY, 0.0), (CUSTOM, 4000.0), (EXIT, 10000.0)]


def test_keeping_the_trims_moves_only_the_exit_cue_and_clamps_the_rest():
    doc = music()
    doc.do("add_marker", segment=30, marker=bnk.fnv1_32("Late"), position=9000.0, label="Late")
    doc.do("replace_track_audio", track=31, index=0, wem=clip(8.0), media=77, markers="keep")
    item = bnkmusic.parse_track(doc.hirc_object(31)).m_playlist[0]
    assert (item.begin_trim, item.end_trim, item.play_at, round(item.source_duration_ms)) == (
        1000.0,
        -1000.0,
        -1000.0,
        8000,
    )
    assert bnkmusic.parse_segment(doc.hirc_object(30)).m_duration == pytest.approx(6000.0)  # 8 s - 1 s - 1 s
    assert [p for _i, p in markers_of(doc)] == [
        0.0,
        4000.0,
        6000.0,
        6000.0,
    ]  # the late one clamped, the exit at the end
    with pytest.raises(CEditError, match="cut away"):
        doc.do("replace_track_audio", track=31, index=0, wem=clip(1.5), media=77, markers="keep")
    with pytest.raises(CEditError):
        doc.do("replace_track_audio", track=31, index=0, wem=clip(8.0), media=77, markers="stretch")


def test_a_segment_that_is_not_its_tracks_length_keeps_its_markers():
    doc = music()
    note = doc.do("replace_track_audio", track=42, index=0, wem=clip(3.0), media=79)  # the 6 s layer of segment 40
    assert "stay" in note
    seg = bnkmusic.parse_segment(doc.hirc_object(40))
    assert seg.m_duration == 10000.0 and [m.position for m in seg.m_markers] == [0.0, 10000.0]
    assert bnkmusic.parse_track(doc.hirc_object(42)).m_playlist[0].source_duration_ms == pytest.approx(3000.0)


def test_transition_rules_are_changed_added_and_removed():
    doc = music([rule(sync=7), rule(sync=0, fade=0)])
    doc.do("set_transition", container=50, index=0, fields={"sync_type": 2, "src_fade_time": 1500, "source_ids": [30]})
    start, end = bnkmusic.locate_trans_rules(doc.hirc_object(50).payload)
    rules = bnkmusic.parse_trans_rules(bnkmusic.CReader(doc.hirc_object(50).payload[start:end]))
    assert (rules[0].sync_type, rules[0].src_fade_time, rules[0].source_ids, rules[1].sync_type) == (2, 1500, [30], 0)
    doc.do("add_transition", container=50, copy=1, fields={"dst_fade_time": 800})
    doc.do("remove_transition", container=50, index=0)
    start, end = bnkmusic.locate_trans_rules(doc.hirc_object(50).payload)
    rules = bnkmusic.parse_trans_rules(bnkmusic.CReader(doc.hirc_object(50).payload[start:end]))
    assert [(r.sync_type, r.dst_fade_time) for r in rules] == [(0, 0), (0, 800)]
    assert bnkmusic.parse_playlist(doc.hirc_object(50)).nodes[0].weight == 50  # what follows the rules is untouched
    for _ in range(3):
        doc.undo()
    assert not doc.changed


def test_a_rule_edit_that_does_not_fit_is_refused_and_leaves_the_bank():
    doc = music([rule()])
    before = bnk.write(doc.m_bank)
    for name, args in (
        ("set_transition", {"container": 50, "index": 3, "fields": {"sync_type": 1}}),
        ("set_transition", {"container": 50, "index": 0, "fields": {"nonsense": 1}}),
        ("set_transition", {"container": 50, "index": 0, "fields": {"play_pre_entry": 300}}),
        ("set_transition", {"container": 50, "index": 0, "fields": {"src_fade_time": 2**31}}),
        ("set_transition", {"container": 30, "index": 0, "fields": {}}),
        ("remove_transition", {"container": 50, "index": 1}),
        ("add_transition", {"container": 50, "copy": 4}),
    ):
        with pytest.raises(CEditError):
            doc.do(name, **args)
    assert bnk.write(doc.m_bank) == before


@pytest.mark.parametrize("version", (112, 135))
def test_music_is_refused_in_the_older_banks(version):
    doc = CBankDoc(bank_bytes(version))
    for name, args in (
        ("set_markers", {"segment": 20, "markers": []}),
        ("set_transition", {"container": 20, "index": 0, "fields": {}}),
    ):
        with pytest.raises(CEditError, match="Anno 117"):
            doc.do(name, **args)
    assert VERSIONS  # the older layouts' music objects are not read, so no edit is offered for them


def test_the_marker_and_rule_texts_parse_and_print_back():
    pytest.importorskip("PySide6")
    from annotoolbox.soundedit import musicpanel

    marks = bnkmusic.parse_segment(music().hirc_object(30)).m_markers
    assert musicpanel.markers_text(marks) == f"{ENTRY}:0, {CUSTOM}:4000:Verse, {EXIT}:10000"
    assert musicpanel.parse_markers(musicpanel.markers_text(marks)) == [
        (ENTRY, 0.0, ""), (CUSTOM, 4000.0, "Verse"), (EXIT, 10000.0, ""),
    ]  # fmt: skip
    assert musicpanel.parse_markers("Verse:4000") == [(CUSTOM, 4000.0, "Verse")]  # a name gets the id Wwise gives it
    assert musicpanel.parse_fields("sync_type=7, source_ids=30;31, destination_ids=") == {
        "sync_type": 7,
        "source_ids": [30, 31],
        "destination_ids": [],
    }
    for bad in ("nothing", "sync_type=x"):
        with pytest.raises(ValueError):
            musicpanel.parse_fields(bad)
    with pytest.raises(ValueError):
        musicpanel.parse_markers("5:abc")


def test_the_detail_panel_lists_markers_rules_and_track_items_and_the_waveform_gets_the_cues():
    from annotoolbox.soundedit import outline

    doc = music([rule(sync=2)])
    text = "\n".join(outline.describe(doc, 30))
    assert "10000.0 ms long, 3 markers" in text and f"marker Verse ({CUSTOM}) at 4000.0 ms" in text
    assert "marker Entry Cue" in text
    assert "trims 1000.0 and -1000.0 ms, clip 12000.0 ms" in "\n".join(outline.describe(doc, 31))
    assert "rule 0:" in "\n".join(outline.describe(doc, 50)) and "sync 2" in "\n".join(outline.describe(doc, 50))
    marks = musicedits.track_marks(doc, 31)  # the clip starts 1 s before the segment: its cues sit 1 s further in
    assert marks == [(1.0, "Entry Cue"), (5.0, "Verse"), (11.0, "Exit Cue")]
    assert musicedits.track_marks(doc, 30) == []


def test_the_window_edits_markers_and_rules_through_the_music_panel(sound_window):
    window = sound_window
    window.m_doc = music([rule()])
    window._fill_outline()
    window._select(30)
    assert window.m_music.m_markers.text().startswith(f"{ENTRY}:0")
    window.m_music.m_markers.setText(f"{ENTRY}:0, {CUSTOM}:2500:Verse, {EXIT}:10000")
    window.m_music._apply_markers()
    assert markers_of(window.m_doc)[1] == (CUSTOM, 2500.0)
    window._select(50)
    window.m_music.m_fields.setText("sync_type=2")
    window.m_music._apply_rule()
    assert "sync 2" in window.m_facts.toPlainText()
    window.m_music.m_rule.setValue(250)  # 117 ships up to 95 rules in a container: a few added ones passed the old 99
    assert window.m_music.m_rule.value() == 250
    window.m_music.m_rule.setValue(0)
    window.m_music.m_markers.setText("")
    window._select(30)
    window.m_music.m_markers.setText("x")
    window.m_music._apply_markers()  # no number: said, not raised
    assert tr("common.write_markers_id_ms_name") in window.statusBar().currentMessage()
    window._select(31)
    window.m_music.m_fit.setCurrentText(musicedits.KEEP)
    assert window.m_music.m_fit.currentText() == "keep"


def test_a_rule_index_that_does_not_exist_says_how_many_rules_there_are():
    doc = music([rule()])
    with pytest.raises(CEditError, match=re.escape(tr("common.count_what_none_index", what="rules", index=3, count=1))):
        doc.do("set_transition", container=50, index=3, fields={})
    with pytest.raises(CEditError, match=re.escape(tr("common.count_what_none_index", what="rules", index=2, count=1))):
        doc.do("add_transition", container=50, copy=2)
    with pytest.raises(CEditError, match=re.escape(tr("common.count_what_none_index", what="rules", index=1, count=1))):
        doc.do("remove_transition", container=50, index=1)


def test_comma_lists_and_button_columns_are_made_in_one_place(qt):
    from PySide6.QtWidgets import QFormLayout, QVBoxLayout, QWidget

    from annotoolbox.soundedit import formrows
    from annotoolbox.soundedit.curvepanel import parse_points
    from annotoolbox.soundedit.musicpanel import parse_fields, parse_markers

    assert formrows.entries(" a , b,, c ,") == ["a", "b", "c"] and formrows.entries("  ") == []
    assert parse_points("0:1, 5:2:9,") == [(0.0, 1.0, 4), (5.0, 2.0, 9)]
    assert parse_markers("12:500, Verse:4000")[0] == (12, 500.0, "") and parse_fields(
        "sync_type=7, source_ids=3;4,"
    ) == {
        "sync_type": 7,
        "source_ids": [3, 4],
    }
    seen = []
    hosts = [QWidget(), QWidget()]
    for layout in (QFormLayout(hosts[0]), QVBoxLayout(hosts[1])):
        buttons = formrows.add_buttons(layout, (("Play", lambda: seen.append("p")), ("Stop", lambda: seen.append("s"))))
        assert [b.text() for b in buttons] == ["Play", "Stop"]
        buttons[1].click()
    assert seen == ["s", "s"]


def test_a_marker_far_into_a_track_prints_every_digit_and_a_nameless_or_infinite_entry_is_refused():
    pytest.importorskip("PySide6")
    from annotoolbox.soundedit import musicpanel

    marks = [bnkmusic.SMarker(ENTRY, 1234567.25), bnkmusic.SMarker(EXIT, 0.1, b"End")]
    text = musicpanel.markers_text(marks)
    assert text == f"{ENTRY}:1234567.25, {EXIT}:0.1:End"
    assert [(i, ms) for i, ms, _n in musicpanel.parse_markers(text)] == [(ENTRY, 1234567.25), (EXIT, 0.1)]
    for bad in (":5", "7:inf", "7:nan"):
        with pytest.raises(ValueError):
            musicpanel.parse_markers(bad)
