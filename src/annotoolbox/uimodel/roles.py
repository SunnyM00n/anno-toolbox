"""The element vocabulary of the UI tools: 117's kind names as roles.

A source maps its own classes to a role (the mapping tables of ``ui/patternkinds*`` do so for 1800, 2070 and 2205);
``role_of`` reads a kind name written in a file. ``ERole.OTHER`` is what no rule sorts.
"""

from __future__ import annotations

from enum import StrEnum


class ERole(StrEnum):
    """What an element is for, by 117's kind names (docs/ui/117/element-patterns.md)."""

    BUTTON_DRAGGABLE = "button_draggable"
    BUTTON_CORE = "button_core"
    SCROLL_LIST = "scroll_list"
    RADIAL_LIST = "radial_list"
    FOCUS_LIST = "focus_list"
    SCROLL_PANEL = "scroll_panel"
    SCROLL_BAR = "scroll_bar"
    SLIDER = "slider"
    TEXT_FIELD = "text_field"
    CHECKBOX = "checkbox"
    COMBO_BOX = "combo_box"
    PORTRAIT = "portrait"
    TOOLTIP = "tooltip"
    STATE_LOADER = "state_loader"
    DYNAMIC_WIDGET = "dynamic_widget"
    BUTTON_TEXT = "button_text"
    BUTTON_ICON = "button_icon"
    TAB = "tab"
    VIDEO_OVER_UI = "video_over_ui"
    POPUP = "popup"
    NOTIFICATION = "notification"
    PROGRESS_BAR = "progress_bar"
    GRADIENT_BAR = "gradient_bar"
    TITLE_BAR = "title_bar"
    LIST_ENTRY = "list_entry"
    MENU_ENTRY = "menu_entry"
    BUTTON_BACKGROUND = "button_background"
    SOUND_HOOK = "sound_hook"
    SCENE_ROOT = "scene_root"
    FRAME_PANEL = "frame_panel"
    ANIMATION_DISPATCHER = "animation_dispatcher"
    SHADOW = "shadow"
    LAYOUT_GROUP = "layout_group"
    PLAIN_IMAGE = "plain_image"
    OTHER = "other"


def role_of(kind: str) -> ERole:
    """The role of a kind name; ``ERole.OTHER`` for a name that is none."""
    try:
        return ERole(kind)
    except ValueError:
        return ERole.OTHER
