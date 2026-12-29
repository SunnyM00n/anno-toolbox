"""uiengine.inspectdata and suite.document.inspectormodel: the Inspector's sections and editors, with no window."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.formats import phoenixfields as fields
from annotoolbox.suite.document import inspectormodel as model
from annotoolbox.uiengine import inspectdata
from annotoolbox.uiengine.uifiles import SEntry


def _field(name: str, code: int, value=None) -> fields.SField:
    return fields.SField("Rec", {"name": name, "hash": "00000000", "code": f"{code:x}"}, True, value)


def test_a_name_has_its_section_and_place_or_none():
    assert inspectdata.section_of("Position") == inspectdata.LAYOUT and inspectdata.place_of("Position") == 0
    assert inspectdata.section_of("NoSuchField") is None


def test_the_editor_follows_the_fields_type():
    assert inspectdata.editor_of(_field("Position", fields.VEC3), {}) == model.SEditor(model.VECTOR, count=3)
    assert inspectdata.editor_of(_field("Visible", fields.BOOL), {}).choices == inspectdata.FLAGS
    named = inspectdata.editor_of(_field("Mode", fields.ENUM), {1: "A", 0: "B"})
    assert named.kind == model.CHOICE and named.choices == ("0  B", "1  A")
    assert inspectdata.editor_of(_field("Image", fields.REFS and next(iter(fields.REFS))), {}).has_chooser


def test_aspect_ratio_says_what_each_value_does_and_other_fields_say_nothing():
    notes = [inspectdata.note_of("AspectRatio", value) for value in range(4)]
    assert all(notes) and len(set(notes)) == 4  # one line per value of 117's enum (Off, Fit, FollowWidth, FollowHeight)
    assert inspectdata.note_of("AspectRatio", 4) is None and inspectdata.note_of("AspectRatio", True) is None
    assert inspectdata.note_of("Position", 1) is None and inspectdata.note_of("AspectRatio", "1") is None


def test_number_text_and_numbers_of():
    assert model.number_text(2.0) == "2" and model.number_text(1e12) == "1e+12"
    assert model.numbers_of("1, 2", 3) == [1.0, 2.0, 0.0] and model.numbers_of("x", 1) == [0.0]


def test_entries_list_the_files_of_a_kind_that_match_every_word():
    items = [SEntry("p/a", "k1", "IM", 1), SEntry("p/b", "k2", "IM", 1), SEntry("p/c", "k3", "TS", 1)]
    files = SimpleNamespace(
        of_kind=lambda *kinds: [e for e in items if e.kind in kinds],
        title=lambda key: {"k1": "Zed", "k2": "Alpha"}.get(key, key),
    )
    assert inspectdata.entries(files, ("IM",)) == [("Alpha", "k2"), ("Zed", "k1")]
    assert inspectdata.entries(files, ("IM",), "zed") == [("Zed", "k1")]
    assert inspectdata.kind_of_field("Image") == ("IM",) and inspectdata.kind_of_field("Nope") is None
