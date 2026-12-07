import math

from annotoolbox.guiold import effects2070


def test_the_shared_functions_hold_the_shipped_values():
    shared = effects2070.SHARED
    up, down = shared["MainMenuUtils.ButtonScaleUp"], shared["MainMenuUtils.ButtonScaleDown"]
    assert up.needs_enabled and not down.needs_enabled
    assert (up.effect.to["scale_x"], down.effect.to["scale_x"], up.effect.seconds) == (1.0, 0.8, 0.075)
    assert shared["MainMenuUtils.ButtonBounceDown"].effect.to["scale_x"] == 0.9
    assert shared["MainMenuUtils.CheckBoxRightMouseExit"].effect.to == {"left": 5.0}


def test_a_series_runs_one_after_another_and_a_parallel_together():
    steps, end = effects2070.timeline(effects2070.SHARED["MainMenuUtils.HighlightStar"].effect)
    assert [step.start for step in steps] == [0.0, 2.0, 2.0, 2.0]  # set, delay, set, then both changes at once
    assert [step.end for step in steps][-2:] == [2.3, 2.1]
    assert end == 2.3


def test_a_loop_and_the_curve_of_a_change():
    [step], _ = effects2070.timeline(effects2070.rotating(math.pi, 2.0))
    assert step.is_loop and step.values == {"rotation": 180.0} and step.curve == 0
    [step], _ = effects2070.timeline(effects2070.fading(0.5, "EaseOut", 0.2))
    assert step.curve == 2 and step.end == 0.2
