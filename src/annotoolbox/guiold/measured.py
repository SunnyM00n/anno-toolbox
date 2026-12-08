"""The 2070 interface's measured values: each number or rule that was read off a screenshot of the game, with where
from and the question that would replace it. None of them is proof.

``value(ident)`` is what the code reads; ``without(...)`` switches records to their neutral for an ablation run (all of
them without arguments). A record leaves ``ENTRIES`` once a file or the program answers its question.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..infra.measuredrecord import CRegistry, SMeasuredRecord
from ..uicore.linebreak import SBreakRules

BUILD = "v3.00.8051"  # the version the captures' main menu writes
# [I] how 2070 breaks and cuts a line: taken over from the rules measured on 117, not read for 2070
BREAK_RULES = SBreakRules(
    ellipsis="...", does_split_long_words=True, has_trailing_blank_room=False, has_leading_blank_room=True,
    does_clip_report_plane=True, does_keep_whole_lines=True, is_first_line_font_height=True,
    does_picture_count_whole=True,
)  # fmt: skip


@dataclass(frozen=True)
class SMeasured(SMeasuredRecord):
    """``source`` names capture entries; a run without the measured values assumes nothing (``neutral``)."""

    build: str = BUILD


ENTRIES: tuple[SMeasured, ...] = (
    SMeasured("start_at_exit_scale", True, False, "home", "2026-12-06",
              "whether a widget starts at the scale its MouseExit script sets, and who sets it on show"),
    SMeasured("missing_text_is_empty", True, False, "hud", "2026-12-06",
              "what the text lookup draws for an id the texts lack"),
    SMeasured("gradient_stays_inherited", True, False, "production", "2026-12-06",
              "whether an element that sets color keeps the inherited gradient-color"),
    SMeasured("list_marker_place", True, False, "campaign_quest_update", "2026-12-08",
              "where the text engine places a list marker; neutral: no marker"),
    SMeasured("block_picture_keeps_size", True, False, "campaign_quest_update", "2026-12-08",
              "how the text engine sizes an autosize icon that is a block"),
    SMeasured("goods_panel_left", 175, None, "hud", "2026-12-06",
              "where the info bar's goods panel starts while the resource strip is closed"),
    SMeasured("building_need_tint", 0xDCE808, 0xFFFFFF, "tycoons1_house_needs, techs2_house_needs", "2026-12-08",
              "the colour the residence menu gives a met building need"),
    SMeasured("open_need_tint", 0x546B87, 0xFFFFFF, "tycoons1_house, techs2_house", "2026-12-08",
              "the colour the residence menu gives the part of a need that is not met"),
    SMeasured("need_bar_yellow_below_quota", True, False, "tycoons1_house, techs3_house_upgrade", "2026-12-08",
              "how the game computes a need's state, which picks the green, yellow or red bar"),
    SMeasured("house_without_build_material", True, False, "tycoons1_house", "2026-12-08",
              "what makes the residence menu show or hide BUILDMATERIAL"),
    SMeasured("monument_always_affordable", True, False, "buildmenu_tab0", "2026-12-07",
              "which costs the build menu checks for a monument"),
    SMeasured("kontor_taken", True, False, "buildmenu_tab0", "2026-12-06",
              "the limit that greys the harbour warehouse on an island the player holds"),
    SMeasured("unnamed_group_without_bar", True, False, "buildmenu_tab5", "2026-12-07",
              "what the build menu does with the name bar of a group without a name"),
    SMeasured("hud_greying", True, False, "hud", "2026-12-06",
              "when the minimap and the menu bar grey their buttons (offline, no ship, no other player)"),
    SMeasured("unusable_ability_greyed", True, False, "production", "2026-12-06",
              "what the production menu writes to its ability buttons"),
    SMeasured("pause_sign_only_stopped", True, False, "production", "2026-12-06",
              "what the stop button shows while the production runs"),
    SMeasured("producer_strip_card", True, False, "production", "2026-12-06",
              "which card the info strip shows for a building that makes goods; neutral: the stored first card"),
    SMeasured("covering_ring_action_sign", True, False, "ecos_hospital, ecos_special", "2026-12-07",
              "which sign the ring of a covering building holds"),
    SMeasured("launcher_button_looks", True, False, "missile_launcher, missile_launcher_building", "2026-12-08",
              "which state the launcher's three buttons take in each stage"),
    SMeasured("offline_elections_greyed", True, False, "home", "2026-12-04",
              "what the home page writes to the council and senate rows while offline"),
)  # fmt: skip
g_registry = CRegistry(ENTRIES)
value, known, without, reset = g_registry.value, g_registry.known, g_registry.without, g_registry.reset
