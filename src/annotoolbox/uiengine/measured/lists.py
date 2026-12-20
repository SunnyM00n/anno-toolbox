"""The measured values of lists, grids, wheels and tabs (``listlayout``, ``placeholders``): docs/ui/117/layout.md,
"Measured, open". ``ENTRIES`` is read through ``measured.value``.
"""

from __future__ import annotations

from .record import BUILD_30, SMeasured

_SCROLL = "the scroll types' item placing: no file states it (open, stays measured)"

ENTRIES: tuple[SMeasured, ...] = (
    SMeasured("lists.grid_packs_own_sizes", True, False, "the running game: 753 of 805 grids", "2026-12-01", _SCROLL),
    SMeasured("lists.grid_centres_short_line", True, False, "the running game: 5 of 5 centred grids", "2026-12-01", _SCROLL),
    SMeasured("lists.grid_one_line_more", 1, 0, "the running game: 1,150 of 1,152 grid placings", "2026-12-01", _SCROLL),
    SMeasured("lists.grid_makes_visible_lines", True, False,
              "the running game: 1,150 of 1,152 grid placings; a grid without visible counts makes all [I]", "2026-12-01", _SCROLL),
    SMeasured("lists.grid_reversed_from_last", True, False, "the running game: 36 of 36 reversed grids", "2026-12-01", _SCROLL),
    SMeasured("lists.grid_first_visible_at_origin", True, False, "the running game: 3 of 4 scrolled grids", "2026-12-01", _SCROLL),
    SMeasured("lists.radial_list_steps_between", True, False,
              "one radial list, which steps TotalAngle / (VisibleItems - 1): the code's step by the count is neither",
              "2026-11-17", "the radial list's step: no file states it (open)", BUILD_30),
    SMeasured("lists.radial_groups_keep_paddings", True, False,
              "one wheel, the minimap's: 18 items, 5 groups, a step of 18.611 degrees", "2026-12-01",
              "RadialGroupLayout's paddings, step and first item's angle (open)"),
    SMeasured("lists.radial_open_group_takes_rest", True, False, "one wheel, the minimap's", "2026-12-01",
              "how RadialGroupLayout shares the items among groups without a GroupItemCount [I]"),
    SMeasured("lists.value_compare_over_all_items", True, False, "one running scene: the options tab bar", "2026-11-17",
              "what the ValueCompare component gives each item (its code)", BUILD_30),
    SMeasured("lists.first_entry_selected", True, False, "the running game: 21 of 21 tab lists; one scene's child objects",
              "2026-11-24", "the list's data source and the TabElement code (what opens selected)"),
)  # fmt: skip
