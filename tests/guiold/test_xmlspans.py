"""The span scanner keeps every byte it is not told to change, and the edits it makes are minimal text changes."""

import pytest
from tests.guiold.guiwritefakes import DIALOG, PLAIN

from annotoolbox.guiold.gui2070 import CGuiFileError
from annotoolbox.guiold.xmlspans import CXmlText, parse_spans, render_element


def _span(document: CXmlText, *path: str):
    span = document.m_root
    for tag in path:
        span = span.child(tag)
    return span


@pytest.mark.parametrize(
    "data", [DIALOG.encode(), PLAIN, b"<A><!-- c --><B x='1>2'/><?pi?></A>", "<A>é</A>".encode("latin-1")]
)
def test_a_file_with_no_edit_gives_its_own_bytes(data):
    assert CXmlText(data).result() == data


def test_a_character_the_files_codec_cannot_hold_is_a_file_error():
    document = CXmlText("<A>é</A>".encode("latin-1"))
    document.set_text(document.m_root, "€")
    with pytest.raises(CGuiFileError, match="latin-1 text cannot hold"):
        document.result()


def test_the_line_ends_the_bom_and_the_indent_unit_are_found():
    assert (CXmlText(DIALOG.encode()).m_eol, CXmlText(DIALOG.encode()).m_unit) == ("\r\n", "  ")
    plain = CXmlText(PLAIN)
    assert (plain.m_eol, plain.m_unit, plain.m_has_bom) == ("\n", "\t", True)


def test_the_text_of_an_element_resolves_cdata_and_entities():
    document = CXmlText(DIALOG.encode())
    script = _span(document, "PANEL", "BUTTON", "EVENTLIST", "EVENT", "SCRIPT")
    assert document.text_of(script).replace("\r", "") == "if a < b and c then\n\tgo();\nend"
    assert CXmlText(b"<A>x &amp; y</A>").text_of(CXmlText(b"<A>x &amp; y</A>").m_root) == "x & y"


def test_a_changed_text_leaves_every_other_byte_alone():
    document = CXmlText(DIALOG.encode())
    document.set_text(_span(document, "PANEL", "EXTENT", "LEFT"), "99")
    assert document.result() == DIALOG.replace("<LEFT>10<", "<LEFT>99<").encode()


def test_a_self_closing_element_given_a_text_is_opened():
    document = CXmlText(DIALOG.encode())
    document.set_text(_span(document, "PANEL", "TOOLTIP"), "a & b")
    assert document.result() == DIALOG.replace("<TOOLTIP/>", "<TOOLTIP>a &amp; b</TOOLTIP>").encode()


def test_a_new_element_is_inserted_on_a_line_of_its_own_at_the_references_indent():
    document = CXmlText(DIALOG.encode())
    document.insert_before(_span(document, "PANEL", "BUTTON"), render_element("ALPHA", "0.5"))
    assert document.result() == DIALOG.replace("    <BUTTON>", "    <ALPHA>0.5</ALPHA>\r\n    <BUTTON>").encode()


def test_children_appended_to_a_self_closing_element_open_it_in_the_files_style():
    document = CXmlText(PLAIN)
    document.append_child(_span(document, "PANEL"), render_element("X", "1", "\t"))
    assert document.result() == PLAIN.replace(b"\t<PANEL/>\n", b"\t<PANEL>\n\t\t<X>1</X>\n\t</PANEL>\n")


def test_children_appended_to_an_element_go_after_its_last_child():
    document = CXmlText(PLAIN)
    document.append_child(document.m_root, render_element("X", "1", "\t"))
    assert document.result().endswith(b"\t</LABEL>\n\t<X>1</X>\n</FRAME>\n")


def test_two_edits_that_meet_are_refused():
    document = CXmlText(DIALOG.encode())
    document.set_text(_span(document, "PANEL", "TOOLTIP"), "a")
    document.append_child(_span(document, "PANEL", "TOOLTIP"), ["<X/>"])
    with pytest.raises(CGuiFileError, match="meet"):
        document.result()


def test_a_text_element_cannot_take_a_text_when_it_holds_elements():
    document = CXmlText(DIALOG.encode())
    with pytest.raises(CGuiFileError, match="holds elements"):
        document.set_text(_span(document, "PANEL", "EXTENT"), "1")


@pytest.mark.parametrize(
    "text",
    ["", "no xml", "<A>", "<A></B>", "<A/><B/>", "<A><!-- open </A>", "<A><![CDATA[ open </A>", "<A", "</A>"],
)
def test_text_that_is_not_one_element_raises_the_files_own_error(text):
    with pytest.raises(CGuiFileError):
        parse_spans(text)


def test_an_element_that_shares_its_line_takes_nothing_before_it():
    document = CXmlText(b"<A><B/></A>")
    with pytest.raises(CGuiFileError, match="shares its line"):
        document.insert_before(document.m_root.children[0], ["<X/>"])
