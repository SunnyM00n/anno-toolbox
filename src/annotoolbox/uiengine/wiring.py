"""The view model lens without Qt: the fields of a screen's data with their wiring state, the signals that move them, and
what a new binding offers first (docs/ui-editor-rework.md, section 9).

A field is **engine** (the game's own data class has it), **declared** (a field of ours, its signal named or not yet
there), **wired** (the signal exists in the script list the library gave) or **seen** (seen working in a build, dated).
``COwnModel`` keeps the fields of ours and the requests to the helper library in the project; the editor never writes the
library. ``offers`` lists, for a new binding's source, the engine's fields of the scene's data first, then the file's own
fields. The wiring states from the script list are inferred [I]: the library's manifest is not read yet.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from ..infra.i18n import N_
from ..suite import carry
from .viewmodels import CScriptList, CViewModels, SClassDef

ENGINE, DECLARED, WIRED, SEEN = "engine", "declared", "wired", "seen"
STATE_NAMES = {
    ENGINE: N_("ui.wiring_engine"),
    DECLARED: N_("ui.wiring_declared"),
    WIRED: N_("ui.wiring_wired"),
    SEEN: N_("ui.wiring_seen"),
}
OWN = "own"
DEPTH = 3  # child objects followed below the scene's data object [I]


@dataclass(frozen=True)
class SOwnField:
    """A field of ours: its ``name``, ``type`` (a property type name), the ``signal`` that should set it (a script list
    call such as ``table.name``, "" where none is named) and, once seen working, the build and date."""

    name: str
    type: str = ""
    signal: str = ""
    seen_build: str = ""
    seen_date: str = ""


@dataclass(frozen=True)
class SOffer:
    """One choice for a binding's source: its ``label``, ``kind`` (engine or own), the field ``path`` (ids, for an engine
    field) or ``name`` (for an own one), the ``type`` and the wiring ``state``."""

    label: str
    kind: str
    state: str
    type: str = ""
    path: tuple[int, ...] = ()
    name: str = ""


def state_of(own: SOwnField, signals: Collection[str]) -> str:
    """The wiring state of a field of ours: seen when it has a build, wired when its signal is in ``signals`` (the calls
    of the script list), else declared."""
    if own.seen_build:
        return SEEN
    return WIRED if own.signal and own.signal in signals else DECLARED


class COwnModel:
    """The fields of ours of one project and game, in the order they were declared."""

    def __init__(self, fields: Iterable[SOwnField] = (), doc: carry.SDoc | None = None) -> None:
        self.m_fields: dict[str, SOwnField] = {each.name: each for each in fields}
        self.m_doc = doc  # what the file held when it was read: ``save`` never writes over one it could not read

    @classmethod
    def load(cls, path: Path) -> COwnModel:
        """The model kept at ``path``; empty where there is none. A file that cannot be read, or is a newer
        Toolbox's, loads empty too but is never saved over (``save`` raises ``CProjectFileError``)."""
        doc = carry.open("wiring", path)
        try:
            fields = [SOwnField(**{key: str(value) for key, value in each.items()}) for each in doc.data["fields"]]
        except (KeyError, TypeError, ValueError, AttributeError) as exc:  # another shape: never taken for empty
            return cls(doc=carry.misshapen(doc, exc))
        return cls(fields, doc)

    def save(self, path: Path) -> None:
        """Keep the model at ``path`` (whole or not at all); ``CProjectFileError`` for a file it must not replace."""
        over = self.m_doc if self.m_doc is not None and self.m_doc.path == path else carry.open("wiring", path)
        carry.save(path, {"fields": [asdict(each) for each in self.m_fields.values()]}, over=over)
        self.m_doc = carry.open("wiring", path)

    def declare(self, field: SOwnField) -> None:
        """Add a field of ours; ``ValueError`` for no name or one that is taken."""
        if not field.name.strip() or field.name in self.m_fields:
            raise ValueError(field.name)
        self.m_fields[field.name] = field

    def remove(self, name: str) -> None:
        self.m_fields.pop(name, None)

    def set_signal(self, name: str, signal: str) -> None:
        if name in self.m_fields:
            self.m_fields[name] = replace(self.m_fields[name], signal=signal)

    def mark_seen(self, name: str, build: str, date: str) -> None:
        """Record that the field was seen working in the game (``build``, ``date``)."""
        if name in self.m_fields:
            self.m_fields[name] = replace(self.m_fields[name], seen_build=build, seen_date=date)

    def request(self, name: str) -> str:
        """The request to the helper library for a field of ours, as text to copy: what to write and by what signal."""
        found = self.m_fields[name]
        signal = found.signal or "-"
        return f"field {found.name} ({found.type or 'any'}); set by {signal}"


def signals_of(script: CScriptList | None) -> frozenset[str]:
    """The calls of the script list's readouts: what a field of ours may name as its signal."""
    return frozenset(readout.call for readout in script.readouts()) if script is not None else frozenset()


def setters_of(own: COwnModel, call: str) -> list[str]:
    """The names of the fields of ours that name ``call`` as their signal."""
    return [each.name for each in own.m_fields.values() if each.signal == call]


def _ids_by_name(names: dict[int, str]) -> dict[str, int]:
    """Field name -> id, for the names that belong to one id only (a name the table gives twice is ambiguous)."""
    found: dict[str, list[int]] = {}
    for uid, name in names.items():
        found.setdefault(name.rsplit(".", 1)[-1], []).append(uid)
    return {name: uids[0] for name, uids in found.items() if len(uids) == 1}


def engine_offers(
    models: CViewModels | None, context: SClassDef | None, names: dict[int, str], root: tuple[int, ...] = ()
) -> list[SOffer]:
    """The value fields the scene's data class holds, and the fields of the child objects below it (``DEPTH`` deep), as
    paths from ``root`` (the data object's own id); a field whose id the table does not give is left out."""
    if models is None or context is None:
        return []
    ids = _ids_by_name(names)
    out: list[SOffer] = []

    def walk(class_def: SClassDef, path: tuple[int, ...], labels: tuple[str, ...], seen: frozenset[str]) -> None:
        for each in class_def.fields:
            uid = ids.get(each.name)
            if uid is None or each.kind == "array":
                continue
            here, spelled = (*path, uid), (*labels, each.name)
            if each.kind == "child":
                child = models.m_classes.get(each.child_class or "")
                if child is not None and child.name not in seen and len(spelled) < DEPTH:
                    walk(child, here, spelled, seen | {child.name})
            else:
                out.append(SOffer(".".join(spelled), ENGINE, ENGINE, each.type, here))

    walk(context, root, (), frozenset({context.name}))
    return out


def offers(
    models: CViewModels | None,
    context: SClassDef | None,
    names: dict[int, str],
    own_properties: Iterable[tuple[str, str]],
    own: COwnModel,
    signals: Collection[str],
    root: tuple[int, ...] = (),
) -> list[SOffer]:
    """What a new binding's source offers, reuse first: the engine's fields in the screen's context, then the file's own
    properties (``own_properties``: name and type), each with the wiring state of the field of ours of that name."""
    found = engine_offers(models, context, names, root)
    for name, type_name in own_properties:
        declared = own.m_fields.get(name)
        state = state_of(declared, signals) if declared is not None else DECLARED
        found.append(SOffer(f"own.{name}", OWN, state, type_name, name=name))
    return found
