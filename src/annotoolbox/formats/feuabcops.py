"""The AVM2 instructions of a method body: ``disassemble(code)`` gives them with their operands and jump targets.

Every opcode of Adobe's AVM2 overview is here with the length of its operands, so a body is cut into instructions
exactly; an opcode that is not in the table raises ``CFeuError`` (the code could not be cut further). Which values
an operand names (a multiname, a string, a local) depends on the opcode: ``OPERAND_KINDS`` says it per format letter.
"""

from __future__ import annotations

from typing import NamedTuple

from .feuabcread import CReader
from .feuread import CFeuError

# Operand letters: u = u30, b = signed byte, B = unsigned byte, j = signed 24-bit jump offset (taken relative to the
# next instruction), s = lookupswitch's default, count and cases (jumps), d = debug's four operands.
# fmt: off
OPCODES: dict[int, tuple[str, str]] = {
    0x01: ("bkpt", ""), 0x02: ("nop", ""), 0x03: ("throw", ""), 0x04: ("getsuper", "u"), 0x05: ("setsuper", "u"),
    0x06: ("dxns", "u"), 0x07: ("dxnslate", ""), 0x08: ("kill", "u"), 0x09: ("label", ""),
    0x0C: ("ifnlt", "j"), 0x0D: ("ifnle", "j"), 0x0E: ("ifngt", "j"), 0x0F: ("ifnge", "j"), 0x10: ("jump", "j"),
    0x11: ("iftrue", "j"), 0x12: ("iffalse", "j"), 0x13: ("ifeq", "j"), 0x14: ("ifne", "j"), 0x15: ("iflt", "j"),
    0x16: ("ifle", "j"), 0x17: ("ifgt", "j"), 0x18: ("ifge", "j"), 0x19: ("ifstricteq", "j"),
    0x1A: ("ifstrictne", "j"), 0x1B: ("lookupswitch", "s"), 0x1C: ("pushwith", ""), 0x1D: ("popscope", ""),
    0x1E: ("nextname", ""), 0x1F: ("hasnext", ""), 0x20: ("pushnull", ""), 0x21: ("pushundefined", ""),
    0x23: ("nextvalue", ""), 0x24: ("pushbyte", "b"), 0x25: ("pushshort", "u"), 0x26: ("pushtrue", ""),
    0x27: ("pushfalse", ""), 0x28: ("pushnan", ""), 0x29: ("pop", ""), 0x2A: ("dup", ""), 0x2B: ("swap", ""),
    0x2C: ("pushstring", "u"), 0x2D: ("pushint", "u"), 0x2E: ("pushuint", "u"), 0x2F: ("pushdouble", "u"),
    0x30: ("pushscope", ""), 0x31: ("pushnamespace", "u"), 0x32: ("hasnext2", "uu"),
    0x35: ("li8", ""), 0x36: ("li16", ""), 0x37: ("li32", ""), 0x38: ("lf32", ""), 0x39: ("lf64", ""),
    0x3A: ("si8", ""), 0x3B: ("si16", ""), 0x3C: ("si32", ""), 0x3D: ("sf32", ""), 0x3E: ("sf64", ""),
    0x40: ("newfunction", "u"), 0x41: ("call", "u"), 0x42: ("construct", "u"), 0x43: ("callmethod", "uu"),
    0x44: ("callstatic", "uu"), 0x45: ("callsuper", "uu"), 0x46: ("callproperty", "uu"), 0x47: ("returnvoid", ""),
    0x48: ("returnvalue", ""), 0x49: ("constructsuper", "u"), 0x4A: ("constructprop", "uu"),
    0x4C: ("callproplex", "uu"), 0x4E: ("callsupervoid", "uu"), 0x4F: ("callpropvoid", "uu"),
    0x50: ("sxi1", ""), 0x51: ("sxi8", ""), 0x52: ("sxi16", ""), 0x53: ("applytype", "u"), 0x55: ("newobject", "u"),
    0x56: ("newarray", "u"), 0x57: ("newactivation", ""), 0x58: ("newclass", "u"), 0x59: ("getdescendants", "u"),
    0x5A: ("newcatch", "u"), 0x5D: ("findpropstrict", "u"), 0x5E: ("findproperty", "u"), 0x5F: ("finddef", "u"),
    0x60: ("getlex", "u"), 0x61: ("setproperty", "u"), 0x62: ("getlocal", "u"), 0x63: ("setlocal", "u"),
    0x64: ("getglobalscope", ""), 0x65: ("getscopeobject", "B"), 0x66: ("getproperty", "u"),
    0x68: ("initproperty", "u"), 0x6A: ("deleteproperty", "u"), 0x6C: ("getslot", "u"), 0x6D: ("setslot", "u"),
    0x6E: ("getglobalslot", "u"), 0x6F: ("setglobalslot", "u"), 0x70: ("convert_s", ""), 0x71: ("esc_xelem", ""),
    0x72: ("esc_xattr", ""), 0x73: ("convert_i", ""), 0x74: ("convert_u", ""), 0x75: ("convert_d", ""),
    0x76: ("convert_b", ""), 0x77: ("convert_o", ""), 0x78: ("checkfilter", ""), 0x80: ("coerce", "u"),
    0x82: ("coerce_a", ""), 0x85: ("coerce_s", ""), 0x86: ("astype", "u"), 0x87: ("astypelate", ""),
    0x90: ("negate", ""), 0x91: ("increment", ""), 0x92: ("inclocal", "u"), 0x93: ("decrement", ""),
    0x94: ("declocal", "u"), 0x95: ("typeof", ""), 0x96: ("not", ""), 0x97: ("bitnot", ""), 0xA0: ("add", ""),
    0xA1: ("subtract", ""), 0xA2: ("multiply", ""), 0xA3: ("divide", ""), 0xA4: ("modulo", ""),
    0xA5: ("lshift", ""), 0xA6: ("rshift", ""), 0xA7: ("urshift", ""), 0xA8: ("bitand", ""), 0xA9: ("bitor", ""),
    0xAA: ("bitxor", ""), 0xAB: ("equals", ""), 0xAC: ("strictequals", ""), 0xAD: ("lessthan", ""),
    0xAE: ("lessequals", ""), 0xAF: ("greaterthan", ""), 0xB0: ("greaterequals", ""), 0xB1: ("instanceof", ""),
    0xB2: ("istype", "u"), 0xB3: ("istypelate", ""), 0xB4: ("in", ""), 0xC0: ("increment_i", ""),
    0xC1: ("decrement_i", ""), 0xC2: ("inclocal_i", "u"), 0xC3: ("declocal_i", "u"), 0xC4: ("negate_i", ""),
    0xC5: ("add_i", ""), 0xC6: ("subtract_i", ""), 0xC7: ("multiply_i", ""), 0xD0: ("getlocal0", ""),
    0xD1: ("getlocal1", ""), 0xD2: ("getlocal2", ""), 0xD3: ("getlocal3", ""), 0xD4: ("setlocal0", ""),
    0xD5: ("setlocal1", ""), 0xD6: ("setlocal2", ""), 0xD7: ("setlocal3", ""), 0xEF: ("debug", "d"),
    0xF0: ("debugline", "u"), 0xF1: ("debugfile", "u"), 0xF2: ("bkptline", "u"), 0xF3: ("timestamp", ""),
}
# fmt: on
OPCODE_BY_NAME = {name: code for code, (name, _) in OPCODES.items()}
# The instructions whose first u30 is a multiname; the calls among them add the argument count.
MULTINAME_OPERAND = frozenset(
    (
        "getsuper setsuper callsuper callproperty constructprop callproplex callsupervoid callpropvoid findpropstrict "
        "findproperty finddef getlex setproperty getproperty initproperty deleteproperty getdescendants coerce "
        "astype istype"
    ).split()
)


class SInstruction(NamedTuple):
    offset: int
    code: int
    name: str
    operands: tuple[int, ...]  # a jump's operand is the absolute target; lookupswitch's are default, then the cases

    def __str__(self) -> str:
        return f"{self.offset:5d}  {self.name} {' '.join(str(operand) for operand in self.operands)}".rstrip()


def _s24(reader: CReader) -> int:
    value = int.from_bytes(reader.take(3), "little")
    return value - (1 << 24) if value >> 23 else value


def _operands(reader: CReader, letters: str) -> tuple[int, ...]:
    if letters == "s":  # default jump, case count - 1, the cases' jumps; all relative to the instruction's own start
        default = _s24(reader)
        cases = [_s24(reader) for _ in range(reader.u30() + 1)]
        return (default, *cases)
    out: list[int] = []
    for letter in letters:
        if letter == "u":
            out.append(reader.u30())
        elif letter == "B":
            out.append(reader.u8())
        elif letter == "b":
            byte = reader.u8()
            out.append(byte - 256 if byte > 127 else byte)
        elif letter == "j":
            out.append(_s24(reader))
        else:  # "d": debug's kind, name, register and extra
            out += [reader.u8(), reader.u30(), reader.u8(), reader.u30()]
    return tuple(out)


def disassemble(code: bytes) -> list[SInstruction]:
    """The instructions of a body's code; jump targets are absolute offsets into the code."""
    reader, out = CReader(code), []
    while reader.m_position < len(code):
        offset = reader.m_position
        opcode = reader.u8()
        if opcode not in OPCODES:
            raise CFeuError(f"unknown opcode {opcode:#04x} at {offset}")
        name, letters = OPCODES[opcode]
        operands = _operands(reader, letters)
        if letters == "j":
            operands = (reader.m_position + operands[0],)
        elif letters == "s":
            operands = (offset + operands[0], *(offset + case for case in operands[1:]))
        out.append(SInstruction(offset, opcode, name, operands))
    return out
