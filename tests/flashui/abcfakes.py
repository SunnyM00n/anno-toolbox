"""A whole ActionScript 3 byte code file built by hand: a screen class that calls the game, and a menu controller table."""

from __future__ import annotations

import struct

from annotoolbox.formats import feuabcops, leb128

STRINGS = (
    "flash.external", "ExternalInterface", "call", "Name", "GetData", "OnGo", "Screen", "ScreenFrameBase",
    "UpdateGameData", "Set_Title", "String", "Title", "MenuController", "filenames", "types", "layoutPos", "screen.feu",
    "layoutMain", "gotoAndStop", "closed", "addEventListener", "click", "OnClick", "__setProp_btn_0", "btn", "label",
    "Close", "componentInspectorSetting", "Create", "Object", "ScreenType", "ml",
    "localizationId", "defaultLocalizationID", "tooltipGUID", "1001", "1002", "1003",
)  # fmt: skip
S = {text: index + 1 for index, text in enumerate(STRINGS)}
# the multinames after the external interface's own (number 1): public QNames in this order, then the rest
_PUBLIC = ("call", "Name", "Screen", "ScreenFrameBase", "UpdateGameData", "Set_Title", "String", "MenuController",
           "gotoAndStop", "addEventListener", "OnClick", "btn", "label", "componentInspectorSetting", "OnGo", "Create",
           "filenames", "ScreenType", "Object", "__setProp_btn_0", "localizationId", "defaultLocalizationID",
           "tooltipGUID")  # fmt: skip
M = {"EI": 1, **{name: index + 2 for index, name in enumerate(_PUBLIC)}}
M["ml"] = len(M) + 1  # a name taken from the stack
M["vector"] = len(M) + 1  # Object.<String>
TRAIT_METHOD = 1
# methods: 0 Screen.<init>, 1 Screen.OnGo, 2 Screen.OnClick, 3 Base.<init>, 4 Base.UpdateGameData, 5 Base.Create,
# 6 Base.Set_Title, 7 Screen.__setProp_btn_0, 8 MenuController.<init>, 9 Screen.UpdateGameData, 10 class initializer,
# 11 script initializer
METHOD_COUNT = 12


def u(value: int) -> bytes:
    return leb128.encode(value)


def op(name: str, *operands: int) -> bytes:
    """One instruction from its name and operands (a jump's operand as the signed offset the file stores)."""
    letters = feuabcops.OPCODES[feuabcops.OPCODE_BY_NAME[name]][1]
    out = bytes([feuabcops.OPCODE_BY_NAME[name]])
    for letter, value in zip(letters, operands, strict=True):
        if letter == "u":
            out += u(value)
        elif letter in "bB":
            out += bytes([value & 255])
        else:
            out += (value & 0xFFFFFF).to_bytes(3, "little")
    return out


def _pool() -> bytes:
    out = u(2) + u(-5 & 0xFFFFFFFF) + u(2) + u(7) + u(2) + struct.pack("<d", 1.5)
    out += u(len(STRINGS) + 1) + b"".join(u(len(t.encode())) + t.encode() for t in STRINGS)
    out += u(3) + bytes([0x16]) + u(S["flash.external"]) + bytes([0x16]) + u(0)  # namespaces: external, public
    out += u(2) + u(1) + u(2)  # one namespace set: the public namespace
    names = [bytes([0x07]) + u(1) + u(S["ExternalInterface"])]
    names += [bytes([0x07]) + u(2) + u(S[name]) for name in _PUBLIC]
    names += [bytes([0x1B]) + u(1), bytes([0x1D]) + u(M["Object"]) + u(1) + u(M["String"])]
    return out + u(len(names) + 1) + b"".join(names)


def _method(name: int = 0) -> bytes:
    return u(1) + u(0) + u(M["Object"]) + u(name) + bytes([0])


def _trait_method(name: str, method: int) -> bytes:
    return u(M[name]) + bytes([TRAIT_METHOD]) + u(0) + u(method)


def _traits(*entries: bytes) -> bytes:
    return u(len(entries)) + b"".join(entries)


def _instance(name: str, super_name: str, constructor: int, traits: bytes) -> bytes:
    return u(M[name]) + u(M[super_name]) + bytes([1]) + u(0) + u(constructor) + traits


def _body(method: int, code: bytes) -> bytes:
    return u(method) + u(4) + u(4) + u(0) + u(1) + u(len(code)) + code + u(0) + u(0)


LINES = (("localizationId", "1001"), ("defaultLocalizationID", "1002"), ("tooltipGUID", "1003"))


def _codes(has_lines: bool = False) -> dict[int, bytes]:
    """``has_lines``: the button's parameters name the game texts ``LINES``, and the table names ``Screen``."""
    named = b"".join(
        op("getlocal0") + op("getproperty", M["btn"]) + op("pushstring", S[text]) + op("setproperty", M[name])
        for name, text in (LINES if has_lines else ())
    )
    screen_type = M["Screen" if has_lines else "ScreenType"]
    enter = op("getlocal0") + op("pushscope")
    frame_call = op("getlex", M["EI"]) + op("getlocal0") + op("getproperty", M["Name"])
    string = op("pushstring", S["Title"])
    return {
        0: enter + op("returnvoid"),
        1: enter + frame_call + op("pushstring", S["OnGo"]) + op("callpropvoid", M["call"], 2)
        + op("getlocal0") + op("getproperty", M["btn"]) + op("pushstring", S["click"]) + op("getlocal0")
        + op("getproperty", M["OnClick"]) + op("callpropvoid", M["addEventListener"], 2) + op("returnvoid"),
        2: enter + op("getlocal0") + op("pushstring", S["closed"]) + op("callpropvoid", M["gotoAndStop"], 1)
        + op("returnvoid"),
        3: enter + op("returnvoid"),
        4: enter + op("getlocal0") + op("findpropstrict", M["String"]) + op("getlocal1") + string
        + op("getproperty", M["ml"]) + op("callproperty", M["String"], 1) + op("callpropvoid", M["Set_Title"], 1)
        + op("returnvoid"),
        5: enter + op("getlocal0") + string + op("callpropvoid", M["Set_Title"], 1) + op("returnvoid"),
        6: enter + op("returnvoid"),
        7: enter + op("getlocal0") + op("getproperty", M["btn"]) + op("pushstring", S["componentInspectorSetting"])
        + op("pushtrue") + op("setproperty", M["ml"]) + op("getlocal0") + op("getproperty", M["btn"])
        + op("pushstring", S["Close"]) + op("setproperty", M["label"]) + named + op("returnvoid"),
        8: enter + op("getlocal0") + op("pushstring", S["filenames"]) + op("pushstring", S["screen.feu"])
        + op("newarray", 1) + op("pushstring", S["types"]) + op("getlex", screen_type) + op("newarray", 1)
        + op("pushstring", S["layoutPos"]) + op("pushstring", S["layoutMain"]) + op("newarray", 1)
        + op("newobject", 3) + op("initproperty", M["filenames"]) + op("returnvoid"),
        9: enter + op("getlocal1") + op("getproperty", M["label"]) + op("pop") + op("returnvoid"),
        10: op("returnvoid"),
        11: op("returnvoid"),
    }  # fmt: skip


def abc_file(has_lines: bool = False) -> bytes:
    """Classes ``Screen`` (over ``ScreenFrameBase``) and ``MenuController`` whose table names ``ScreenType``;
    ``has_lines``: see ``_codes``."""
    out = struct.pack("<HH", 16, 46) + _pool()
    out += u(METHOD_COUNT) + b"".join(_method() for _ in range(METHOD_COUNT)) + u(0)  # no metadata
    screen = _instance("Screen", "ScreenFrameBase", 0, _traits(_trait_method("OnGo", 1), _trait_method("OnClick", 2),
                       _trait_method("UpdateGameData", 9), _trait_method("__setProp_btn_0", 7)))  # fmt: skip
    base = _instance("ScreenFrameBase", "Object", 3, _traits(_trait_method("UpdateGameData", 4),
                     _trait_method("Create", 5), _trait_method("Set_Title", 6)))  # fmt: skip
    controller = _instance("MenuController", "Object", 8, _traits())
    out += u(3) + screen + base + controller
    out += (u(10) + _traits()) * 3
    out += u(1) + u(11) + _traits()
    bodies = [_body(index, code) for index, code in sorted(_codes(has_lines).items())]
    return out + u(len(bodies)) + b"".join(bodies)
