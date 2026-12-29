"""The recipe engine: a widget file made from a declarative record, with the minimum the engine needs.

A recipe (``SRecipe``) is data: ordered steps (``SStep``) that make a root, instances, components, custom properties
and bindings on a new widget file, each with an evidence tag and a reason. ``build`` runs it; ``problems`` lists what is
wrong with a record before it runs. No Qt. The steps and ends: docs/apps/ui-editor.md, "Recipes".
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import cast

from ..formats import phoenix, phoenixedit, phoenixwrite

READ, CARRIED, INFERRED = (
    "read",
    "carried",
    "inferred",
)  # the tags: read from the game, carried by N of M files, inferred
TAGS = (READ, CARRIED, INFERRED)
OPS = ("root", "instance", "component", "property", "bind", "finish")
ASSIGN = "assign"  # the bind operator that is the plain copy


@dataclass(frozen=True)
class SStep:
    """One step of a recipe. ``what`` holds the op's own fields (``op`` is not in it); ``tag`` and ``reason`` say how
    well the step is known and why it is there. ``when_versions``: the step runs only when the install knows all of
    these type hashes (an install without a shipped user cannot write them)."""

    op: str
    what: Mapping[str, object]
    tag: str
    reason: str
    when_versions: tuple[str, ...] = ()


@dataclass(frozen=True)
class SRecipe:
    """A recipe: the widget's ``name`` (its guid key and its file's salt), what it is for, the parameters a caller
    gives (``params``: a picture's asset GUID, say), and its steps in the order they run."""

    name: str
    title: str
    params: tuple[str, ...]
    steps: tuple[SStep, ...]
    guid_prefix: str = "own-widgets"
    what: str = ""  # what the widget gives a scene, in a line


@dataclass
class _SRun:
    schema: dict
    versions: dict
    params: Mapping[str, str]
    guid_of: Callable[[str], str]
    recipe: SRecipe
    root: dict | None = None
    file: phoenixedit.CWidgetFile | None = None
    instances: dict[str, dict] = field(default_factory=dict)


def from_dict(data: Mapping) -> SRecipe:
    """A recipe from its JSON record."""
    steps = tuple(
        SStep(
            step["op"],
            {key: value for key, value in step.items() if key not in ("op", "tag", "reason", "when_versions")},
            step.get("tag", ""),
            step.get("reason", ""),
            tuple(step.get("when_versions", ())),
        )
        for step in data["steps"]
    )
    return SRecipe(data["name"], data.get("title", data["name"]), tuple(data.get("params", ())), steps,
                   data.get("guid_prefix", "own-widgets"), data.get("what", ""))  # fmt: skip


def to_dict(recipe: SRecipe) -> dict:
    """The JSON record of a recipe (``from_dict`` reads it back)."""
    steps = []
    for step in recipe.steps:
        record = {"op": step.op, **step.what, "tag": step.tag, "reason": step.reason}
        if step.when_versions:
            record["when_versions"] = list(step.when_versions)
        steps.append(record)
    return {"name": recipe.name, "title": recipe.title, "what": recipe.what, "guid_prefix": recipe.guid_prefix,
            "params": list(recipe.params), "steps": steps}  # fmt: skip


def load_all(text: str) -> dict[str, SRecipe]:
    """The recipes of a JSON file (``{"recipes": [...]}``) by name."""
    return {recipe.name: recipe for recipe in (from_dict(item) for item in json.loads(text)["recipes"])}


def problems(recipe: SRecipe) -> list[str]:
    """What is wrong with a recipe before it runs: an unknown op or tag, a step with no reason, a name used twice, an
    instance that a bind names before it exists, a parameter that is not declared, no finish step."""
    found, instances, properties = [], set(), set()
    for number, step in enumerate(recipe.steps, 1):
        where = f"{recipe.name} step {number} ({step.op})"
        if step.op not in OPS:
            found.append(f"{where}: unknown op")
            continue
        if step.tag not in TAGS:
            found.append(f"{where}: tag {step.tag!r} is none of {', '.join(TAGS)}")
        if not step.reason.strip():
            found.append(f"{where}: no reason")
        found += _step_problems(where, step, recipe, instances, properties)
    if not recipe.steps or recipe.steps[-1].op != "finish":
        found.append(f"{recipe.name}: the last step is not finish")
    return found


def _step_problems(where: str, step: SStep, recipe: SRecipe, instances: set, properties: set) -> list[str]:
    found = []
    if step.op == "instance":
        name = str(step.what.get("name", ""))
        if not name or name in instances:
            found.append(f"{where}: instance name {name!r} is empty or used twice")
        instances.add(name)
        image = step.what.get("image")
        if image is not None and image not in recipe.params:
            found.append(f"{where}: parameter {image!r} is not declared")
    elif step.op == "property":
        name = str(step.what.get("name", ""))
        if not name or name in properties:
            found.append(f"{where}: property name {name!r} is empty or used twice")
        properties.add(name)
    elif step.op == "bind":
        for end in _ends(step.what):
            found += [f"{where}: {why}" for why in _end_problems(end, instances, properties)]
    return found


def _ends(what: Mapping[str, object]) -> list[Mapping]:
    """The ends a bind step names: its sources, then its target."""
    sources = cast("Iterable[Mapping]", what.get("sources", ()))
    return [*sources, cast("Mapping", what.get("target", {}))]


def _end_problems(end: Mapping, instances: set, properties: set) -> list[str]:
    if "own" in end:
        return [] if end["own"] in properties else [f"property {end['own']!r} is not made before"]
    if "const" in end:
        return []
    if "path" not in end:
        return ["an end names no property, constant or path"]
    named = end.get("instance")
    return [f"instance {named!r} is not made before"] if named is not None and named not in instances else []


def build_root(recipe: SRecipe, schema: dict, versions: dict, params: Mapping[str, str],
               guid_of: Callable[[str], str]) -> dict:  # fmt: skip
    """The widget file's root, made by running the recipe's steps. ``guid_of(key)`` gives the stable GUID of a key
    (``<prefix>/<name>`` for the root, ``<prefix>/<name>/<instance>`` for an instance)."""
    missing = [name for name in recipe.params if name not in params]
    if missing:
        raise ValueError(f"{recipe.name}: parameters not given: {', '.join(missing)}")
    run = _SRun(schema, versions, params, guid_of, recipe)
    for step in recipe.steps:
        if all(known in versions for known in step.when_versions):
            _RUNNERS[step.op](run, step.what)
    assert run.root is not None
    return run.root


def build(recipe: SRecipe, schema: dict, versions: dict, params: Mapping[str, str],
          guid_of: Callable[[str], str]) -> bytes:  # fmt: skip
    """The bytes of the widget file the recipe describes."""
    return phoenixwrite.write_file(schema, "WI", build_root(recipe, schema, versions, params, guid_of), versions)


def _root(run: _SRun, what: Mapping) -> None:
    key = f"{run.recipe.guid_prefix}/{run.recipe.name}"
    guid = uuid.UUID(run.guid_of(key)).bytes_le
    run.root = phoenixedit.new_object(
        run.schema, phoenixedit.WIDGET_TEMPLATE, guid=guid, is_root=True, versions=run.versions
    )
    if what.get("guid"):
        phoenixedit.set_raw(run.root, "WidgetType", phoenix.ref_bytes(what["type_hash"], what["guid"]))
    run.file = phoenixedit.CWidgetFile(run.schema, run.root, run.versions)


def _value(value):
    return tuple(value) if isinstance(value, list) else value


def _instance(run: _SRun, what: Mapping) -> None:
    assert run.file is not None
    name = what["name"]
    key = f"{run.recipe.guid_prefix}/{run.recipe.name}/{name}"
    guid = uuid.UUID(run.guid_of(key)).bytes_le
    node = phoenixedit.new_object(run.schema, what["type_hash"], guid=guid, versions=run.versions)
    phoenixedit.set_name(node, name)
    if what.get("image") is not None:
        phoenixedit.set_ref(node, "Image", phoenixedit.IMAGE_ASSET, run.params[what["image"]])
    run.file.add_instance(node)
    run.instances[name] = node
    for field_name, value in what.get("fields", {}).items():
        phoenixedit.set_field(node, field_name, _value(value))


def _component(run: _SRun, what: Mapping) -> None:
    assert run.root is not None
    uid = what["uid"]
    number = phoenixedit.unique_id(uid["base"], *uid["parts"]) if isinstance(uid, dict) else uid
    made = phoenixedit.component(run.schema, what["template"], what["name"], number, run.versions)
    phoenixedit.set_objects(run.root, "Components", [*phoenixedit.objects(run.root, "Components"), made])


def _property(run: _SRun, what: Mapping) -> None:
    assert run.file is not None
    run.file.add_property(what["name"], what["kind"], _value(what.get("default")), what.get("uid"))


def _path_item(item) -> int:
    return phoenixedit.BUILTIN[item] if isinstance(item, str) else item


def _end(run: _SRun, end: Mapping) -> tuple[str, int]:
    assert run.file is not None
    if "own" in end:
        found = run.file.own(end["own"])
        if end.get("field", 1) != 1:
            phoenixedit.set_field(run.file.m_self_containers[found[1]], "PropertyField", end["field"])
        return found
    if "const" in end:
        kind, value = end["const"]
        return run.file.constant(kind, _value(value))
    named = end.get("instance")
    return run.file.end(run.instances[named] if named is not None else None, [_path_item(item) for item in end["path"]],
                        end.get("field", 1))  # fmt: skip


def _bind(run: _SRun, what: Mapping) -> None:
    assert run.file is not None
    sources = [_end(run, end) for end in what["sources"]]
    target = _end(run, what["target"])
    operator = what.get("operator", ASSIGN)
    run.file.bind(sources if len(sources) > 1 else sources[0], target,
                  phoenixedit.ASSIGN if operator == ASSIGN else operator)  # fmt: skip


def _finish(run: _SRun, what: Mapping) -> None:
    assert run.file is not None
    run.file.finish(what["salt"])


_RUNNERS: dict[str, Callable[[_SRun, Mapping], None]] = {
    "root": _root,
    "instance": _instance,
    "component": _component,
    "property": _property,
    "bind": _bind,
    "finish": _finish,
}
