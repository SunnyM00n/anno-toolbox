"""The object tree's rows in words (docs/apps/models.md): kinds as words, a sequence by "Sequence 7", and the
Field and Value headers of the fields table."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from annotoolbox.objbuild import objtree


def test_a_row_names_the_kind_in_words_and_a_sequence_by_its_number():
    assert objtree.label(SimpleNamespace(kind="MODEL", name="house_lod0.rdm")) == "Model  house_lod0.rdm"
    assert objtree.label(SimpleNamespace(kind="ORIENTATION_TRANSFORM", name="ORIENTATION_TRANSFORM")) == (
        "Orientation transform"
    )
    assert objtree.label(SimpleNamespace(kind="SEQUENCE", name="7")) == "Sequence 7"
    assert objtree.label(SimpleNamespace(kind="SEQUENCE", name="")) == "Sequence"


def test_the_fields_table_has_sentence_case_headers(qt):
    from annotoolbox.objbuild import objprops

    table = objprops.CPropertyEditor()
    assert [table.headerItem().text(i) for i in (0, 1)] == ["Field", "Value"]
