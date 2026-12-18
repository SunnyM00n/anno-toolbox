"""What a method body does to its stack, followed linearly: the calls, property reads and writes with their operands.

``trace(abc, instructions)`` walks the instructions once and keeps the stack as small expressions (a string, a number,
``this.Name``, ``data[...]``). It does not follow jumps: the stack is cleared where the code cannot continue (jump,
return, throw), which is right for the compiler's statements and approximate for conditional expressions. The events
are what ``feuscreens`` reads: ``ExternalInterface.call`` with its name and arguments, ``addEventListener``, the
component parameters a ``__setProp_`` method writes.
"""

from __future__ import annotations

from typing import NamedTuple

from . import feuabcops as ops
from .feuabcread import (
    MULTINAME_L,
    MULTINAME_LA,
    RTQNAME,
    RTQNAME_A,
    RTQNAME_L,
    RTQNAME_LA,
    SAbc,
)


class SExpr(NamedTuple):
    """A value on the stack: ``kind`` is string, number, bool, null, undefined, name (a class or property) or other."""

    kind: str
    text: str  # the value as code reads it (a string without quotes for kind "string")
    items: tuple[SExpr, ...] = ()  # an array's elements, an object's keys and values in turn

    def literal(self) -> bool:
        return self.kind in ("string", "number", "bool", "null", "undefined")

    def __str__(self) -> str:
        return repr(self.text) if self.kind == "string" else self.text


UNKNOWN = SExpr("other", "?")
_RUNTIME_PARTS = {RTQNAME: 1, RTQNAME_A: 1, RTQNAME_L: 2, RTQNAME_LA: 2, MULTINAME_L: 1, MULTINAME_LA: 1}
_READS = {"getproperty", "getsuper", "getdescendants"}
_CALLS = {  # opcode name -> (event kind, pushes a result)
    "callproperty": ("call", True), "callproplex": ("call", True), "callpropvoid": ("call", False),
    "callsuper": ("call", True), "callsupervoid": ("call", False), "constructprop": ("construct", True),
}  # fmt: skip
# fixed stack effects: name -> (pops, pushes); the opcodes with a multiname or a count are handled in ``_step``
_PLAIN = {
    **dict.fromkeys("nop label bkpt debug debugline debugfile bkptline timestamp kill inclocal declocal".split(), (0, 0)),
    **dict.fromkeys("inclocal_i declocal_i popscope getglobalscope getscopeobject getlocal0 getlocal1 getlocal2".split(), (0, 1)),
    **dict.fromkeys("getlocal3 getlocal getglobalslot newactivation".split(), (0, 1)),
    **dict.fromkeys("pushnull pushundefined pushtrue pushfalse pushnan pushbyte pushshort pushstring pushint".split(), (0, 1)),
    **dict.fromkeys("pushuint pushdouble pushnamespace newfunction newcatch hasnext2".split(), (0, 1)),
    **dict.fromkeys("pop pushscope pushwith setlocal setlocal0 setlocal1 setlocal2 setlocal3 dxnslate".split(), (1, 0)),
    **dict.fromkeys("setglobalslot iftrue iffalse lookupswitch returnvalue throw".split(), (1, 0)),
    **dict.fromkeys("setslot si8 si16 si32 sf32 sf64".split(), (2, 0)),
    **dict.fromkeys("ifnlt ifnle ifngt ifnge ifeq ifne iflt ifle ifgt ifge ifstricteq ifstrictne".split(), (2, 0)),
    **dict.fromkeys("nextname nextvalue hasnext astypelate istypelate instanceof in".split(), (2, 1)),
    **dict.fromkeys("add subtract multiply divide modulo lshift rshift urshift bitand bitor bitxor".split(), (2, 1)),
    **dict.fromkeys("equals strictequals lessthan lessequals greaterthan greaterequals add_i subtract_i".split(), (2, 1)),
    "multiply_i": (2, 1),
    **dict.fromkeys("convert_s convert_i convert_u convert_d convert_b convert_o coerce_a coerce_s".split(), (1, 1)),
    **dict.fromkeys("negate increment decrement typeof not bitnot negate_i increment_i decrement_i".split(), (1, 1)),
    **dict.fromkeys("checkfilter esc_xelem esc_xattr sxi1 sxi8 sxi16 getslot newclass li8 li16 li32 lf32 lf64".split(), (1, 1)),
    **dict.fromkeys("coerce astype istype".split(), (1, 1)),
    **dict.fromkeys("jump returnvoid dxns".split(), (0, 0)),
}  # fmt: skip
_ENDS = {"jump", "returnvoid", "returnvalue", "throw", "lookupswitch"}


class SEvent(NamedTuple):
    kind: str  # call, construct, get, set
    offset: int
    receiver: SExpr
    name: str  # the multiname as text; for a runtime name the text of the name expression
    arguments: tuple[SExpr, ...]  # call: the arguments; set: the value; get: ()


def _literal(abc: SAbc, instruction: ops.SInstruction) -> SExpr | None:
    name, operand = instruction.name, instruction.operands[0] if instruction.operands else 0
    if name == "pushstring":
        return SExpr("string", abc.strings[operand])
    literal = {"pushnull": ("null", "null"), "pushundefined": ("undefined", "undefined"), "pushtrue": ("bool", "true"),
               "pushfalse": ("bool", "false"), "pushnan": ("number", "NaN")}  # fmt: skip
    if name in literal:
        return SExpr(*literal[name])
    pools = {"pushint": abc.ints, "pushuint": abc.uints, "pushdouble": abc.doubles}
    if name in pools:
        value = pools[name][operand] if operand < len(pools[name]) else 0
        return SExpr("number", f"{value:g}" if isinstance(value, float) else str(value))
    if name == "pushbyte":
        return SExpr("number", str(operand))
    return SExpr("number", str(operand - 65536 if operand > 32767 else operand)) if name == "pushshort" else None


class _Stack:
    def __init__(self) -> None:
        self.m_items: list[SExpr] = []

    def pop(self) -> SExpr:
        return self.m_items.pop() if self.m_items else UNKNOWN

    def pop_many(self, count: int) -> tuple[SExpr, ...]:
        return tuple(reversed([self.pop() for _ in range(count)]))

    def push(self, value: SExpr) -> None:
        self.m_items.append(value)


def _dotted(receiver: SExpr, name: str) -> SExpr:
    if receiver.kind == "name" and receiver.text and receiver.text[0].isupper():  # a class: Event.CLICK
        return SExpr("name", f"{receiver.text}.{name}")
    return SExpr("other", f"{receiver.text}.{name}")


def _step(abc: SAbc, instruction: ops.SInstruction, stack: _Stack, events: list[SEvent]) -> None:
    name, offset = instruction.name, instruction.offset
    literal = _literal(abc, instruction)
    if literal is not None:
        stack.push(literal)
    elif name in ops.MULTINAME_OPERAND and name not in ("coerce", "astype", "istype"):
        _multiname_step(abc, instruction, stack, events)
    elif name in ("getlocal0", "getlocal1", "getlocal2", "getlocal3", "getlocal"):
        number = int(name[-1]) if name != "getlocal" else instruction.operands[0]
        stack.push(SExpr("other", "this" if number == 0 else f"local{number}"))
    elif name == "call":
        arguments = stack.pop_many(instruction.operands[0])
        receiver, function = stack.pop(), stack.pop()
        events.append(SEvent("call", offset, receiver, function.text, arguments))
        stack.push(SExpr("other", f"{function.text}(...)"))
    elif name in ("construct", "constructsuper", "callmethod", "callstatic"):
        count = instruction.operands[-1] if name != "construct" else instruction.operands[0]
        stack.pop_many(count + 1)
        if name != "constructsuper":
            stack.push(UNKNOWN)
    elif name == "newobject":
        items = stack.pop_many(2 * instruction.operands[0])
        events.append(SEvent("object", offset, UNKNOWN, "", items))
        stack.push(SExpr("object", "{" + ", ".join(str(item) for item in items) + "}", items))
    elif name == "newarray":
        items = stack.pop_many(instruction.operands[0])
        stack.push(SExpr("array", "[" + ", ".join(str(item) for item in items) + "]", items))
    elif name == "applytype":
        stack.pop_many(instruction.operands[0] + 1)
        stack.push(UNKNOWN)
    elif name == "dup":
        top = stack.pop()
        stack.push(top)
        stack.push(top)
    elif name == "swap":
        second, first = stack.pop(), stack.pop()
        stack.push(second)
        stack.push(first)
    else:
        pops, pushes = _PLAIN.get(name, (0, 0))
        stack.pop_many(pops)
        for _ in range(pushes):
            stack.push(UNKNOWN)
    if name in _ENDS:
        stack.m_items.clear()


def _multiname_step(abc: SAbc, instruction: ops.SInstruction, stack: _Stack, events: list[SEvent]) -> None:
    name, offset = instruction.name, instruction.offset
    index = instruction.operands[0]
    multiname = abc.multinames[index] if 0 < index < len(abc.multinames) else None
    runtime = _RUNTIME_PARTS.get(multiname.kind, 0) if multiname else 0
    text = abc.multiname_text(index)
    if name in ("getlex", "findpropstrict", "findproperty", "finddef"):
        stack.pop_many(runtime)
        stack.push(SExpr("name", text) if name == "getlex" else SExpr("other", f"scope.{text}"))
    elif name in _READS:
        runtime_name = stack.pop_many(runtime)
        receiver = stack.pop()
        shown = runtime_name[-1].text if runtime_name else text
        events.append(SEvent("get", offset, receiver, shown, ()))
        stack.push(SExpr("other", f"{receiver.text}[{runtime_name[-1]}]") if runtime_name else _dotted(receiver, text))
    elif name in ("setproperty", "initproperty", "setsuper"):
        value = stack.pop()
        runtime_name = stack.pop_many(runtime)
        receiver = stack.pop()
        events.append(SEvent("set", offset, receiver, runtime_name[-1].text if runtime_name else text, (value,)))
    elif name == "deleteproperty":
        stack.pop_many(runtime + 1)
        stack.push(UNKNOWN)
    else:  # the calls
        kind, pushes = _CALLS[name]
        arguments = stack.pop_many(instruction.operands[1])
        runtime_name = stack.pop_many(runtime)
        receiver = stack.pop()
        events.append(SEvent(kind, offset, receiver, runtime_name[-1].text if runtime_name else text, arguments))
        if pushes:
            shown = ", ".join(str(argument) for argument in arguments)
            stack.push(
                SExpr(
                    "other",
                    f"{text}({shown})" if receiver.text.startswith("scope.") else f"{receiver.text}.{text}({shown})",
                )
            )


def trace(abc: SAbc, instructions: list[ops.SInstruction]) -> list[SEvent]:
    """The calls, property reads and writes of the instructions in order, with the expressions they were given."""
    stack, events = _Stack(), []
    for instruction in instructions:
        _step(abc, instruction, stack, events)
    return events
