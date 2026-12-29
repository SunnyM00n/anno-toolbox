"""``modxml.patch_game_file``: a patch of a game file with ``</>`` replaces the root, since the loader reads such a file
only up to the first ``</>`` (docs/engine-modloader.md "What a mod can change")."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from annotoolbox.mod import modxml
from annotoolbox.modloader import engine
from annotoolbox.modloader.mods import CMod, CVariables
from annotoolbox.modloader.patchdoc import CPatchDoc, canonical, parse_roots

PROP_SETS = "<PropSets><GroundTypes><GroundType><Name>All</>\r\n</>\r\n</>\r\n<PropSet><Name>ls_a</>\r\n</>\r\n</>\r\n"
PLAIN = "<Config><A>1</A><B>2</B></Config>"
ADD = [modxml.modop("/PropSets", "<PropSet><Name>ls_new</Name></PropSet>", "add")]


def loaded(base: str, patch: str) -> CPatchDoc:
    """``base`` patched as the loader does: read up to the first ``</>``, then the patch applied."""
    mod = CMod(Path("."), {}, "m")
    session = engine.CSession(lambda _path: base.encode())
    session.apply_file(mod, "data/x.xml", patch.encode(), CVariables([mod]))
    assert not [event for event in session.m_events if event.level == engine.WARNING]
    return session.document("data/x.xml")


def test_a_file_with_the_shorthand_is_replaced_at_its_root_with_the_whole_file_and_the_change():
    patch = modxml.patch_game_file(PROP_SETS.encode(), ADD)
    ops = ET.fromstring(patch).findall("ModOp")
    assert [(op.get("Type"), op.get("Path")) for op in ops] == [("replace", "/PropSets")]
    root = ops[0][0]
    assert [element.findtext("Name") for element in root.findall("PropSet")] == ["ls_a", "ls_new"]
    assert root.find("GroundTypes/GroundType/Name").text == "All"


def test_the_loader_reproduction_ends_with_the_whole_file_and_the_change():
    patched = loaded(PROP_SETS, modxml.patch_game_file(PROP_SETS.encode(), ADD))
    expected = parse_roots(PROP_SETS)[0]
    expected.append(ET.fromstring("<PropSet><Name>ls_new</Name></PropSet>"))
    assert canonical(patched.roots[0]) == canonical(expected)


def test_a_file_without_the_shorthand_gets_the_operations_as_they_are():
    ops = [modxml.modop("/Config/B", "<B>3</B>", "replace")]
    assert modxml.patch_game_file(PLAIN.encode(), ops) == modxml.modops(ops)


def test_an_operation_that_finds_nothing_is_an_error_not_a_patch_that_does_nothing():
    ops = [modxml.modop("/PropSets/Missing", "<X />", "replace")]
    with pytest.raises(ValueError, match="No matching node"):
        modxml.patch_game_file(PROP_SETS.encode(), ops)


def test_a_file_with_two_roots_cannot_be_replaced_at_one_root():
    with pytest.raises(ValueError, match="2 root"):
        modxml.patch_game_file(b"<Normal><A>1</></><Simple><A>2</></>", ADD)


def test_a_mod_folder_holds_its_files_and_the_modinfo_last(tmp_path: Path):
    info = modxml.modinfo("probe", "UI", "Probe", "A test.")
    written = modxml.write_mod_folder(tmp_path, {"data/ui/a.bin": b"\x01"}, info)
    assert written == [tmp_path / "data/ui/a.bin", tmp_path / "modinfo.jsonc"]
    assert written[0].read_bytes() == b"\x01" and written[1].read_text(encoding="utf-8") == info


def test_render_text_ops_escapes_the_text_and_keeps_the_order() -> None:
    document = modxml.render_text_ops([(7, "b & <c>"), ("3", "a")])
    root = ET.fromstring(document)
    texts = root.findall("ModOp/Text")
    assert [t.findtext("LineId") for t in texts] == ["7", "3"]
    assert texts[0].findtext("Text") == "b & <c>"
    assert root.find("ModOp").attrib == {"Type": "add", "Path": "/TextExport/Texts"}


def test_render_text_ops_without_document_is_the_bare_modop() -> None:
    bare = modxml.render_text_ops([(1, "x")], is_document=False)
    assert bare.startswith('<ModOp Type="add"') and "<ModOps>" not in bare


def test_save_text_makes_the_folder_and_writes_lf(tmp_path: Path) -> None:
    target = tmp_path / "a" / "b.xml"
    modxml.save_text(target, "x\ny\n")
    assert target.read_bytes() == b"x\ny\n"
