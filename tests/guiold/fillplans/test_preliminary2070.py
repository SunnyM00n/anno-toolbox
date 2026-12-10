"""The table of the preliminary windows: its states are states the engine reads, and no dialog is listed twice."""

from __future__ import annotations

from annotoolbox.guiold.fillplans import preliminary2070, registry
from annotoolbox.guiold.valuesstate import state_of


def test_every_state_of_a_preliminary_window_is_one_the_engine_reads():
    for name, row in preliminary2070.PRELIMINARY.items():
        assert row.result in (preliminary2070.DRAWN, preliminary2070.PARTLY), name
        assert row.note and row.states, name
        for state in row.states:
            state_of(state)


def test_a_window_is_either_preliminary_or_blocked_and_a_state_needs_a_plan():
    assert not set(preliminary2070.PRELIMINARY) & set(preliminary2070.BLOCKED)
    for name, row in preliminary2070.PRELIMINARY.items():
        if any(row.states):
            assert name in registry.PLANS, name
