"""Where the mods that are on clash with each other, as one sentence per mod (no Qt): an incompatible pair, a circle of
``LoadAfter``, a ``LoadAfter`` on a late mod, a mod another one replaces, two copies of a ModID. The Mods app's list
marks these rows and the tooltip says what clashes; ``clashes_of(plan)`` is the entry, ``docs/apps/mod-manager.md``
"Order and problems" the rules.
"""

from __future__ import annotations

from ..infra.i18n import tr
from ..modloader.checks import SPlan


def clashes_of(plan: SPlan | None) -> dict[str, list[str]]:
    """ModID -> what clashes for that mod, from the loader's resolution of the mods that are on; a pair shows on both
    of its mods. Empty for no plan or no clash."""
    found: dict[str, list[str]] = {}
    if plan is None:
        return found

    def add(mod_id: str, text: str) -> None:
        if text not in found.setdefault(mod_id, []):
            found[mod_id].append(text)

    resolution = plan.resolution
    for first, second in resolution.incompatible:
        add(first, tr("mods.clash.incompatible", other=second))
        add(second, tr("mods.clash.incompatible", other=first))
    for cycle in resolution.cycles:
        for mod_id in cycle:
            add(mod_id, tr("mods.clash.cycle", cycle=" → ".join(cycle)))
    for first, second in resolution.late_ignored:
        add(first, tr("mods.clash.late", other=second))
    for new, old in resolution.deprecated:
        add(old, tr("mods.clash.replaced", other=new))
        add(new, tr("mods.clash.replaces", other=old))
    for mod_id, version, left_out in resolution.duplicates:
        add(mod_id, tr("mods.clash.copies", version=version, folder=left_out))
    return found
