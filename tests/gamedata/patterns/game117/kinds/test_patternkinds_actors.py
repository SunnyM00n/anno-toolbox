from annotoolbox.gamedata.patterns.game117 import pattern117
from annotoolbox.gamedata.patterns.game117.kinds import actors


def test_actor_selectors_pick_the_inhabitants_and_have_no_audio_kind():
    inhabitant = next(k for k in actors.KINDS if k.name == "actor-inhabitant").selectors[0]
    assert inhabitant.template == "Inhabitant"
    assert not any(s.template in ("Audio", "SoundBank") for k in actors.KINDS for s in k.selectors)


def test_the_stored_unit_class_pattern_links_to_traffic_units():
    stored = pattern117.read_pattern("actor-unit-class")
    paths = {row["path"] for row in stored["links"]}
    assert "TrafficFeedbackClass/UnitAssets/*/UnitAsset" in paths
