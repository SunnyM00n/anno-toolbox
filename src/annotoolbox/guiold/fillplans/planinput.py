"""What every fill plan reads and the few things two of them do: ``SPlanInput`` (data, state) and number formats.

A plan is a function ``(SPlanInput) -> list[SFill]``; ``registry`` names which dialog each one fills.
"""

from __future__ import annotations

from dataclasses import dataclass

from .. import measured
from ..reference2070 import CReference
from ..values import GAME_RULE, ESource, SFill, measured_fill, placeholder
from ..valuesdata import CGameData
from ..valuesstate import SGameState

PAUSE_SIGN = 2600100  # the icon the dialogs store on their stop button
# [R] the least share of the maximum -> the text that holds the hit points' font colour tag
HIT_POINT_TAGS = ((0.5, 1810002), (0.1, 1810006), (0.0, 1810000))


@dataclass(frozen=True)
class SPlanInput:
    """The game's data and state, the language and, where the caller wants the measured state at rest, the sheet."""

    data: CGameData
    state: SGameState
    language: str = "ger"
    reference: CReference | None = None

    def number(self, value: int, is_signed: bool = False) -> str:
        """A whole number as the game groups it: thousands by "." in German, "," elsewhere [I]."""
        grouped = f"{value:+,}" if is_signed else f"{value:,}"
        return grouped.replace(",", ".") if self.language == "ger" else grouped

    def from_state(self, window: str, value: object, text: str | None = None, note: str = "") -> SFill:
        """The window's text from a state value; a placeholder when the state does not know it."""
        if value is None:
            return placeholder(window, "TEXT", note or "no state gives it")
        return SFill(window, "TEXT", str(value) if text is None else text, self.state.source, note=note)

    def data_text(self, window: str, ident: int, note: str = "") -> SFill:
        return SFill(window, "TEXTGUID", ident, ESource.GAME_DATA, note=note)

    def hit_points(self, points: int, most: int) -> str:
        """The strips' hit points as written: both numbers in the colour of their share of the maximum [R]."""
        share = points / most if most else 0.0
        tag = self.data.text(next(ident for least, ident in HIT_POINT_TAGS if share >= least))
        texts = [self.number(points), self.number(most)]
        if tag.startswith("<font"):
            texts = [f"{tag}{text}</font>" for text in texts]
        return "/".join(texts)

    def pause_sign(self, window: str) -> SFill:
        """The stop button draws its pause sign only while production is stopped [M]: a screenshot of a running building
        shows the ring and the efficiency alone."""
        if self.state.is_paused is None:
            return placeholder(window, "ICONGUID", "whether production is stopped")
        is_signed = self.state.is_paused or not measured.value("pause_sign_only_stopped")
        sign = PAUSE_SIGN if is_signed else -1
        source = self.state.source_of("is_paused")
        return measured_fill(window, "ICONGUID", sign, source, "pause_sign_only_stopped", "shows while stopped")

    def object_head(self, guid: int, button: str) -> list[SFill]:
        """The head every object menu has: the building's name, its icon on ``button`` and its category."""
        category = self.data.category_text(guid)
        return [
            self.data_text("NAME", guid, "the building's name"),
            SFill(button, "ICONGUID", guid, ESource.GAME_DATA, GAME_RULE, "the building's icon"),
            placeholder("CATEGORY", "TEXT", "[ASSET_CATEGORY_NAME]: the asset has no named category")
            if category is None
            else self.data_text("CATEGORY", category, "[ASSET_CATEGORY_NAME]: the asset's category group names it [I]"),
        ]
