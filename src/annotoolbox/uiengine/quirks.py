"""The quirks lint, without Qt: what a converted screen carries only because of how the old engine worked.

A converted screen carries the design in Phoenix's own means, not behaviour that exists only because of the old engine
(a value only its arithmetic made, a timeline replayed key by key, an engine's internal order). ``find(doc, rows)`` reads a
transfer document (``uimodel.records.SUiDoc``) against data rows, each a signal, its reason, Phoenix's own way and the
tag of how well it is known. A finding warns and never refuses a write. ``dropped`` is the first of the three actions: the
document without the quirk. A finding may be kept by decision (``CKept``) so a known exception does not come back.
docs/ui-editor-rework.md, section 11.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable
from dataclasses import dataclass, replace
from pathlib import Path

from ..infra.i18n import N_, tr
from ..suite import carry
from ..uimodel.evidence import EEvidence
from ..uimodel.records import EStateKind, SKey, SMotion, SNode, SProperty, SScene, STrack, SUiDoc
from . import recipes

MEASURED, FRAME_KEYS, PROPERTY, EASE, STATE = "measured", "frame_keys", "property", "ease", "state"
FRAME_KEYS_MIN = 8  # a track of at least this many evenly spaced keys is a replay [I]
FRAME_STEP_MAX_S = 1 / 20  # keys at most this far apart, evenly [I]
EVEN_S = 1e-3  # how even the spacing is [I]


@dataclass(frozen=True)
class SQuirkRow:
    """One quirk: its ``id``, the ``source`` it belongs to ("" for every source), the ``signal`` and the regular
    expression ``pattern`` it matches (the property's key, the ease's name or the state's name), the string ids of why
    it is a quirk and of Phoenix's own way, a ``lacks`` string id that words what a player may have got (offered with the
    "Phoenix lacks this" action) and the ``tag`` of how well the row is known."""

    id: str
    signal: str
    why: str
    way: str
    source: str = ""
    pattern: str = ""
    lacks: str = ""
    tag: str = recipes.INFERRED


@dataclass(frozen=True)
class SFinding:
    """A quirk in a document: the row, the node, what was found (``what``: the property, state or ease) and its value."""

    row: SQuirkRow
    node_id: str
    node_name: str
    what: str
    value: str = ""

    def line(self) -> str:
        """The finding in one line for the Problems dock."""
        return tr(
            "ui.quirk_line", rule=self.row.id, element=self.node_name or self.node_id, why=tr(self.row.why),
            way=tr(self.row.way), tag=tr(TAG_NAMES[self.row.tag]),
        )  # fmt: skip


TAG_NAMES = {
    recipes.READ: N_("ui.quirk_tag_read"),
    recipes.CARRIED: N_("ui.quirk_tag_carried"),
    recipes.INFERRED: N_("ui.quirk_tag_inferred"),
}


GENERIC_ROWS = (
    SQuirkRow("Q-measured", MEASURED, N_("ui.quirk_measured_why"), N_("ui.quirk_measured_way")),
    SQuirkRow(
        "Q-replay", FRAME_KEYS, N_("ui.quirk_replay_why"), N_("ui.quirk_replay_way"), lacks=N_("ui.quirk_replay_lacks")
    ),
)  # the rows that hold for every source: the rule's own


def _names(root: SNode) -> dict[str, str]:
    found = {root.id: root.name}
    for child in root.children:
        found |= _names(child)
    return found


def _tracks(doc: SUiDoc) -> list[tuple[str, STrack]]:
    motions: list[SMotion] = [*doc.motions]
    for scene in doc.scenes:
        motions += [m for m in (scene.show, scene.hide, scene.intro, scene.outro) if m is not None]
    return [(motion.name, track) for motion in motions for track in motion.tracks]


def is_replay(keys: tuple[SKey, ...]) -> bool:
    """Whether keys are one per frame: enough of them, evenly spaced and close together."""
    if len(keys) < FRAME_KEYS_MIN:
        return False
    steps = [later.time_s - earlier.time_s for earlier, later in zip(keys, keys[1:], strict=False)]
    return 0 < min(steps) and max(steps) <= FRAME_STEP_MAX_S and max(steps) - min(steps) <= EVEN_S


def _matches(row: SQuirkRow, text: str) -> bool:
    return bool(row.pattern) and re.search(row.pattern, text, re.IGNORECASE) is not None


def _is_measured(prop: SProperty) -> bool:
    return prop.evidence is not None and prop.evidence.grade is EEvidence.MEASURED


def find(doc: SUiDoc, rows: Iterable[SQuirkRow], kept: Collection[tuple[str, str]] = ()) -> list[SFinding]:
    """The quirks of ``doc`` that ``rows`` name (a row of another source is skipped), in the order of the document;
    ``kept`` are the (row id, node id) pairs decided to stay."""
    wanted = [row for row in rows if not row.source or row.source == doc.source]
    names: dict[str, str] = {}
    for scene in doc.scenes:
        names |= _names(scene.root)
    found: list[SFinding] = []
    for node_id, properties in doc.properties.items():
        for prop in properties:
            for row in wanted:
                if (row.signal == MEASURED and _is_measured(prop)) or (
                    row.signal == PROPERTY and _matches(row, prop.key)
                ):
                    found.append(SFinding(row, node_id, names.get(node_id, ""), prop.key, str(prop.value)))
    for node_id, states in doc.states.items():
        for state in states:
            found += [
                SFinding(row, node_id, names.get(node_id, ""), state.name, state.kind.value)
                for row in wanted
                if row.signal == STATE and state.kind is EStateKind.NAMED and _matches(row, state.name)
            ]
    for motion_name, track in _tracks(doc):
        for row in wanted:
            if row.signal == FRAME_KEYS and is_replay(track.keys):
                found.append(
                    SFinding(row, track.node_id, names.get(track.node_id, ""), track.property_key, motion_name)
                )
            if row.signal == EASE:
                eases = {key.ease for key in track.keys if isinstance(key.ease, str) and _matches(row, key.ease)}
                found += [
                    SFinding(row, track.node_id, names.get(track.node_id, ""), track.property_key, ease)
                    for ease in sorted(eases)
                ]
    return [each for each in found if (each.row.id, each.node_id) not in kept]


def dropped(doc: SUiDoc, findings: Iterable[SFinding]) -> SUiDoc:
    """``doc`` without what the findings name: a property or state is removed from its node, a track from its motion
    (the Phoenix default stays). The first of the three actions on a finding."""
    gone = {(each.node_id, each.what) for each in findings}

    def clean(motion: SMotion | None) -> SMotion | None:
        if motion is None:
            return None
        tracks = tuple(track for track in motion.tracks if (track.node_id, track.property_key) not in gone)
        return replace(motion, tracks=tracks)

    scenes = [
        SScene(scene.name, scene.root, clean(scene.show), clean(scene.hide), clean(scene.intro), clean(scene.outro))
        for scene in doc.scenes
    ]
    motions = [kept for kept in (clean(motion) for motion in doc.motions) if kept is not None]
    properties = {
        node_id: tuple(prop for prop in props if (node_id, prop.key) not in gone)
        for node_id, props in doc.properties.items()
    }
    states = {
        node_id: tuple(state for state in each if (node_id, state.name) not in gone)
        for node_id, each in doc.states.items()
    }
    return replace(doc, scenes=scenes, motions=motions, properties=properties, states=states)


def purpose_of(finding: SFinding) -> str:
    """The words for the "Phoenix lacks this" path when the person says the player did get it: what the row says a
    player may have had, else its reason."""
    return tr(finding.row.lacks or finding.row.why)


@dataclass(frozen=True)
class SDecision:
    """A finding kept by decision: the row, the node, why and when."""

    row: str
    node: str
    reason: str
    date: str


class CKept:
    """The project's findings kept by decision, in one JSON file."""

    def __init__(self, decisions: Iterable[SDecision] = ()) -> None:
        self.m_decisions = list(decisions)
        self.m_doc: carry.SDoc | None = None  # what the file held when it was read (``save`` checks it)

    def pairs(self) -> set[tuple[str, str]]:
        return {(each.row, each.node) for each in self.m_decisions}

    def keep(self, finding: SFinding, reason: str, date: str) -> None:
        """Keep a finding with a reason and a date; ``ValueError`` without a reason."""
        if not reason.strip():
            raise ValueError(tr("ui.quirk_reason_needed"))
        self.m_decisions = [d for d in self.m_decisions if (d.row, d.node) != (finding.row.id, finding.node_id)]
        self.m_decisions.append(SDecision(finding.row.id, finding.node_id, reason.strip(), date))

    @classmethod
    def load(cls, path: Path) -> CKept:
        """The decisions kept at ``path``; none where there is no file. A file that cannot be read, or is a newer
        Toolbox's, loads empty too but is never saved over (``save`` raises ``CProjectFileError``)."""
        doc = carry.open("quirks", path)
        try:
            found = cls(
                SDecision(str(d["row"]), str(d["node"]), str(d["reason"]), str(d["date"])) for d in doc.data["kept"]
            )
        except (KeyError, TypeError, ValueError) as exc:  # another shape: never taken for empty
            found, doc = cls(), carry.misshapen(doc, exc)
        found.m_doc = doc
        return found

    def save(self, path: Path) -> None:
        """Keep the decisions at ``path`` (whole or not at all); ``CProjectFileError`` for a file it must not replace."""
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = [{"row": d.row, "node": d.node, "reason": d.reason, "date": d.date} for d in self.m_decisions]
        over = self.m_doc if self.m_doc is not None and self.m_doc.path == path else carry.open("quirks", path)
        carry.save(path, {"kept": rows}, over=over)
        self.m_doc = carry.open("quirks", path)
