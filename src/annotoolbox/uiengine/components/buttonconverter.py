"""The two ``ButtonConverter`` components: a button code (``ButtonID``) turned into a button type for the prompt
pictures, of the mouse's enum in the first and the gamepad's in the second. There is no table: the code already holds
an enum value and the game casts it, checked (docs/ui/117/coverage.md row 46). Start at ``KINDS``.
"""

from __future__ import annotations

from .core import SComponentKind, SComponentView

MOUSE_GUID, GAMEPAD_GUID = "1f9aa166", "b99a6bd0"
MOUSE_BUTTON_ID, MOUSE_BUTTON_TYPE = 0x74FEDC23, 0x7D5E35EB
GAMEPAD_BUTTON_ID, GAMEPAD_BUTTON_TYPE = 0x78EA4B5C, 0x742DD0E3
# halo.MouseButtonType, 12 values, Invalid first (docs/formats/enums-117.md)
MOUSE_INVALID = 0x58B7D505
MOUSE_BUTTONS = frozenset((
    MOUSE_INVALID, 0x5A6779D3, 0x5664CD02, 0x5489A46B, 0x50DCE0B3, 0x54A2DCA2,
    0x54E38591, 0x5AE581AC, 0x54B2E2A7, 0x579985C2, 0x5E4CE4D8, 0x590FB6F6,
))  # fmt: skip
# halo.GamepadButtonType, 41 values, Invalid first (docs/formats/enums-117.md)
GAMEPAD_INVALID = 0x56B4C5ED
GAMEPAD_BUTTONS = frozenset((
    GAMEPAD_INVALID, 0x58743AC7, 0x50C3E6CB, 0x54334BCB, 0x5779B979, 0x5CBF6AB3, 0x54BA15C7, 0x572E844C, 0x5552053E,
    0x5BFE518D, 0x54C3CB51, 0x5B57A7FC, 0x5C0CD6F6, 0x5D92F325, 0x5CF05D00, 0x5780D67C, 0x5C5608FC, 0x579E1E02,
    0x516D5CB9, 0x5A70D319, 0x5A7F8D31, 0x5DC2E671, 0x50B45F74, 0x5941579D, 0x59EDA874, 0x5A0C7D18, 0x535F77F2,
    0x5B919659, 0x577239A2, 0x5604CCE3, 0x5DAACC04, 0x57F872F6, 0x5DC651A4, 0x51758527, 0x5373CF86, 0x511A7EEA,
    0x5AB117C3, 0x5F190102, 0x595EB80B, 0x5A7A0938, 0x5E4EC6BF,
))  # fmt: skip


def button_type(code, buttons: frozenset[int], invalid: int) -> int:
    """The enum value a button code is: itself where it is one of ``buttons``, else ``invalid`` (0 is none)."""
    return int(code) if isinstance(code, int) and not isinstance(code, bool) and code in buttons else invalid


def mouse_type(view: SComponentView) -> int:
    return button_type(view.held(MOUSE_BUTTON_ID), MOUSE_BUTTONS, MOUSE_INVALID)


def gamepad_type(view: SComponentView) -> int:
    return button_type(view.held(GAMEPAD_BUTTON_ID), GAMEPAD_BUTTONS, GAMEPAD_INVALID)


KINDS = (
    SComponentKind(MOUSE_GUID, {MOUSE_BUTTON_TYPE: mouse_type}),
    SComponentKind(GAMEPAD_GUID, {GAMEPAD_BUTTON_TYPE: gamepad_type}),
)
