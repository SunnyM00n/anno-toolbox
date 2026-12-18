"""Mod lint T01 (a block the asset's template lacks) and T02 (a script no file backs)."""

from annotoolbox.mod import modlint, modlintblocks

TEMPLATES = (
    "<Templates><Group><Template><Name>Guildhouse</Name><Properties><Standard /><Warehouse /></Properties></Template>"
    "<Template><Name>Warehouse</Name><Properties><Standard /><Warehouse /><Upgradable /></Properties></Template>"
    "</Group></Templates>"
)
ASSETS = (
    "<ModOps><ModOp Type='addNextSibling' GUID='1'>"
    "<Asset><Template>{template}</Template><Values><Standard><GUID>7</GUID></Standard>"
    "<Upgradable><PossibleUpgrades /></Upgradable><IncidentInfectable /></Values></Asset></ModOp></ModOps>"
)


def _mod(tmp_path, files):
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def test_a_block_the_template_lacks_is_reported(tmp_path):
    mod = _mod(tmp_path, {"data/base/config/export/assets.xml": ASSETS.format(template="Guildhouse")})
    [finding] = modlintblocks.lint_blocks(mod, TEMPLATES)
    assert finding.code == "T01" and finding.where == "data/base/config/export/assets.xml"
    assert "7 (Guildhouse: Upgradable)" in finding.message and "IncidentInfectable" in finding.message
    assert "2 property block(s)" in finding.message


def test_t01_is_an_info_row_so_a_strict_lint_does_not_fail_on_it(tmp_path):
    mod = _mod(tmp_path, {"a.xml": ASSETS.format(template="Guildhouse")})
    [finding] = modlintblocks.lint_blocks(mod, TEMPLATES)
    assert finding.level == "info" and finding.is_unverified
    result = modlint.lint_mod(mod, templates_text=TEMPLATES)
    assert [f.level for f in result.findings if f.code == "T01"] == ["info"]


def test_the_kept_blocks_pass_and_only_those(tmp_path):
    templates = TEMPLATES.replace(
        "</Group>", "<Template><Name>Tree</Name><Properties><Standard /></Properties></Template></Group>"
    )
    tree = (
        "<ModOps><ModOp><Asset><Template>Tree</Template><Values><Standard><GUID>9</GUID></Standard>"
        "<Ornament /></Values></Asset></ModOp></ModOps>"
    )
    mod = _mod(tmp_path, {"a.xml": tree, "b.xml": tree.replace("<Ornament />", "<Upgradable />")})
    found = modlintblocks.lint_blocks(mod, templates)
    assert [f.where for f in found] == ["b.xml"]


def test_each_xml_file_is_parsed_once_for_both_rules(tmp_path, monkeypatch):
    mod = _mod(tmp_path, {"a.xml": ASSETS.format(template="Guildhouse"), "b.xml": "<ModOps />"})
    parsed = []
    real = modlintblocks.ET.fromstring
    monkeypatch.setattr(modlintblocks.ET, "fromstring", lambda text: parsed.append(text) or real(text))
    modlint.lint_mod(mod, templates_text=TEMPLATES, has_base=lambda path: True)
    assert (
        len([t for t in parsed if isinstance(t, str) and t.startswith("<ModOps><ModOp")]) == 1
    )  # one parse serves T01 and T02


def test_a_template_that_has_the_block_or_is_unknown_is_not_reported(tmp_path):
    mod = _mod(
        tmp_path,
        {
            "a.xml": ASSETS.format(template="Warehouse").replace("<IncidentInfectable />", ""),
            "b.xml": ASSETS.format(template="Nobody"),
        },
    )
    assert modlintblocks.lint_blocks(mod, TEMPLATES) == []


def test_a_template_the_mod_adds_counts(tmp_path):
    own = (
        "<ModOps><ModOp Type='addNextSibling' Template='Warehouse'><Template><Name>Warehouse2070</Name><Properties>"
        "<Standard /><Upgradable /><IncidentInfectable /></Properties></Template></ModOp></ModOps>"
    )
    mod = _mod(tmp_path, {"templates.xml": own, "assets.xml": ASSETS.format(template="Warehouse2070")})
    assert modlintblocks.lint_blocks(mod, TEMPLATES) == []


def test_a_script_no_file_backs_is_reported(tmp_path):
    item = "<Asset><Values><ScriptFileName>data/anno2070/script/actions/use_1.lua</ScriptFileName></Values></Asset>"
    other = item.replace("use_1", "use_2")
    mod = _mod(
        tmp_path, {"assets.xml": f"<ModOps>{item}{other}</ModOps>", "data/anno2070/script/actions/use_1.lua": "x"}
    )
    [finding] = modlintblocks.lint_scripts(mod, lambda path: False)
    assert finding.code == "T02" and "use_2.lua" in finding.message and "use_1.lua" not in finding.message
    assert modlintblocks.lint_scripts(mod, lambda path: path.endswith("use_2.lua")) == []


def test_lint_mod_runs_the_rules_only_with_what_they_need(tmp_path):
    mod = _mod(tmp_path, {"data/base/config/export/assets.xml": ASSETS.format(template="Guildhouse")})
    assert not [f for f in modlint.lint_mod(mod).findings if f.code in ("T01", "T02")]
    codes = {f.code for f in modlint.lint_mod(mod, templates_text=TEMPLATES, has_base=lambda path: True).findings}
    assert "T01" in codes
