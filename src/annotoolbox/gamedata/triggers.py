"""A 117 trigger asset as a tree: its condition, its actions and the sub triggers inside it, by 117's own names.

``read_trigger(xml)`` takes a ``Trigger`` asset (or a bare ``Trigger`` element) and returns ``STriggerNode``: a ``kind``
(trigger, condition, action), the template ``name``, the leaf ``fields`` of its values and its ``children``. ``walk``
visits the tree, ``unknown_names`` lists names no 117 condition or action carries (``CONDITIONS``, ``ACTIONS``: held to
docs/trigger-mapping.md by a test), ``with_aliases`` adds another game's names from tables the caller passes. No Qt.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace

TRIGGER, CONDITION, ACTION = "trigger", "condition", "action"
CONDITIONS = frozenset(
    {
        "ConditionAlwaysTrue", "ConditionCompareVariable", "ConditionFactoryProductivity", "ConditionGoodsInRange",
        "ConditionInStorage", "ConditionIsDiscovered", "ConditionItemUsed", "ConditionLocationDiscovered",
        "ConditionObjHPCheck", "ConditionObjectCount", "ConditionObjectPosition", "ConditionObjectSelected",
        "ConditionObjectiveSignsAndFeedback", "ConditionPlayerCounter", "ConditionProductivity", "ConditionTimer",
        "ConditionTradeRouteCount", "ConditionTutorialInteraction", "ConditionUnlocked",
    }
)  # fmt: skip
ACTIONS = frozenset(
    {
        "ActionAddGoodsToItemContainer", "ActionChangeIslandOwner", "ActionChangeParticipant", "ActionDelayedActions",
        "ActionDeleteItem", "ActionDeleteObjects", "ActionDiscoverIsland", "ActionDiscoverParticipant",
        "ActionDiscoverPosition", "ActionEffect", "ActionEndQuestObjective", "ActionForceDiplomacyRelation",
        "ActionLockAsset", "ActionLoseGame", "ActionModifyVariable", "ActionMoveObject", "ActionNotification",
        "ActionPlayCameraSequence", "ActionPlaySound", "ActionRegisterTrigger", "ActionResetTrigger",
        "ActionSetIslandName", "ActionSetObjectGUID", "ActionSetObjectHitpoints", "ActionSetObjectName",
        "ActionSetObjectOrientation", "ActionSetObjectVisibility", "ActionSetObjectVisualDamage", "ActionSetSelection",
        "ActionSetVariable", "ActionSpawnObjects", "ActionStartCameraShake", "ActionStartObjectSequence",
        "ActionStartStoryline", "ActionTagLocation", "ActionTagObject", "ActionTriggerMinimapPing", "ActionUnlockAsset",
        "ActionWinGame",
    }
)  # fmt: skip


class CTriggerError(ValueError):
    """The text is not XML, or holds no ``Trigger``."""


@dataclass(frozen=True)
class STriggerNode:
    kind: str
    name: str  # the template of a condition or action; ``Trigger`` for a trigger
    fields: tuple[tuple[str, str], ...] = ()  # the leaf values of a condition or action, in file order
    children: tuple[STriggerNode, ...] = ()
    aliases: tuple[tuple[str, str], ...] = ()  # (code, text) of another game's kinds that become this name

    def is_known(self) -> bool:
        """Whether the name is one of 117's conditions or actions (a trigger is always known)."""
        return self.kind == TRIGGER or self.name in (CONDITIONS if self.kind == CONDITION else ACTIONS)


def _leaves(values: ET.Element | None) -> tuple[tuple[str, str], ...]:
    """The leaf values under ``Values``: ``<Values><Template-name><Field>x</Field>...`` as (path, text)."""
    if values is None:
        return ()
    out = []

    def visit(element: ET.Element, path: str) -> None:
        for child in element:
            here = f"{path}/{child.tag}" if path else child.tag
            if len(child):
                visit(child, here)
            elif text := (child.text or "").strip():
                out.append((here, text))

    for holder in values:  # the one element named like the template
        visit(holder, "")
    return tuple(out)


def _part(kind: str, element: ET.Element) -> STriggerNode:
    name = (element.findtext("Template") or "").strip()
    return STriggerNode(kind, name, _leaves(element.find("Values")))


def _trigger(element: ET.Element) -> STriggerNode:
    children: list[STriggerNode] = []
    condition = element.find("TriggerCondition")
    if condition is not None:
        children.append(_part(CONDITION, condition))
    for item in element.findall("TriggerActions/Item/TriggerAction"):
        children.append(_part(ACTION, item))
    for sub in element.findall("SubTriggers/Item/SubTrigger"):
        inner = sub.find("Values/Trigger")
        if inner is not None:
            children.append(_trigger(inner))
    return STriggerNode(TRIGGER, "Trigger", (), tuple(children))


def read_trigger(text: str | bytes) -> STriggerNode:
    """The tree of a ``Trigger`` asset or element; ``CTriggerError`` for text that is not XML or holds no trigger."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError as error:
        raise CTriggerError(f"not XML: {error}") from error
    trigger = root if root.tag == "Trigger" else root.find(".//Values/Trigger")
    if trigger is None:
        trigger = root.find(".//Trigger")
    if trigger is None:
        raise CTriggerError("no Trigger element")
    return _trigger(trigger)


def walk(node: STriggerNode) -> Iterator[STriggerNode]:
    """The node, then every node below it, depth first in file order."""
    yield node
    for child in node.children:
        yield from walk(child)


def unknown_names(node: STriggerNode) -> list[str]:
    """The names under ``node`` that are no 117 condition or action, each once, in order."""
    return list(dict.fromkeys(item.name for item in walk(node) if not item.is_known()))


def with_aliases(node: STriggerNode, tables: Iterable[Mapping[str, Sequence[tuple[str, str]]]]) -> STriggerNode:
    """The tree with each node's ``aliases`` filled from ``tables`` (name -> (code, text) rows), the tables in order;
    a caller passes what an extension registered, or nothing."""
    tables = list(tables)
    found = tuple(row for table in tables for row in table.get(node.name, ()))
    return replace(node, aliases=found, children=tuple(with_aliases(child, tables) for child in node.children))
