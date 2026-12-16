"""The scope of an asset's lock: which of our assets would be locked account-wide, and the writers' fix.

At every start 117 registers each asset whose ``Locked/Scope`` is Account or CrossPlatform and records its starting
lock state in the account file. An asset a mod adds should carry the scope Participant, whose lock goes to the save.
``participant_scope`` is the writers' rule (``asset117.build``, ``asset117.clone_asset``); ``scan`` lists the assets
of a text that would still be account-wide, for a lint.
"""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable, Mapping
from dataclasses import dataclass

ACCOUNT_SCOPES = ("Account", "CrossPlatform")
PARTICIPANT = "Participant"  # properties.xml's default for Locked/Scope: the lock goes to the save
SCOPE_PATH = "Locked/Scope"
GUID_TAG = re.compile(rb"<GUID>\s*(\d{1,10})\s*</GUID>")
# The templates whose defaults in 117's templates.xml (build 391198200) set Locked/Scope Account: an asset of one
# of them is account-wide unless it names another scope.
ACCOUNT_TEMPLATES = frozenset(
    {
        "AchievementReward",
        "AchievementSet",
        "LanguagePackProduct",
        "Participant 2ndParty (Rival)",
        "Participant 3rdParty",
        "Participant 3rdParty Emperor",
        "Participant 3rdParty NoTrader NoInteraction NoDiplomacy",
        "Participant 3rdParty Pirate",
        "Participant Campaign Placeholder",
        "Participant Narrative Character (Can Not Own Objects)",
        "Participant3rdPartySectorProject",
        "PlayerLogo",
        "Portrait",
        "ScenarioInformation",
        "Skin",
        "Title",
        "TriggerScenarioBadge",
        "UplayProduct",
    }
)


class CLockScopeError(ValueError):
    """A text that ``scan`` was given is not XML."""


@dataclass(frozen=True)
class SAccountAsset:
    """An asset whose lock would be account-wide: its GUID, template and why (``scope`` is the effective one)."""

    guid: int
    template: str
    scope: str
    reason: str


def participant_scope(template: str, scope: str | None) -> str | None:
    """``Participant`` when an asset of ``template`` with the explicit ``scope`` (None: not set) would be account-wide,
    else None (nothing to change)."""
    if scope in ACCOUNT_SCOPES or (scope is None and template in ACCOUNT_TEMPLATES):
        return PARTICIPANT
    return None


def _effective(asset: ET.Element, base_templates: Mapping[int, str] | None) -> tuple[str, str] | None:
    """(scope, reason) of an asset of ours that is account-wide, else None."""
    template = asset.findtext("Template") or ""
    values = asset.find("Values")
    explicit = (values.findtext(SCOPE_PATH) if values is not None else None) or None
    if explicit is not None:
        return (explicit, "Locked/Scope is set") if explicit in ACCOUNT_SCOPES else None
    if asset.find("BaseAssetGUID") is not None:
        base = (asset.findtext("BaseAssetGUID") or "").strip()
        inherited = base_templates.get(int(base)) if base.isdigit() and base_templates else None
        if inherited in ACCOUNT_TEMPLATES:
            return ("Account", f"inherited from base asset {base}, a {inherited}")
    if template in ACCOUNT_TEMPLATES:
        return ("Account", f"the template {template} defaults to it")
    return None


def scan(
    text: str | bytes,
    is_ours: Callable[[int], bool],
    base_templates: Mapping[int, str] | None = None,
) -> list[SAccountAsset]:
    """The assets of ``text`` (any XML holding ``Asset`` blocks) with a GUID for which ``is_ours`` holds whose lock
    would be account-wide. ``base_templates`` (GUID -> template of the game's assets) lets an asset that names a base
    asset inherit the base's template default; a base it does not know is not followed. ``CLockScopeError`` for text
    that is not XML."""
    data = text.encode("utf-8") if isinstance(text, str) else text
    if not any(is_ours(int(guid)) for guid in set(GUID_TAG.findall(data))):
        return []  # the game's own asset list (100 MB) holds none of ours: not parsed
    found: list[SAccountAsset] = []
    depth = 0  # of Asset in Asset: a quest holds assets, and an outer one is cleared only when it is done
    try:
        for event, element in ET.iterparse(io.BytesIO(data), events=("start", "end")):
            if element.tag != "Asset":
                continue
            if event == "start":
                depth += 1
                continue
            depth -= 1
            guid_text = (element.findtext("Values/Standard/GUID") or "").strip()
            if guid_text.isdigit() and is_ours(int(guid_text)):
                effective = _effective(element, base_templates)
                if effective is not None:
                    found.append(SAccountAsset(int(guid_text), element.findtext("Template") or "", *effective))
            if depth == 0:
                element.clear()
    except ET.ParseError as error:
        raise CLockScopeError(f"not XML: {error}") from error
    return found
