"""The records of the editing view and of the transfer model: nodes, properties, states, motions, bindings, resources.

A source reads its own document into these (``IUiDocument`` for the editing view, ``SUiDoc`` whole for a conversion);
each value carries the evidence it was mapped with. docs/ui/source-layers.md, "The package uimodel".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from ..uicore.drawlist import SPictureRef
from ..uicore.uvmap import WHOLE, SUv
from .curves import SBezier
from .evidence import SEvidence, SProvenance
from .roles import ERole
from .values import EUnit, EValueKind


@dataclass(frozen=True)
class SNode:
    """One element: its id in the source, its role, the source's own class, its name and children."""

    id: str
    role: ERole
    source_class: str
    name: str = ""
    children: tuple[SNode, ...] = ()
    provenance: SProvenance | None = None


@dataclass(frozen=True)
class SProperty:
    """A property of an element as the inspector shows it: ``source_key`` is the key the source stores it by."""

    key: str
    kind: EValueKind
    value: object
    label_id: str = ""  # the interface string id of its label, "" where the key is shown
    unit: EUnit = EUnit.NONE
    enum_names: tuple[str, ...] = ()
    is_editable: bool = True
    source_key: str = ""
    evidence: SEvidence | None = None


class EStateKind(StrEnum):
    """The states an element takes; ``NAMED`` is one a source names itself."""

    REST = "rest"
    HOVER = "hover"
    PRESS = "press"
    DISABLED = "disabled"
    CHECKED = "checked"
    FOCUS = "focus"
    NAMED = "named"


@dataclass(frozen=True)
class SState:
    """What an element looks like in a state: the properties that differ from rest."""

    kind: EStateKind
    name: str = ""
    properties: tuple[SProperty, ...] = ()


@dataclass(frozen=True)
class SKey:
    """A key of a track: a time, a value and the curve to the next key (a library name or handles)."""

    time_s: float
    value: object
    ease: str | SBezier = "Linear"


@dataclass(frozen=True)
class STrack:
    """The keys that drive one property of one element."""

    node_id: str
    property_key: str
    keys: tuple[SKey, ...] = ()


class EMotionTrigger(StrEnum):
    """What starts a motion."""

    SHOW = "show"
    HIDE = "hide"
    EVENT = "event"
    STATE = "state"


@dataclass(frozen=True)
class SMotion:
    """A motion: tracks played together after a trigger (a tween is a track of two keys)."""

    name: str
    tracks: tuple[STrack, ...]
    duration_s: float
    trigger: EMotionTrigger = EMotionTrigger.EVENT
    trigger_name: str = ""  # the event's or state's name
    is_looped: bool = False


@dataclass(frozen=True)
class SBinding:
    """A data path into a property, or an event into an action, through an operator."""

    node_id: str
    data_path: str = ""
    property_key: str = ""
    event: str = ""
    action: str = ""
    operator: str = ""


@dataclass(frozen=True)
class SDataSlot:
    """A place the game fills at run time: its path, the kind of value and a sample for a preview."""

    path: str
    kind: EValueKind
    sample: object = None


class EResourceKind(StrEnum):
    """What a resource is."""

    PICTURE = "picture"
    FONT = "font"
    TEXT = "text"


@dataclass(frozen=True)
class SResource:
    """A picture (with its nine-slice cut and part), a font or a text (its key or expression) an element uses."""

    kind: EResourceKind
    key: str
    picture: SPictureRef | None = None
    nine_slice: tuple[float, float, float, float] | None = None
    uv: SUv = WHOLE
    expression: str = ""


@dataclass(frozen=True)
class SScene:
    """A screen: its root element and the motions of its transitions."""

    name: str
    root: SNode
    show: SMotion | None = None
    hide: SMotion | None = None
    intro: SMotion | None = None
    outro: SMotion | None = None


@dataclass
class SUiDoc:
    """A conversion's materialised description of a source's screens, independent of the game files.

    Properties, states, motions and bindings are kept by the id of the node they belong to."""

    source: str
    scenes: list[SScene] = field(default_factory=list)
    properties: dict[str, tuple[SProperty, ...]] = field(default_factory=dict)
    states: dict[str, tuple[SState, ...]] = field(default_factory=dict)
    motions: list[SMotion] = field(default_factory=list)
    bindings: list[SBinding] = field(default_factory=list)
    slots: list[SDataSlot] = field(default_factory=list)
    resources: list[SResource] = field(default_factory=list)
