"""``uimodel`` records: evidence marks, frozen records, defaults, the transfer model and the edit operations."""

from __future__ import annotations

import dataclasses

import pytest

from annotoolbox.uimodel.curves import SBezier
from annotoolbox.uimodel.edit import EEditOp, SEdit
from annotoolbox.uimodel.evidence import EEvidence, SEvidence, SProvenance
from annotoolbox.uimodel.records import (
    EMotionTrigger,
    EStateKind,
    SBinding,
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
from annotoolbox.uimodel.values import EUnit, EValueKind, SValueType


def test_the_four_grades_have_their_marks_and_only_a_measured_value_is_no_proof():
    assert [grade.mark for grade in EEvidence] == ["[F]", "[R]", "[I]", "[M]"]
    assert SEvidence(EEvidence.FILE, "layout.xml").is_proof
    assert not SEvidence(EEvidence.MEASURED, "capture of the home screen").is_proof


def test_a_node_keeps_its_children_and_where_it_was_read():
    leaf = SNode("2", ERole.PLAIN_IMAGE, "Image", "Icon", provenance=SProvenance("phoenix", "a.ui", "2"))
    root = SNode("1", ERole.SCENE_ROOT, "Root", children=(leaf,))
    assert root.children[0].provenance == SProvenance("phoenix", "a.ui", "2")
    with pytest.raises(dataclasses.FrozenInstanceError):
        root.name = "other"  # type: ignore[misc]


def test_a_property_defaults_to_editable_and_carries_its_evidence():
    prop = SProperty("Width", EValueKind.NUMBER, 120.0, unit=EUnit.REFERENCE_PX, evidence=SEvidence(EEvidence.FILE))
    assert prop.is_editable and prop.source_key == "" and prop.evidence is not None and prop.evidence.is_proof


def test_a_key_takes_a_library_name_or_handles_as_its_curve():
    track = STrack("1", "Alpha", (SKey(0.0, 0.0), SKey(0.5, 1.0, "Quad_Out"), SKey(1.0, 0.0, SBezier())))
    assert [type(key.ease) for key in track.keys] == [str, str, SBezier]


def test_the_transfer_model_keeps_everything_by_the_id_of_its_node():
    root = SNode("1", ERole.SCENE_ROOT, "Root")
    motion = SMotion("Intro", (STrack("1", "Alpha", ()),), 0.3, EMotionTrigger.SHOW)
    doc = SUiDoc("phoenix", [SScene("Home", root, intro=motion)])
    doc.properties["1"] = (SProperty("Visible", EValueKind.BOOL, True),)
    doc.states["1"] = (SState(EStateKind.HOVER),)
    doc.bindings.append(SBinding("1", data_path="Data.Name", property_key="Text"))
    assert doc.scenes[0].intro is motion and doc.scenes[0].show is None
    assert SUiDoc("flash").scenes == [] and SUiDoc("flash").properties is not doc.properties


def test_a_value_type_names_its_unit_and_reference_size():
    assert SValueType(EValueKind.NUMBER, EUnit.REFERENCE_PX, reference_px=(1280.0, 1024.0)).unit is EUnit.REFERENCE_PX
    assert SValueType(EValueKind.ENUM, enum_names=("Left", "Right")).enum_names == ("Left", "Right")


def test_numbers_of_an_edit_are_a_count_of_plain_numbers_or_an_error():
    assert SEdit(EEditOp.MOVE, value=(1, 2.5)).numbers(2) == (1.0, 2.5)
    assert SEdit(EEditOp.MOVE, value=[1, 2, 3]).numbers(3) == (1.0, 2.0, 3.0)
    for wrong in (None, "ab", (1,), (1, "2"), (True, 1), 5):
        with pytest.raises(ValueError, match="2 numbers"):
            SEdit(EEditOp.MOVE, value=wrong).numbers(2)


def test_an_edit_defaults_to_no_target_and_names_its_operation():
    edit = SEdit(EEditOp.MOVE, "1", value=(4.0, 5.0))
    assert (edit.op, edit.key, edit.target_id, edit.index) == (EEditOp.MOVE, "", "", -1)
    assert {op.value for op in EEditOp} >= {"set_property", "move", "resize", "reorder", "add", "remove", "rename"}
