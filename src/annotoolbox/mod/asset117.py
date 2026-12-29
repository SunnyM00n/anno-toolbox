"""117 assets written by us: from the ground up (a template plus the values we mean) or cloned from a vanilla one.

117's ``templates.xml`` holds each template's defaults, and a vanilla asset lists only what differs from them.
Writing ours the same way leaves nothing of a donor behind; :func:`donor_profile` lists the fields the vanilla
assets of a template set, :func:`gaps` names those a generated asset leaves to the defaults, :func:`clone_asset` is
the full copy with fields rewritten (systems.md, "Written from the ground up").
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from ..suite.apps import features
from . import lockscope

Value = str | ET.Element | None


def set_value(values: ET.Element, path: str, value: Value) -> None:
    """Put ``value`` at the ``Values``-relative ``path``: a string sets the leaf's text (the path is created
    when missing), an ``Element`` replaces the subtree at the path (its own tag names it), ``None`` removes it."""
    parts = path.split("/")
    node = values
    for tag in parts[:-1]:
        child = node.find(tag)
        node = child if child is not None else ET.SubElement(node, tag)
    leaf = node.find(parts[-1])
    if value is None or isinstance(value, ET.Element):
        if leaf is not None:
            node.remove(leaf)
        if value is not None:
            node.append(value)
    else:
        (leaf if leaf is not None else ET.SubElement(node, parts[-1])).text = value


def build(template: str, values: dict[str, Value]) -> str:
    """An ``<Asset>`` of ``template`` with ``values`` at their ``Values``-relative paths (:func:`set_value`;
    ``None`` is left out). An asset that would be locked account-wide gets the scope Participant (``lockscope``)."""
    asset = ET.Element("Asset")
    ET.SubElement(asset, "Template").text = template
    root = ET.SubElement(asset, "Values")
    scope = values.get(lockscope.SCOPE_PATH)
    scope = lockscope.participant_scope(template, scope if isinstance(scope, str) else None)
    for path, value in {**values, **({lockscope.SCOPE_PATH: scope} if scope else {})}.items():
        if value is not None:
            set_value(root, path, value)
    return ET.tostring(asset, encoding="unicode")


def clone_asset(asset_xml: str, overrides: dict[str, Value]) -> str:
    """A copy of a vanilla asset with ``overrides`` at their ``Values``-relative paths (:func:`set_value`); an asset
    that would be locked account-wide gets the scope Participant (``lockscope``)."""
    asset = ET.fromstring(asset_xml)
    values = asset.find("Values")
    if values is None:
        raise ValueError("asset without Values")
    for path, value in overrides.items():
        set_value(values, path, value)
    if lockscope.SCOPE_PATH not in overrides:
        scope = lockscope.participant_scope(
            asset.findtext("Template") or "", values.findtext(lockscope.SCOPE_PATH) or None
        )
        if scope:
            set_value(values, lockscope.SCOPE_PATH, scope)
    return ET.tostring(asset, encoding="unicode")


def _leaf_paths(node: ET.Element, prefix: str = ""):
    kids = list(node)
    if not kids:
        yield prefix
    for child in kids:
        yield from _leaf_paths(child, f"{prefix}/{child.tag}" if prefix else child.tag)


def donor_profile(assets_xml: str, template: str) -> tuple[int, dict[str, int]]:
    """How many vanilla assets of ``template`` there are, and how many of them set each field (a list
    counts as the path down to its ``Item``s, so the items' own fields do not split it up)."""
    blocks = re.findall(rf"<Asset>\s*<Template>{re.escape(template)}</Template>.*?</Asset>", assets_xml, re.S)
    counts: dict[str, int] = {}
    for block in blocks:
        values = ET.fromstring(block).find("Values")
        seen = {path.split("/Item")[0] for path in _leaf_paths(values)} if values is not None else set()
        for path in seen:
            counts[path] = counts.get(path, 0) + 1
    return len(blocks), counts


IDENTITY = ("Standard", "Text/OasisId")  # what makes an asset itself, never shared


def _fields(node: ET.Element, prefix: str = ""):
    """(path, value) per field: a leaf's text, or a whole list (an element holding ``Item``s)."""
    for child in node:
        path = f"{prefix}/{child.tag}" if prefix else child.tag
        if len(child) and all(k.tag == "Item" for k in child):
            yield path, child
        elif len(child):
            yield from _fields(child, path)
        else:
            yield path, child.text or ""


_ASSET_TAG = re.compile(r"<(/?)Asset>")


def _top_level_assets(assets_xml: str, template: str) -> list[str]:
    """The text of each top-level ``<Asset>`` of ``template``; an asset nested in another (a participant's own
    sub-asset) is part of the outer one, not an asset of its own."""
    found, depth, start = [], 0, 0
    head = re.compile(rf"<Asset>\s*<Template>{re.escape(template)}</Template>")
    for tag in _ASSET_TAG.finditer(assets_xml):
        if tag.group(1):
            depth -= 1
            if depth == 0 and head.match(assets_xml, start):
                found.append(assets_xml[start : tag.end()])
        else:
            if depth == 0:
                start = tag.start()
            depth += 1
    return found


def consensus(assets_xml: str, template: str, names: str = "") -> dict[str, Value]:
    """The fields every vanilla asset of ``template`` (whose name matches the ``names`` pattern) sets to
    the same value: the engine wiring a template's assets share in practice, which its defaults in
    ``templates.xml`` leave out. Unlike a copied donor, nothing of one asset in particular."""
    shared: dict[str, tuple[str, Value]] | None = None
    for block in _top_level_assets(assets_xml, template):
        values = ET.fromstring(block).find("Values")
        if values is None:
            continue
        if names and not re.search(names, values.findtext("Standard/Name") or ""):
            continue
        mine = {}
        for path, value in _fields(values):
            if not path.startswith(IDENTITY):
                mine[path] = (ET.tostring(value, encoding="unicode") if isinstance(value, ET.Element) else value, value)
        shared = (
            mine
            if shared is None
            else {
                field_path: shared_value
                for field_path, shared_value in shared.items()
                if field_path in mine and mine[field_path][0] == shared_value[0]
            }
        )
    return {field_path: value for field_path, (_, value) in (shared or {}).items()}


def compose(base: dict[str, Value], ours: dict[str, Value]) -> dict[str, Value]:
    """``ours`` over ``base``: a value replaces whatever ``base`` has at or below its path (and a list
    above it), and ``None`` removes path and all below, so a whole component can be switched off."""
    out = dict(base)
    for path, value in ours.items():
        for existing_path in list(out):
            under = existing_path == path or existing_path.startswith(path + "/")
            # a list above a value we set would hold it twice; an empty component above is its parent
            if under or (
                value is not None
                and path.startswith(existing_path + "/")
                and isinstance(out[existing_path], ET.Element)
            ):
                del out[existing_path]
        if value is not None:
            out[path] = value
    return out


def template_paths(templates_xml: str, template: str) -> set[str]:
    """The fields ``template``'s own defaults set in ``templates.xml`` (lists down to their ``Item``s)."""
    match = re.search(rf"<Name>{re.escape(template)}</Name>\s*<Properties>.*?</Properties>", templates_xml, re.S)
    if not match:
        return set()
    props = ET.fromstring(match.group(0)[match.group(0).index("<Properties>") :])
    return {path.split("/Item")[0] for path in _leaf_paths(props)}


def gaps(
    values: dict[str, Value],
    profile: tuple[int, dict[str, int]],
    share: float = 1.0,
    defaults: set[str] = frozenset(),
) -> list[str]:
    """The fields at least ``share`` of the donors set that neither ``values`` nor the template's
    ``defaults`` (:func:`template_paths`) give: a field counts as covered when something sits at it,
    above it, or below it."""
    total, counts = profile
    given = [value_path for value_path, value in values.items() if value is not None] + list(defaults)

    def covered(path: str) -> bool:
        return any(
            given_path == path or path.startswith(given_path + "/") or given_path.startswith(path + "/")
            for given_path in given
        )

    return sorted(
        value_path
        for value_path, count in counts.items()
        if total and count / total >= share and not covered(value_path)
    )


CULTURE = "2070"  # stands where 117 names its culture: "Production Food Roman Porridge"
FACTIONS = (
    "Ecos",
    "Tycoons",
    "Techs",
)  # the one definition: the public editions read it, mod/enumshim/region shares it


def words(identifier: str) -> str:
    """A 2070 identifier as 117 writes a name: ``food_supply_factory`` -> ``Food Supply Factory``,
    ``TVDinner`` -> ``TV Dinner``. Lower case and underscores give the identifier back."""
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", identifier.replace("_", " "))
    return " ".join(word[:1].upper() + word[1:] for word in spaced.split())


def culture(faction: str | None = None) -> str:
    """``2070`` or ``2070 Tycoons``: our assets' culture word, the faction where the asset has one."""
    return f"{CULTURE} {faction}" if faction in FACTIONS else CULTURE


def name(kind: str, faction: str | None = None, *subject: str) -> str:
    """An asset name in 117's order, kind first: ``name("Production", "Tycoons", "Food Supply Factory")``
    -> ``Production 2070 Tycoons Food Supply Factory`` (docs/systems.md, "Naming")."""
    return " ".join(part for part in (kind, culture(faction), *subject) if part)


def ground_up(source, template: str, names: str, *layers: dict, donor: str | None = None) -> str:
    """A 117 asset from the ground up: a base of values, then each layer over the last. The base is what the extension
    ``features.ASSET_BASE`` gives for ``template`` and ``names`` (less the paths it names; ``donor`` is the template
    whose set serves, for one no vanilla asset uses); without that extension the layers are the whole asset
    (systems.md, "Written from the ground up")."""
    base = features.extension(features.ASSET_BASE, "contracts")
    if base is None and features.failure():  # a package that did not load is no edition without the base: stop
        raise RuntimeError(
            f"the contract base of ground-up assets is missing, the extensions did not load: {features.failure()}"
        )
    values = compose(base.values(source, donor or template, names), dict.fromkeys(base.left_out)) if base else {}
    for layer in layers:
        values = compose(values, layer)
    first = [value_path for value_path in values if value_path.startswith(IDENTITY)]
    return build(
        template,
        {
            value_path: values[value_path]
            for value_path in first + [value_path for value_path in values if value_path not in first]
        },
    )


def identity(guid: int, name: str, icon: str | None = None) -> dict[str, Value]:
    return {
        "Standard/GUID": str(guid),
        "Standard/Name": name,
        "Standard/IconFilename": icon,
        "Text/OasisId": str(guid),
        "Locked/DefaultLockedState": "0",
    }


STILL_SPEED = "0.01"  # a still unit holds its place (the library moves a funnel); 117 wants a speed above nothing


def still_unit_values(guid: int, name: str, model: str, own: dict) -> dict[str, Value]:
    """A ``NavalUnit`` layer for ``ground_up`` that holds its place, carries nothing and costs nothing: a special
    action's still object, a wreck half, an Ark's look unit; ``own`` goes over it."""
    variations = ET.Element("Variations")
    ET.SubElement(ET.SubElement(variations, "Item"), "Filename").text = model
    return {
        **identity(guid, name),
        "Unit/UnitUniqueType": None,
        "Object/Variations": variations,
        "Mesh/MeshPlacement": "OnWater",
        "Movement/BaseSpeed": STILL_SPEED,
        "ItemContainer/SlotCount": "0",
        "Cost/Costs": None,
        "Maintenance/Maintenances": None,
        "Health/SelfHealPerHealTick": None,
        "SoundEmitterCommandBarks": None,
        **own,
    }
