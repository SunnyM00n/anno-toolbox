"""``uicore/valuemerge``: layers of an engine's sources join in their rank, and the fallback answers what none has."""

from __future__ import annotations

from enum import IntEnum

from annotoolbox.uicore import valuemerge
from annotoolbox.uicore.valuemerge import SLayer


class ESource(IntEnum):
    LIVE = 0
    PANEL = 1
    BASELINE = 2
    NONE = 3


def test_the_first_source_that_has_a_value_wins_in_the_plans_order():
    panel = SLayer(ESource.PANEL, {"a": {(1,): 10, (2,): 20}})
    live = SLayer(ESource.LIVE, {"a": {(1,): 99}})
    baseline = SLayer(ESource.BASELINE, {"a": {(1,): 0, (3,): 30}, "b": {(4,): 40}})
    merged = valuemerge.merge([baseline, panel, live], ESource.NONE)  # the order given does not matter
    assert merged.values == {"a": {(1,): 99, (2,): 20, (3,): 30}, "b": {(4,): 40}}
    assert merged.origin("a", (1,)) == ESource.LIVE and merged.origin("a", (2,)) == ESource.PANEL
    assert merged.origin("a", (3,)) == ESource.BASELINE and merged.origin("b", (4,)) == ESource.BASELINE
    assert merged.origin("a", (9,)) == ESource.NONE  # nothing has it: the fallback's


def test_a_merge_does_not_change_the_layers_and_two_layers_of_one_source_join_in_order():
    first = SLayer(ESource.PANEL, {"a": {(1,): 1}})
    second = SLayer(ESource.PANEL, {"a": {(1,): 2, (2,): 3}})
    merged = valuemerge.merge([first, second], ESource.NONE)
    assert merged.values == {"a": {(1,): 2, (2,): 3}}
    merged.values["a"][(1,)] = 7
    assert first.values == {"a": {(1,): 1}} and second.values == {"a": {(1,): 2, (2,): 3}}
    assert valuemerge.merge([], ESource.NONE).values == {}


def test_only_the_fallback_is_not_judged():
    assert not valuemerge.is_judgeable(ESource.NONE, ESource.NONE)
    assert valuemerge.is_judgeable(ESource.PANEL, ESource.NONE)
