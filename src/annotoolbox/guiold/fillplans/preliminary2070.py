"""The preliminary windows: dialogs no screenshot shows, which the engine draws from their files and the game's data
(docs/ui/old-gui-engine.md, "Preliminary windows"). A screenshot only checks them later; none of this is proof.

``PRELIMINARY`` says per dialog how far the preview gets and the states to draw it in; ``BLOCKED`` what draws nothing.
"""

from __future__ import annotations

from dataclasses import dataclass

DRAWN, PARTLY = "drawn", "partly"
# [F] a product's icon GUID the campaign's traders offer, and the Techs' academy
PRODUCT, ACADEMY = 2500001, 10078


@dataclass(frozen=True)
class SPreliminary:
    result: str  # DRAWN or PARTLY
    note: str  # what the preview shows, or what is still missing
    states: tuple[dict, ...] = ({},)  # state-file objects (``valuesstate``): data and enum names, no invented value


def _stored(note: str = "as the file stores it") -> SPreliminary:
    return SPreliminary(DRAWN, note)


_HOLDS = [[PRODUCT, 0, 0]]
_LISTS = "the lists' rows come from the program"

PRELIMINARY: dict[str, SPreliminary] = {
    # of a game
    "endgame_screen": SPreliminary(
        DRAWN, "headline and button; no movie; the career cards' choice is unread",
        ({"menu_tab": "WON"}, {"menu_tab": "LOST"}),
    ),
    "ingame_timer": SPreliminary(PARTLY, "one timer; its time and name come from the mission"),
    "popup_passive_trade_modifier": SPreliminary(
        PARTLY, "slider and ware; the values come from the game",
        tuple({"menu_tab": kind, "holds": _HOLDS} for kind in ("AMOUNT", "PRICE", "LIMIT")),
    ),
    "popup_traderoute_ware_modifier": SPreliminary(
        PARTLY, "slider and ware; the amount comes from the game", ({"holds": _HOLDS},)
    ),
    "popup_wares_view": SPreliminary(PARTLY, "frame and empty slots (the warehouse's templates); the goods are filled"),
    "main_menu_game_settings": SPreliminary(PARTLY, "tabs and buttons; the parties and settings rows are filled"),
    "objectmenu_academy": SPreliminary(PARTLY, "the shared head; the research list is filled", ({"selected": ACADEMY},)),
    "objectmenu_ruin": SPreliminary(
        PARTLY, "no asset is known to open it, and the language packs lack its texts [I: never shown]"
    ),
    "save_dialog": SPreliminary(PARTLY, "bar and icon; the language packs lack its texts"),
    "ingame_menu_overlay": _stored(),
    "blur_panel": SPreliminary(PARTLY, "the shadows and scan lines; the engine has no blur of the picture behind"),
    # online, account and platform
    "offline_message": _stored(),
    "uplay_notification": SPreliminary(PARTLY, "one of three panels; its words are filled", ({"menu_tab": "OFFLINE"},)),
    "main_menu_lobby": SPreliminary(PARTLY, f"{_LISTS}; two buttons share one place"),
    "lobby_creation_dialog": _stored(),
    "invitation_popup": SPreliminary(PARTLY, "[PLAYER_NAME] stands for the inviting player"),
    "reconnect_dialog": SPreliminary(PARTLY, "[CONTEXT_STRING] stands for the account"),
    "main_menu_conquest": SPreliminary(PARTLY, "the buttons; the map and its missions are filled"),
    "conquest_mission_note": _stored(),
    "main_menu_missing_reputation": SPreliminary(PARTLY, _LISTS),
    "main_menu_03_login": _stored(),
    "main_menu_03_key_activation": SPreliminary(PARTLY, "[CONTEXT_STRING] stands for the account"),
    "first_login_dialog": SPreliminary(PARTLY, "the portraits are filled"),
    "addon_info": _stored("the code page"),
    "addon_flyer": SPreliminary(PARTLY, "picture and text; the price and some captions keep the file's sample words"),
    "facebook_login": _stored(),
    "twitter_login": _stored(),
    "ingame_survey": _stored(),
    # development and test windows the game does not offer a player
    "gamescom_menu": _stored(),
    "debug_popup": _stored(),
    "bug_reporter": _stored(),
    "network_monitor": _stored(),
    "text_inspector": _stored(),
    "scripting_console": _stored(),
    "debug_info_output": _stored(),
    "showcase_cardlayout": _stored(),
    "portrait_showcase": _stored(),
    "frame": _stored(),
    "frame2": _stored(),
}  # fmt: skip

BLOCKED: dict[str, str] = {
    "ingame_chat": "every line is hidden until the program writes a message",
    "cheat_panel": "its tabs and pages are made by the program",
    "intro": "a movie alone; the preview plays none",
    "conquest_session_end_screen": "its box keeps the stored 100 x 50 in the preview: that sizing rule is missing",
}
