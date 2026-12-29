"""The widget constructor, without Qt: what the start page offers, a new widget file made from a recipe, and the
badges of what the preview does not simulate.

The constructor is the editor on a new document (docs/ui-editor-rework.md, section 1): ``starts`` lists the ways to
begin (a recipe, a screen of another source, an item of ours), ``new_file`` runs a recipe into the bytes and the path of
a new file of the project, ``badges`` names the components of a file whose behaviour the preview does not compute.
``saved_problems`` runs the file rules an extension registered (``features.UI_SAVE_RULES``) over a file about to be saved.
docs/apps/ui-editor.md, "Recipes".
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from ..formats import phoenix, phoenixedit, phoenixfields, phoenixread, phoenixwrite
from . import recipes, saverules
from .components import lookup

RECIPE, CONVERT, ITEM = "recipe", "convert", "item"  # the kinds of start
WEAKEST = {recipes.INFERRED: 0, recipes.CARRIED: 1, recipes.READ: 2}  # the order of the tags, worst first


@dataclass(frozen=True)
class SStart:
    """One way to start on the start page: ``kind``, its ``key`` (a recipe's name), the title and a line on what it
    makes, and for a recipe the weakest tag of its steps (what the person is told it rests on)."""

    kind: str
    key: str
    title: str
    what: str
    tag: str = ""


@dataclass(frozen=True)
class SBadge:
    """A component the preview does not simulate: its name, the first part of its template's GUID, the id of the
    component on its widget and what the preview keeps instead."""

    name: str
    template: str
    uid: int
    why: str


def weakest_tag(recipe: recipes.SRecipe) -> str:
    """The least certain tag among a recipe's steps (inferred before carried before read)."""
    return min((step.tag for step in recipe.steps), key=lambda tag: WEAKEST.get(tag, -1), default=recipes.INFERRED)


def starts(catalogue: Mapping[str, recipes.SRecipe], has_source: bool, has_items: bool) -> list[SStart]:
    """The ways to begin: every recipe by title, then "convert a screen" where a source with screens is registered
    and "a new item of ours" where the catalogue of items is."""
    out = [SStart(RECIPE, name, recipe.title, recipe.what, weakest_tag(recipe))
           for name, recipe in sorted(catalogue.items(), key=lambda pair: pair[1].title.lower())]  # fmt: skip
    if has_source:
        out.append(SStart(CONVERT, "", "", ""))
    if has_items:
        out.append(SStart(ITEM, "", "", ""))
    return out


def file_guid(project_id: str, name: str) -> str:
    """The GUID of the project's new file ``name``: stable per project and name (the editor's own rule)."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{project_id}/ui/{name}"))


def new_file(
    files, recipe: recipes.SRecipe, project_id: str, name: str, params: Mapping[str, str]
) -> tuple[str, bytes]:
    """A new widget file of the project made by ``recipe``: its GUID and its bytes, in the layout versions the game's
    files use. The file and each instance get GUIDs of their own from the project and the name, so two files made from
    one recipe share none."""
    guid = file_guid(project_id, name)
    root_key = f"{recipe.guid_prefix}/{recipe.name}"

    def guid_of(key: str) -> str:
        if key == root_key:
            return guid
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{project_id}/ui/{name}/{key.rsplit('/', 1)[-1]}"))

    return guid, recipes.build(recipe, files.m_schema, files.m_versions, params, guid_of)


def saved_problems(
    rules: Iterable[Callable[[Any, bytes], list[str]]], files, data: bytes, names: saverules.Names | None = None
) -> list[str]:
    """What the registered file rules find wrong with the bytes of a file about to be saved (``files``: the game's),
    then, given ``names`` (the game's name of a data field's id), the baseline rules (``saverules``)."""
    found = [problem for rule in rules for problem in rule(files, data)]
    if names is not None:
        root = phoenixread.load(data, files.m_schema).m_root
        found += [item.text for item in saverules.findings(root, names, files)]
    return found


def node_badges(node: dict) -> list[SBadge]:
    """The components of one widget whose kind keeps a declared default because the running game decides the value
    (``lookup.PENDING``): what the preview does not simulate."""
    found = []
    for component in phoenixedit.objects(node, "Components"):
        template = (phoenixfields.get(component, "ComponentTemplate") or "")[:8]
        if template in lookup.PENDING:
            name = phoenixedit.object_name(component) or template
            uid = int(phoenixfields.get(component, "UniqueId", 0) or 0)
            found.append(SBadge(name, template, uid, lookup.PENDING[template]))
    return found


def badges(root: dict) -> list[SBadge]:
    """``node_badges`` of the root and every instance of a widget file; a file with none has none."""
    return [badge for node in phoenixedit.walk(root) for badge in node_badges(node)]


def complete_versions(schema: dict, root: dict, versions: Mapping[str, str]) -> dict[str, str]:
    """``versions`` with every record the file's objects use that it lacks, from the schema's own GUID: what a writer
    needs to give a file that its game's files do not already cover (as for an empty widget file)."""
    full = phoenix.full_schema(schema)
    found = dict(versions)
    for node in phoenixedit.walk(root):
        for record in [*phoenix.type_chain(full, node["schema_type"], dict(versions)), f"{node['type']:08x}"]:
            found.setdefault(record, full[record]["guid"])
    return found


def written(schema: dict, root: dict, versions: Mapping[str, str]) -> bytes:
    """The bytes of a widget file ``root`` with its versions completed from the schema."""
    return phoenixwrite.write_file(schema, "WI", root, complete_versions(schema, root, versions))
