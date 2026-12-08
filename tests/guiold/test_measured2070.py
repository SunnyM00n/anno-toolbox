"""The 2070 interface's measured values: one record each, and the switch that takes them out of a run."""

import pytest

from annotoolbox.guiold import measured
from annotoolbox.paths import REPO_ROOT


def test_every_record_names_its_capture_date_build_and_open_question():
    assert measured.ENTRIES
    for record in measured.ENTRIES:
        assert record.source and record.date.startswith("2026-") and record.build and record.question, record.ident
        assert record.value != record.neutral, f"{record.ident}: switching it off would change nothing"
    assert len({record.ident for record in measured.ENTRIES}) == len(measured.ENTRIES)


def test_a_run_without_the_measured_values_gets_each_neutral_and_the_values_come_back():
    assert measured.value("goods_panel_left") == 175 and measured.value("kontor_taken") is True
    with measured.without():
        assert measured.value("goods_panel_left") is None and not measured.value("kontor_taken")
        assert measured.value("building_need_tint") == 0xFFFFFF
    assert measured.value("goods_panel_left") == 175


def test_single_records_can_be_switched_off_and_an_unknown_one_is_an_error():
    with measured.without("kontor_taken"):
        assert not measured.value("kontor_taken") and measured.value("hud_greying")
    assert measured.value("kontor_taken")
    with pytest.raises(KeyError):
        measured.value("no_such_value")
    with pytest.raises(KeyError), measured.without("no_such_value"):
        pass


def test_the_values_come_back_after_a_failure_and_a_nested_switch():
    with measured.without("kontor_taken"):
        with pytest.raises(RuntimeError), measured.without():
            raise RuntimeError("the run broke")
        assert not measured.value("kontor_taken") and measured.value("hud_greying")
    assert measured.value("kontor_taken")


def test_the_open_questions_of_the_doc_name_every_record():
    doc = REPO_ROOT / "docs" / "ui" / "old-gui-engine.md"
    if not doc.is_file():
        pytest.skip("this tree carries no old-gui-engine.md")
    text = doc.read_text(encoding="utf-8")
    table = text[text.index("### Open questions for the program") : text.index("### Template coverage")]
    assert [record.ident for record in measured.ENTRIES if f"`{record.ident}`" not in table] == []


def test_a_name_is_a_record_or_not():
    assert measured.known("hud_greying") and not measured.known("no_such_value")
    with measured.without("hud_greying"):
        assert measured.known("hud_greying")  # switched off, it is still a record
