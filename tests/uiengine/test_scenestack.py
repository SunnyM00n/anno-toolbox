"""The scenes a UI state shows together offline, on a synthetic state table (docs/ui/117/ui-states.md "The scene
stack offline")."""

from __future__ import annotations

import pytest

from annotoolbox.uiengine import scenestack

TABLE = """# name	id	parent	group	scene	resident
Root	0	-	0	-	1
Game	1	Root	0	-	1
Infotip	2	Game	0	infotipscene	1
MainTitle	3	Game	2	maintitlescene	0
Options	4	Game	2	optionsscene	0
Session	5	Game	4	-	0
HUD	6	Session	6	-	1
Minimap	7	HUD	0	minimapscene	1
OMProduction	8	HUD	7	omproductionscene	0
Pause	9	Session	0	pausescene	0
"""


def test_a_states_stack_holds_its_parents_and_their_residents_its_own_scene_on_top():
    states = scenestack.parse(TABLE)
    assert scenestack.stack(states, "OMProduction") == ["infotipscene", "minimapscene", "omproductionscene"]
    assert scenestack.stack(states, "MainTitle") == ["infotipscene", "maintitlescene"]
    assert scenestack.stack(states, "Pause") == ["infotipscene", "minimapscene", "pausescene"]


def test_a_resident_in_the_group_of_an_active_sibling_is_replaced_by_it():
    states = scenestack.parse(
        TABLE.replace("Options\t4\tGame\t2\toptionsscene\t0", "Options\t4\tGame\t2\toptionsscene\t1")
    )
    assert scenestack.stack(states, "MainTitle") == ["infotipscene", "maintitlescene"]
    assert "optionsscene" in scenestack.stack(states, "Session")


def test_an_unknown_state_and_a_loop_end_the_walk():
    states = scenestack.parse(TABLE + "Loop\t10\tLoop\t0\tloopscene\t0\n")
    assert scenestack.stack(states, "Nothing") == []
    assert scenestack.stack(states, "Loop") == ["loopscene"]


def test_a_broken_table_raises_its_own_error(tmp_path):
    with pytest.raises(scenestack.CStateTableError):
        scenestack.parse("Root\tx\t-\t0\t-\t1\n")
    with pytest.raises(scenestack.CStateTableError):
        scenestack.read(tmp_path / "missing.tsv")
    with pytest.raises(scenestack.CStateTableError):
        scenestack.parse("Root\t0\t-\n")
    assert scenestack.parse("") == {}


def test_the_shipped_table_stacks_the_hud_under_an_object_menu():
    states = scenestack.read()
    stack = scenestack.stack(states, "OMProduction")
    assert stack[-1] == "omproductionscene" and "minimapscene" in stack and "hudgovernorsbarscene" in stack
    assert "minimapscene" not in scenestack.stack(states, "MainTitle")
