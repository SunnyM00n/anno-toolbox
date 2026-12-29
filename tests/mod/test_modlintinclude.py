"""``mod lint`` rules N01 to N04: the Include graph of a mod (mod/modlintinclude.py)."""

import json

from annotoolbox.mod import modlint, modlintinclude

PATCH = "data/config/game/assets.xml"


def mod_with(root, files: dict[str, str]):
    root.mkdir(parents=True)
    (root / "modinfo.json").write_text(json.dumps({"Anno": 8, "ModID": "m", "Version": "1.0.0"}), encoding="utf-8")
    for name, text in files.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return root


def ops(*includes: str) -> str:
    return "<ModOps>" + "".join(f'<Include File="{ref}"/>' for ref in includes) + "</ModOps>"


def found(root, **options):
    return modlintinclude.lint_includes(root, **options)


def test_a_cycle_is_an_error_with_its_chain_and_is_said_once(tmp_path):
    root = mod_with(
        tmp_path / "m",
        {
            PATCH: ops("a.include.xml"),
            "data/config/game/a.include.xml": ops("b.include.xml"),
            "data/config/game/b.include.xml": ops("a.include.xml"),
        },
    )
    [cycle] = found(root)
    assert (cycle.code, cycle.level) == ("N01", "error")
    assert "a.include.xml -> " in cycle.message and cycle.message.count("a.include.xml") == 2
    assert "data/config/game/b.include.xml" in cycle.message and cycle.where.startswith(
        "data/config/game/b.include.xml:"
    )


def test_a_file_that_includes_itself_is_a_cycle_of_one(tmp_path):
    root = mod_with(tmp_path / "m", {PATCH: ops("/data/config/game/assets.xml")})
    [cycle] = found(root)
    assert cycle.code == "N01" and cycle.message.count("assets.xml") == 2


def test_a_missing_target_is_an_error_and_says_which_path_it_resolved_to(tmp_path):
    root = mod_with(tmp_path / "m", {PATCH: ops("gone.include.xml")})
    [missing] = found(root)
    assert (missing.code, missing.level) == ("N02", "error")
    assert "data/config/game/gone.include.xml" in missing.message and missing.where == f"{PATCH}:1"


def test_a_leading_slash_is_the_mods_folder_and_any_other_path_is_the_including_files(tmp_path):
    root = mod_with(
        tmp_path / "m",
        {
            PATCH: ops("/shared/x.include.xml", "sub/y.include.xml", "../up.include.xml"),
            "shared/x.include.xml": "<ModOps/>",
            "data/config/game/sub/y.include.xml": "<ModOps/>",
            "data/config/up.include.xml": "<ModOps/>",
        },
    )
    assert found(root) == []
    wrong = mod_with(tmp_path / "w", {PATCH: ops("/y.include.xml", "x.include.xml"), "x.include.xml": "<ModOps/>"})
    assert sorted(f.message.split("(")[1].split(")")[0] for f in found(wrong)) == [
        "data/config/game/x.include.xml",
        "y.include.xml",
    ]  # the first is the mod root's, the second is next to the patch file, which holds none


def test_a_target_that_is_a_game_file_is_a_warning_when_the_game_has_it(tmp_path):
    root = mod_with(tmp_path / "m", {PATCH: ops("/data/config/export/assets.xml", "/mine.xml")})
    result = found(root, has_base=lambda path: path == "data/config/export/assets.xml")
    assert [(f.code, f.level) for f in result] == [("N03", "warning"), ("N02", "error")]
    assert "the game's file" in result[0].message


def test_a_path_that_leaves_the_mod_is_never_found(tmp_path):
    root = mod_with(tmp_path / "m", {"a.cfg.xml": ops("../../outside.xml")})
    [missing] = found(root, has_base=lambda path: True)
    assert missing.code == "N02"


def test_a_chain_deeper_than_eight_is_info_with_its_length(tmp_path):
    files = {PATCH: ops("i1.include.xml")}
    for number in range(1, 10):
        files[f"data/config/game/i{number}.include.xml"] = ops(f"i{number + 1}.include.xml")
    files["data/config/game/i10.include.xml"] = "<ModOps/>"
    [deep] = found(mod_with(tmp_path / "m", files))
    assert (deep.code, deep.level) == ("N04", "info") and "10 deep" in deep.message
    shallow = {PATCH: ops("i1.include.xml"), "data/config/game/i1.include.xml": "<ModOps/>"}
    assert found(mod_with(tmp_path / "s", shallow)) == []


def test_a_skipped_include_a_group_and_a_file_that_is_no_xml_are_handled_as_the_loader_does(tmp_path):
    text = '<ModOps><Include File="gone.xml" Skip="1"/><Group><Include File="in-group.xml"/></Group></ModOps>'
    root = mod_with(tmp_path / "m", {PATCH: text, "data/config/game/other.cfg.xml": "<ModOps><Include"})
    [missing] = found(root)
    assert "in-group.xml" in missing.message  # Skip: not followed; a Group: followed; broken XML: no crash


def test_the_lint_says_it_once_and_leaves_x05_to_an_include_without_a_file(tmp_path):
    root = mod_with(tmp_path / "m", {PATCH: '<ModOps><Include File="gone.xml"/><Include/></ModOps>'})
    codes = [f.code for f in modlint.lint_mod(root).findings]
    assert codes.count("N02") == 1 and codes.count("X05") == 1
    assert "error N02" in "\n".join(modlint.lint_mod(root).lines())


def test_a_nested_mod_is_followed_from_its_own_folder(tmp_path):
    inner = {"modinfo.json": json.dumps({"Anno": 8, "ModID": "inner", "Version": "1.0.0"}), PATCH: ops("/x.xml")}
    root = mod_with(tmp_path / "m", {f"inner/{name}": text for name, text in inner.items()})
    where = [f.where for f in modlint.lint_mod(root).findings if f.code == "N02"]
    assert where == [f"inner/{PATCH}:1"]
