"""What the code of a UI movie says about its screens: the data it asks for, the calls it makes, the events it hears.

``analyse(abc)`` reads every method body of one byte code file (``feuabcread.read``) and sorts what it finds by the
class the method belongs to: ``ExternalInterface.call`` targets and method names, the names the movie offers the game
(``addCallback``), ``addEventListener`` pairs, frame-label jumps, the component parameters a ``__setProp_`` method
sets, and, in a generated ``...FrameBase``, the field names ``GetData`` brings and their setters.
``registry(abc)`` reads the screen table of the game's menu controller: movie file, screen classes, layout.
The runtime these belong to: docs/formats/anno2205-fire-runtime.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import feuabcops as ops
from . import feuabcsim
from .feuabcread import SAbc
from .feuread import CFeuError

EXTERNAL_INTERFACE = "flash.external::ExternalInterface"
FRAME_NAME_TARGETS = ("this.Name", "this.name", "this.m_Name", "this.m_FrameName", "this.FrameName")
MENU_CONTROLLER = "components::MenuController"
_INSPECTOR_KEY = "componentInspectorSetting"
_JUMPS = ("gotoAndStop", "gotoAndPlay")


@dataclass(frozen=True)
class SExternalCall:
    """One ``ExternalInterface.call(target, method, ...)``: the screen's frame name (``this.Name``) or a shared service."""

    method: str  # the class's method it sits in
    target: str  # a literal service name (``Common``) or the expression that gives the frame name
    name: str  # the called method's name; the expression when it is not a literal
    argument_count: int
    arguments: tuple[str, ...]  # the extra arguments as the code reads them


@dataclass(frozen=True)
class SListener:
    method: str
    receiver: str
    event: str  # ``flash.events::MouseEvent.CLICK``, or the literal
    handler: str


@dataclass(frozen=True)
class SDataField:
    """A field of the object ``GetData`` returns, with the setter the generated frame hands it to."""

    name: str
    type_name: str  # the conversion the frame applies: Boolean, int, Number, String, Object, ...
    setter: str


@dataclass(frozen=True)
class SParameters:
    """The component parameters one ``__setProp_`` method gives one instance (``componentInspectorSetting`` left out)."""

    method: str
    instance: str
    values: tuple[tuple[str, str], ...]


@dataclass
class SClassReport:
    name: str
    super_name: str
    external_calls: list[SExternalCall] = field(default_factory=list)
    callbacks: list[str] = field(default_factory=list)  # addCallback names
    listeners: list[SListener] = field(default_factory=list)
    label_jumps: list[tuple[str, str, str]] = field(default_factory=list)  # method, gotoAnd..., label
    parameters: list[SParameters] = field(default_factory=list)
    data_fields: list[SDataField] = field(default_factory=list)
    data_reads: list[str] = field(default_factory=list)  # fields a screen's own UpdateGameData reads off the data
    defaults: list[tuple[str, str]] = field(default_factory=list)  # setter, value: what ``Create`` sets before data


@dataclass(frozen=True)
class SRegistryEntry:
    """One row of the menu controller's table: the movie files, the screen classes made from them, their layouts."""

    files: tuple[str, ...]
    classes: tuple[str, ...]
    layouts: tuple[str, ...]


def class_names(abc: SAbc) -> list[str]:
    return [abc.multiname_text(instance.name) for instance in abc.instances]


def method_owners(abc: SAbc, instructions: dict[int, list[ops.SInstruction]]) -> dict[int, tuple[str, str]]:
    """Method index -> (class, method name); a closure belongs to the method that creates it, a script's to ``script``."""
    owners: dict[int, tuple[str, str]] = {}
    for index, instance in enumerate(abc.instances):
        name = abc.multiname_text(instance.name)
        owners[instance.constructor] = (name, "<init>")
        owners[abc.classes[index].static_initializer] = (name, "<cinit>")
        for trait in (*instance.traits, *abc.classes[index].traits):
            if trait.kind in (1, 2, 3, 5):
                if not 0 <= trait.name < len(abc.multinames):
                    raise CFeuError(f"trait name {trait.name} is not in the constant pool")
                trait_name = abc.multinames[trait.name]
                owners[trait.ref] = (name, abc.string(trait_name.name) if trait_name else "?")
    for script_number, script in enumerate(abc.scripts):
        owners.setdefault(script.initializer, (f"script{script_number}", "<init>"))
    size = -1
    while size != len(owners):  # a closure may be numbered before the method that creates it
        size = len(owners)
        for method in sorted(instructions):
            for instruction in instructions[method]:
                if instruction.name == "newfunction" and method in owners:
                    owners.setdefault(instruction.operands[0], (owners[method][0], f"{owners[method][1]}.<closure>"))
    return owners


def _external_call(method: str, event: feuabcsim.SEvent) -> SExternalCall | None:
    arguments = event.arguments
    if len(arguments) < 2:
        return None
    return SExternalCall(
        method, arguments[0].text, arguments[1].text, len(arguments) - 2, tuple(str(a) for a in arguments[2:])
    )


def _add_event(report: SClassReport, method: str, event: feuabcsim.SEvent) -> None:
    name, arguments = event.name, event.arguments
    if event.kind != "call":
        return
    if event.receiver.text == EXTERNAL_INTERFACE and name == "call":
        call = _external_call(method, event)
        if call:
            report.external_calls.append(call)
    elif event.receiver.text == EXTERNAL_INTERFACE and name == "addCallback" and arguments:
        report.callbacks.append(arguments[0].text)
    elif name == "addEventListener" and len(arguments) >= 2:
        report.listeners.append(SListener(method, event.receiver.text, arguments[0].text, arguments[1].text))
    elif name in _JUMPS and arguments and arguments[0].kind == "string":
        report.label_jumps.append((method, name, arguments[0].text))


def _add_parameters(report: SClassReport, method: str, events: list[feuabcsim.SEvent]) -> None:
    values: dict[str, list[tuple[str, str]]] = {}
    for event in events:
        if event.kind == "set" and event.receiver.text.startswith("this.") and event.name != _INSPECTOR_KEY:
            values.setdefault(event.receiver.text[len("this.") :], []).append((event.name, str(event.arguments[0])))
    report.parameters += [SParameters(method, instance, tuple(pairs)) for instance, pairs in values.items()]


def _add_data(abc: SAbc, report: SClassReport, method: str, events: list[feuabcsim.SEvent]) -> None:
    if method.endswith("UpdateGameData"):
        for event in events:
            if event.kind == "get" and event.receiver.text == "local1" and event.name.isidentifier():
                report.data_reads.append(event.name)
            elif event.kind == "call" and event.name.startswith("Set_") and len(event.arguments) == 1:
                text = event.arguments[0].text
                type_name, _, rest = text.partition("(")
                if rest.startswith("local1['") and rest.endswith("'])"):
                    report.data_fields.append(SDataField(rest[len("local1['") : -3], type_name, event.name))
    elif method == "Create":
        report.defaults += [
            (e.name, str(e.arguments[0]))
            for e in events
            if e.kind == "call" and e.name.startswith("Set_") and e.arguments
        ]


def analyse(abc: SAbc) -> dict[str, SClassReport]:
    """Class name -> what its methods (and their closures) do; classes without anything of interest are kept empty."""
    bodies = abc.bodies_by_method()
    instructions = {method: ops.disassemble(body.code) for method, body in bodies.items()}
    owners = method_owners(abc, instructions)
    reports = {
        abc.multiname_text(i.name): SClassReport(abc.multiname_text(i.name), abc.multiname_text(i.super_name))
        for i in abc.instances
    }
    for method, code in instructions.items():
        owner, name = owners.get(method, ("?", f"method{method}"))
        report = reports.get(owner)
        if report is None:
            continue
        events = feuabcsim.trace(abc, code)
        for event in events:
            _add_event(report, name, event)
        if "__setProp_" in name:
            _add_parameters(report, name, events)
        _add_data(abc, report, name, events)
    return reports


def _strings(expression: feuabcsim.SExpr) -> tuple[str, ...]:
    return tuple(item.text for item in expression.items) if expression.kind == "array" else ()


def registry(abc: SAbc, controller: str = MENU_CONTROLLER) -> list[SRegistryEntry]:
    """The menu controller's screen table. Raises ``CFeuError`` for a movie without one (only ``ui_release`` has it)."""
    for instance in abc.instances:
        if abc.multiname_text(instance.name) != controller:
            continue
        body = abc.bodies_by_method().get(instance.constructor)
        if body is None:
            break
        out = []
        for event in feuabcsim.trace(abc, ops.disassemble(body.code)):
            table = dict(zip((str(k.text) for k in event.arguments[::2]), event.arguments[1::2], strict=False))
            if event.kind == "object" and "filenames" in table:
                out.append(
                    SRegistryEntry(
                        *(_strings(table.get(key, feuabcsim.UNKNOWN)) for key in ("filenames", "types", "layoutPos"))
                    )
                )
        return out
    raise CFeuError("no menu controller in this byte code")
