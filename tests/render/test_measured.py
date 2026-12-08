"""The renderer's list of measured values (render/measured): complete entries, read by the modules that draw."""

from __future__ import annotations

import pytest

from annotoolbox.render import measured, particledraw, particles1701, qualitybudgets


def test_every_entry_names_its_source_date_build_and_the_question_that_removes_it():
    for name, entry in measured.ENTRIES.items():
        assert entry.source and entry.date and entry.build and entry.question, name


def test_a_guess_and_our_own_budgets_are_not_listed_as_measured():
    assert not {"firework_spark", "particle_range", "particle_max_instances", "particle_effect_reach"} & set(
        measured.ENTRIES
    )
    assert particles1701.FIREWORK_SPARK == 12.0
    got = (particledraw.RANGE, particledraw.MAX_INSTANCES, particledraw.EFFECT_REACH)
    assert got == (qualitybudgets.PARTICLE_RANGE, qualitybudgets.PARTICLE_INSTANCES, qualitybudgets.PARTICLE_REACH)
    assert got == (260.0, 400, 14.0)


def test_an_unknown_name_is_an_error_not_a_default():
    with pytest.raises(KeyError):
        measured.value("no such value")
