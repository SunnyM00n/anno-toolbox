"""The scenes a UI state shows together, worked out without the game: the state with its parents up to the root, each
with its scene, and the states that open with a parent and stay open beside it (resident: the HUD's bars).

``read(path)`` reads a state table (``STATES_117`` for Anno 117, ``scripts/scene_stacks.py`` writes it); ``stack(states,
name)`` gives the scene files from the bottom to the top. docs/ui/117/ui-states.md "The scene stack offline"; the
order between the parts is ours [I], the live link's ``ui.scene`` order is the game's (``follow``).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

STATES_117 = Path(__file__).parent / "data" / "scene-stacks-117.tsv"
COLUMNS = ("name", "id", "parent", "group", "scene", "resident")


class CStateTableError(ValueError):
    """A state table that cannot be read: a row of the wrong shape, a number that is none."""


@dataclass(frozen=True)
class SState:
    """One UI state: its parent, its group (states of one group under one parent replace each other, group 0 stacks),
    its scene file ("" none) and whether it opens with its parent and stays."""

    name: str
    id: int
    parent: str = ""
    group: int = 0
    scene: str = ""
    is_resident: bool = False


def read(path: Path = STATES_117) -> dict[str, SState]:
    """The states of a table (tab-separated, ``COLUMNS``, ``#`` lines are comments), by name."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise CStateTableError(f"{path}: {error}") from error
    return parse(text, str(path))


def parse(text: str, where: str = "") -> dict[str, SState]:
    """``read`` of a table's text."""
    out: dict[str, SState] = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != len(COLUMNS) or not parts[1].isdigit() or not parts[3].lstrip("-").isdigit():
            raise CStateTableError(f"{where}:{number}: not a row of {', '.join(COLUMNS)}")
        name, ident, parent, group, scene, resident = parts
        out[name] = SState(name, int(ident), "" if parent == "-" else parent, int(group), "" if scene == "-" else scene,
                           resident == "1")  # fmt: skip
    return out


def chain(states: dict[str, SState], name: str) -> list[str]:
    """``name`` and its parents, the root first; a loop in the table ends the walk."""
    out: list[str] = []
    while name in states and name not in out:
        out.append(name)
        name = states[name].parent
    return out[::-1]


def residents(states: dict[str, SState], parent: str, active: set[str]) -> list[str]:
    """The resident children of ``parent`` that open with it, by id; one in the group of an active sibling is
    replaced by it (a group other than 0)."""
    taken = {states[name].group for name in active if states[name].parent == parent and states[name].group}
    found = [
        state
        for state in states.values()
        if state.parent == parent and state.is_resident and state.name not in active and state.group not in taken
    ]
    return [state.name for state in sorted(found, key=lambda state: state.id)]


def stack(states: dict[str, SState], name: str) -> list[str]:
    """The scene files shown while ``name`` is active, the bottom first: from the root down, each active state's
    scene, then its resident children with theirs, then the next active state, ``name``'s own scene last [I]."""
    active = chain(states, name)
    out: list[str] = []
    for level in active:
        _add(states, level, set(active), out)
    return out


def _add(states: dict[str, SState], name: str, active: set[str], out: list[str]) -> None:
    """``name``'s scene and its residents' (theirs recursively) into ``out``, each scene once."""
    scene = states[name].scene
    if scene and scene not in out:
        out.append(scene)
    for child in residents(states, name, active):
        _add(states, child, active | {child}, out)
