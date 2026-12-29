"""The condition and action templates of 2205's triggers as one stored table (patterntriggers2205): the schema's
templates with the assets that name them, the table written and checked, and a table that does not read."""

from __future__ import annotations

import pytest
from tests.fakes import FakeTree
from tests.mod.sheet2205fakes import sheet_files

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game2205 import pattern2205, patterntriggers2205

TEMPLATES = (
    "<Templates><Group><Name>t</Name>"
    "<Template><Name>Trigger</Name><Properties><Standard /></Properties></Template>"
    "<Template><Name>ConditionAlwaysTrue</Name><Properties /></Template>"
    "<Template><Name>ConditionNeverUsed</Name><Properties /></Template>"
    "<Template><Name>ActionEnableQuest</Name><Properties /></Template>"
    "<Template><Name>Conditionally</Name><Properties /></Template>"
    "</Group></Templates>"
)
TRIGGERS = (
    "<Group><Assets>"
    "<Asset><Template>Trigger</Template><Values><Standard><GUID>40</GUID><Name>t1</Name></Standard>"
    "<TriggerCondition><Template>ConditionAlwaysTrue</Template></TriggerCondition>"
    "<TriggerActions><Item><Template>ActionEnableQuest</Template></Item>"
    "<Item><Template>ActionEnableQuest</Template></Item><Item><Template>ActionNotInTheSchema</Template></Item>"
    "</TriggerActions></Values></Asset>"
    "<Asset><Template>Trigger</Template><Values><Standard><GUID>41</GUID><Name>t2</Name></Standard>"
    "<TriggerCondition><Template>ConditionAlwaysTrue</Template></TriggerCondition></Values></Asset>"
    "</Assets></Group>"
)


def sheet(templates: str = TEMPLATES):
    files = sheet_files(
        **{"data/config/game/asset/triggers.xml": TRIGGERS, "data/config/game/asset/templates.xml": templates}
    )
    return pattern2205.load(FakeTree(files), "data18")


def test_every_condition_and_action_of_the_schema_is_listed_with_the_assets_that_name_it():
    assert patterntriggers2205.read(sheet()) == {
        "ActionEnableQuest": {"kind": "action", "assets": 1},  # an asset counts once however often it names it
        "ConditionAlwaysTrue": {"kind": "condition", "assets": 2},
        "ConditionNeverUsed": {"kind": "condition", "assets": 0},
    }  # a name the schema lacks and a template that only starts with the word are no triggers


def test_update_writes_the_table_and_check_finds_nothing_then_what_changed(tmp_path):
    path = tmp_path / "triggers.json"
    table = patterntriggers2205.read(sheet())
    assert patterntriggers2205.update(table, "data18", path) == ["triggers: 2 conditions, 1 actions, 2 used"]
    assert patterntriggers2205.check(table, path) == []
    fresh = {
        "ConditionAlwaysTrue": {"kind": "condition", "assets": 0},
        "ConditionNeverUsed": {"kind": "condition", "assets": 5},
        "ActionBankrupt": {"kind": "action", "assets": 1},
    }
    assert patterntriggers2205.check(fresh, path) == [
        "triggers: new action ActionBankrupt",
        "triggers: gone action ActionEnableQuest",
        "triggers: ConditionAlwaysTrue is now unused",
        "triggers: ConditionNeverUsed is now used",
    ]


def test_check_without_a_table_says_so_and_a_file_that_is_not_a_table_raises(tmp_path):
    assert patterntriggers2205.check({}, tmp_path / "none.json") == ["triggers: no file (run update)"]
    for text in ("not json", "[1]", '{"triggers": []}', '{"triggers": {"A": 1}}', '{"triggers": {"A": {}}}'):
        path = tmp_path / "bad.json"
        path.write_text(text, encoding="utf-8", newline="\n")
        with pytest.raises(patterndata.CPatternError, match="triggers file"):
            patterntriggers2205.stored(path)


def test_the_stored_table_joins_the_conditions_and_the_actions_the_install_uses():
    kept = patterntriggers2205.stored()
    assert kept is not None
    kinds = {row["kind"] for row in kept.values()}
    assert kinds == {"condition", "action"}
    used = [name for name, row in kept.items() if row["assets"]]
    assert sum(1 for name in used if name.startswith("Condition")) >= 40
    assert sum(1 for name in used if name.startswith("Action")) >= 25
    assert kept["ConditionAlwaysTrue"]["assets"] > 100
