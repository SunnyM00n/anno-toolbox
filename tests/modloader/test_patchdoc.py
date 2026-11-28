"""A game file with the ``</>`` shorthand as the loader's patch base (``patchdoc``, ``engine``): the loader keeps it only
up to the first ``</>``, so a patch below its root finds nothing (docs/engine-modloader.md "What a mod can change")."""

from __future__ import annotations

from pathlib import Path

from annotoolbox.modloader import engine
from annotoolbox.modloader.mods import CMod, CVariables
from annotoolbox.modloader.patchdoc import (
    CPatchDoc,
    canonical,
    cut_at_short_close,
    has_short_close,
    parse_roots,
)

AMBIENT = "<AmbientArea><Name>amb_roman_01</>\r\n<Info><MaxSunElevation>0.5</>\r\n</>\r\n</>\r\n"
PROP_SETS = "<PropSets><GroundTypes><GroundType><Name>All</>\r\n</>\r\n</>\r\n<PropSet><Name>ls_a</>\r\n</>\r\n</>\r\n"
PLAIN = "<Config><A>1</A><B>2</B></Config>"


def apply(base: str, ops: str) -> tuple[CPatchDoc, list[engine.SEvent]]:
    """``ops`` applied to ``base`` as the loader's session reads a game file (the cut kept)."""
    mod = CMod(Path("."), {}, "m")
    session = engine.CSession(lambda _path: base.encode())
    session.apply_file(mod, "data/x.xml", f"<ModOps>{ops}</ModOps>".encode(), CVariables([mod]))
    return session.document("data/x.xml"), session.m_events


def test_the_shorthand_is_found_in_text_and_in_bytes():
    assert has_short_close(AMBIENT) and has_short_close(AMBIENT.encode())
    assert not has_short_close(PLAIN) and not has_short_close(PLAIN.encode())


def test_the_cut_keeps_every_open_element_with_the_text_read_so_far():
    assert cut_at_short_close(AMBIENT) == "<AmbientArea><Name>amb_roman_01</Name></AmbientArea>"
    cut = cut_at_short_close(PROP_SETS)
    assert cut == "<PropSets><GroundTypes><GroundType><Name>All</Name></GroundType></GroundTypes></PropSets>"
    assert [element.tag for element in parse_roots(cut)[0].iter()] == [
        "PropSets", "GroundTypes", "GroundType", "Name",
    ]  # fmt: skip


def test_a_file_without_the_shorthand_is_not_cut():
    assert cut_at_short_close(PLAIN) is None
    document = CPatchDoc.load_base(PLAIN.encode())
    assert not document.m_is_cut and canonical(document.roots[0]) == canonical(parse_roots(PLAIN)[0])


def test_a_comment_and_a_self_closing_element_before_the_shorthand_do_not_count_as_open():
    text = "<?xml version='1.0'?><R><!-- a --><E/><N>1</>\r\n</>\r\n"
    assert cut_at_short_close(text) == "<?xml version='1.0'?><R><!-- a --><E/><N>1</N></R>"


def test_the_patch_base_of_a_game_file_with_the_shorthand_is_the_cut_tree():
    document = CPatchDoc.load_base(AMBIENT.encode())
    assert document.m_is_cut
    assert canonical(document.roots[0]) == canonical(
        parse_roots("<AmbientArea><Name>amb_roman_01</Name></AmbientArea>")[0]
    )
    whole = CPatchDoc.load(AMBIENT.encode())  # every other reader still reads the whole file
    assert not whole.m_is_cut and whole.roots[0].find("Info/MaxSunElevation") is not None


def test_a_patch_below_the_root_finds_nothing_that_stood_behind_the_cut():
    document, events = apply(
        AMBIENT, '<ModOp Type="replace" Path="//Info/MaxSunElevation"><MaxSunElevation>1</MaxSunElevation></ModOp>'
    )
    assert [event.code for event in events] == ["nomatch"]
    assert document.roots[0].find("Info") is None


def test_an_add_to_the_root_lands_in_the_cut_tree_and_is_reported():
    document, events = apply(
        PROP_SETS, '<ModOp Type="add" Path="/PropSets"><PropSet><Name>ls_new</Name></PropSet></ModOp>'
    )
    assert [event.code for event in events] == ["cut"]
    assert [element.tag for element in document.roots[0]] == ["GroundTypes", "PropSet"]  # the vanilla PropSet is gone


def test_a_replace_of_the_root_keeps_all_of_what_the_patch_holds_and_is_not_reported():
    whole = (
        "<PropSets><GroundTypes /><PropSet><Name>ls_a</Name></PropSet><PropSet><Name>ls_new</Name></PropSet></PropSets>"
    )
    document, events = apply(PROP_SETS, f'<ModOp Type="replace" Path="/PropSets">{whole}</ModOp>')
    assert events == []
    assert [element.tag for element in document.roots[0]] == ["GroundTypes", "PropSet", "PropSet"]


def test_a_file_without_the_shorthand_is_patched_below_its_root_as_before():
    document, events = apply(PLAIN, '<ModOp Type="replace" Path="/Config/B"><B>3</B></ModOp>')
    assert events == [] and document.roots[0].findtext("B") == "3"
