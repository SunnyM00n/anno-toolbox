import pytest

from annotoolbox.infra.phases import CPhases


def test_steps_are_listed_in_the_order_they_first_ran_and_add_up():
    phases = CPhases()
    with phases.time("lint"):
        pass
    with phases.time("pack"):
        pass
    with phases.time("lint"):
        pass
    line = phases.line("merge phases")
    assert line.startswith("merge phases: lint ") and line.index("lint") < line.index("pack")
    assert line.count("lint") == 1


def test_a_step_that_raises_is_still_counted():
    phases = CPhases()
    with pytest.raises(ValueError), phases.time("check"):
        raise ValueError
    assert "check" in phases.m_seconds


def test_without_a_step_the_line_is_the_title():
    assert CPhases().line("merge phases") == "merge phases"
