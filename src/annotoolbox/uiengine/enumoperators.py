"""What the enum operators give for one enum entry: ``EnumToBoolean`` one flag per target, ``EnumToValue`` the value
its enum asset holds for the entry, ``EnumToEvent`` the targets it fires. Read from the operators' stored fields
(``EnumAsset``, ``RuleId``, ``BindingInfos``); the entry-to-value table is checked against the game's dumps
(``operatorfit``, docs/ui/117/layout.md "Bindings that lay a stack out").

``outputs(node, target_count, entry, root_of)`` is the entry; ``scope.CScope`` and ``operatorfit`` call it.
"""

from __future__ import annotations

from collections.abc import Callable

from ..formats import phoenixedit
from . import fields
from .scopevalues import ENUM_BOOLEAN, ENUM_CONVERTERS

ENUM_EVENT = "5e3ef09a"
ENUM_OPERATORS = (*ENUM_CONVERTERS, ENUM_EVENT)


def _targets(instance: dict) -> dict[int, object]:
    """The entry each target index stands for (``BindingInfos``: ``TargetIndex`` -> ``EnumValueId``)."""
    return {
        int(fields.get(info, "TargetIndex", 0) or 0): fields.get(info, "EnumValueId")
        for info in phoenixedit.objects(instance, "BindingInfos")
    }


def _value_of(instance: dict, entry: int, root_of: Callable[[object], dict | None]):
    """The value the instance's enum asset gives ``entry`` under the rule ``RuleId``; None where it has none."""
    asset = root_of(fields.get(instance, "EnumAsset"))
    rule = fields.get(instance, "RuleId")
    for record in phoenixedit.objects(asset, "ConversionRules") if asset is not None else []:
        if fields.get(record, "RuleId") != rule:
            continue
        for value in phoenixedit.objects(record, "ConversionValues"):
            if fields.get(value, "EnumEntryUniqueId") == entry:
                got = fields.get(value, "Value")
                return got[1] if isinstance(got, tuple) else got
    return None


def outputs(operator: str, binding_node: dict, target_count: int, entry, root_of: Callable[[object], dict | None]):
    """The outputs of the enum operator ``operator`` of ``binding_node`` for the enum entry ``entry``: a flag per
    target (``EnumToBoolean``, ``EnumToEvent``: whether it fires), or the one value (``EnumToValue``). None: not an
    enum entry, no operator object, or no such value."""
    instances = phoenixedit.objects(binding_node, "ConverterInstance")
    if not instances or not isinstance(entry, int) or isinstance(entry, bool):
        return None
    if operator in (ENUM_BOOLEAN, ENUM_EVENT):
        wanted = _targets(instances[0])
        return [wanted.get(i) == entry for i in range(target_count)]
    got = _value_of(instances[0], entry, root_of)
    return None if got is None else [got]
