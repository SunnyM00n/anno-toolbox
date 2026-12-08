"""The 117 preview's measured values: each number or rule read off recordings of the game's widgets or a screenshot,
with where from and the question that would replace it. None of them is proof.

Start at ``value(ident)``, what the code reads; ``switch_off(areas)`` / ``without(areas)`` give an ablation run, in which
a record gives its ``neutral``. One module per area: ``record`` (the record's shape), ``layout`` (a placed file's root,
editor-hidden layers, resets), ``lists`` (grids, wheels, tabs) and ``text`` (labels, line breaking, markup). A record leaves its
``ENTRIES`` once a file or the program answers its question. The rules whose shape is measured are ``listrules`` and
``textrules``, which this module does not import.
"""

from __future__ import annotations

from ...infra.measuredrecord import CRegistry
from . import layout, lists, text
from .record import SMeasured

AREAS = ("layout", "lists", "text")
ENTRIES: tuple[SMeasured, ...] = (*layout.ENTRIES, *lists.ENTRIES, *text.ENTRIES)
g_registry = CRegistry(ENTRIES)
value, off, on_switch = g_registry.value, g_registry.off, g_registry.on_switch
switch_off, reset, without = g_registry.switch_off, g_registry.reset, g_registry.without
