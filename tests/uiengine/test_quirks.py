"""The quirks lint without Qt: each signal finds its quirk, a row of another source is skipped, the drop removes what was
named, and a decision kept with a reason hides a finding and survives a save."""

from __future__ import annotations

import pytest

from annotoolbox.infra.i18n import tr
from annotoolbox.uiengine import quirks
from annotoolbox.uiengine.quirks import SQuirkRow
from annotoolbox.uimodel.evidence import EEvidence, SEvidence
from annotoolbox.uimodel.records import (
    EStateKind,
    SKey,
    SMotion,
    SNode,
    SProperty,
    SScene,
    SState,
    STrack,
    SUiDoc,
)
from annotoolbox.uimodel.roles import ERole
from annotoolbox.uimodel.values import EValueKind

ROOT = SNode("n1", ERole(next(iter(ERole)).value), "Clip", "Panel")


def _prop(key: str, grade: EEvidence | None = None) -> SProperty:
    return SProperty(key, EValueKind.NUMBER, 3, evidence=SEvidence(grade) if grade else None)


def _doc(source: str = "flash", **parts) -> SUiDoc:
    return SUiDoc(source, [SScene("s", ROOT)], **parts)


def _replay(count: int, step: float = 1 / 30) -> STrack:
    return STrack("n1", "Alpha", tuple(SKey(index * step, index) for index in range(count)))


def test_a_measured_value_is_a_finding_and_a_filled_one_is_not():
    doc = _doc(properties={"n1": (_prop("Width", EEvidence.MEASURED), _prop("Height", EEvidence.FILE))})
    found = quirks.find(doc, quirks.GENERIC_ROWS)
    assert [(each.row.id, each.what, each.node_name) for each in found] == [("Q-measured", "Width", "Panel")]


def test_a_track_of_even_frame_keys_is_a_replay_and_a_short_or_uneven_one_is_not():
    assert quirks.is_replay(_replay(12).keys)
    assert not quirks.is_replay(_replay(4).keys)
    assert not quirks.is_replay(_replay(12, step=0.5).keys)
    uneven = tuple(SKey(time, 0) for time in (0, 0.03, 0.04, 0.2, 0.21, 0.4, 0.41, 0.6, 0.7))
    assert not quirks.is_replay(uneven)
    doc = _doc(motions=[SMotion("m", (_replay(12),), 0.4)])
    assert [each.row.id for each in quirks.find(doc, quirks.GENERIC_ROWS)] == ["Q-replay"]


def test_a_row_of_another_source_is_skipped_and_a_pattern_matches_a_property_a_state_and_an_ease():
    rows = [
        SQuirkRow("P1", quirks.PROPERTY, "why", "way", source="flash", pattern=r"^ColorTransform"),
        SQuirkRow("S1", quirks.STATE, "why", "way", source="flash", pattern="^invalidate"),
        SQuirkRow("E1", quirks.EASE, "why", "way", source="flash", pattern="^TweenEx"),
        SQuirkRow("O1", quirks.PROPERTY, "why", "way", source="old", pattern=r"^ColorTransform"),
    ]
    track = STrack("n1", "Alpha", (SKey(0, 0, "TweenExBack"), SKey(1, 1, "Linear")))
    doc = _doc(
        properties={"n1": (_prop("ColorTransformMul"),)},
        states={"n1": (SState(EStateKind.NAMED, "invalidateNow"), SState(EStateKind.HOVER))},
        motions=[SMotion("m", (track,), 1.0)],
    )
    found = quirks.find(doc, rows)
    assert sorted(each.row.id for each in found) == ["E1", "P1", "S1"]
    assert next(each for each in found if each.row.id == "E1").value == "TweenExBack"


def test_dropping_a_finding_removes_the_property_the_state_and_the_track_it_names():
    rows = [
        SQuirkRow("P1", quirks.PROPERTY, "why", "way", pattern="^Bad"),
        SQuirkRow("S1", quirks.STATE, "why", "way", pattern="^bad"),
    ]
    doc = _doc(
        properties={"n1": (_prop("BadValue"), _prop("Good"))},
        states={"n1": (SState(EStateKind.NAMED, "badState"), SState(EStateKind.REST))},
        motions=[SMotion("m", (_replay(12),), 0.4)],
    )
    found = quirks.find(doc, [*rows, *quirks.GENERIC_ROWS])
    clean = quirks.dropped(doc, found)
    assert [each.key for each in clean.properties["n1"]] == ["Good"]
    assert [each.kind for each in clean.states["n1"]] == [EStateKind.REST]
    assert clean.motions[0].tracks == ()
    assert doc.properties["n1"][0].key == "BadValue"  # the document is not changed
    assert quirks.find(clean, rows) == []


def test_a_kept_decision_hides_the_finding_needs_a_reason_and_survives_a_save(tmp_path):
    doc = _doc(properties={"n1": (_prop("Width", EEvidence.MEASURED),)})
    finding = quirks.find(doc, quirks.GENERIC_ROWS)[0]
    kept = quirks.CKept()
    with pytest.raises(ValueError, match=tr("ui.quirk_reason_needed")):
        kept.keep(finding, "  ", "2026-12-24")
    kept.keep(finding, "the engine needs it", "2026-12-24")
    assert quirks.find(doc, quirks.GENERIC_ROWS, kept.pairs()) == []
    kept.save(tmp_path / "kept.json")
    again = quirks.CKept.load(tmp_path / "kept.json")
    assert again.m_decisions == kept.m_decisions
    assert quirks.CKept.load(tmp_path / "missing.json").m_decisions == []
    (tmp_path / "bad.json").write_text("{", encoding="utf-8")
    assert quirks.CKept.load(tmp_path / "bad.json").m_decisions == []


def test_a_finding_words_itself_and_the_lacks_path_names_what_a_player_may_have_had():
    doc = _doc(motions=[SMotion("m", (_replay(12),), 0.4)])
    finding = quirks.find(doc, quirks.GENERIC_ROWS)[0]
    assert "Q-replay" in finding.line()
    assert quirks.purpose_of(finding) == tr("ui.quirk_replay_lacks")
