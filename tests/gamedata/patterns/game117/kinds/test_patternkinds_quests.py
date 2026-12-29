import re

from annotoolbox.gamedata.patterns.game117.kinds import quests


def _kind(name):
    return next(kind for kind in quests.KINDS if kind.name == name)


def test_retired_assets_of_117_are_left_out_and_live_ones_kept():
    live = _kind("quest-storyline").selectors[0].names
    assert not re.search(live, "Colosseum Decision TechIncidents B8 DEPRECATED")
    assert not re.search(live, "OUTDATED Pool Rebellion Governor Decisions")
    assert re.search(live, "Unlock Aegyptus")


def test_a_notification_a_text_pool_and_an_icon_are_one_kind_each():
    for template in ("Notification", "TextPool", "Icon"):
        kinds = [kind for kind in quests.KINDS if kind.selectors[0].template == template]
        assert len(kinds) == 1, template
