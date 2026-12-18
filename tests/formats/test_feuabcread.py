import dataclasses
import os
import struct
from pathlib import Path

import pytest
from tests.flashui.abcfakes import M, S, abc_file, op

from annotoolbox.formats import feuabc, feuabcops, feuabcread, feuabcsim, feuread, feuscreens, leb128


def test_a_whole_byte_code_file_reads_with_its_pool_classes_and_bodies():
    abc = feuabcread.read(abc_file())
    assert abc.version == (46, 16) and (abc.ints[1], abc.uints[1], abc.doubles[1]) == (-5, 7, 1.5)
    assert abc.strings[S["OnGo"]] == "OnGo" and abc.strings[0] == "" and abc.multinames[0] is None
    assert abc.multiname_text(M["EI"]) == "flash.external::ExternalInterface"
    assert abc.multiname_text(M["vector"]) == "Object.<String>" and abc.multiname_text(0) == "*"
    assert [abc.multiname_text(i.name) for i in abc.instances] == ["Screen", "ScreenFrameBase", "MenuController"]
    screen = abc.instances[0]
    assert abc.multiname_text(screen.super_name) == "ScreenFrameBase" and screen.constructor == 0
    assert [abc.strings[abc.multinames[t.name].name] for t in screen.traits][:2] == ["OnGo", "OnClick"]
    assert len(abc.classes) == 3 and len(abc.scripts) == 1 and len(abc.methods) == 12
    assert abc.bodies_by_method()[1].max_stack == 4 and abc.bodies_by_method()[10].code == op("returnvoid")


def test_a_byte_code_file_that_does_not_follow_the_format_is_refused():
    raw = abc_file()
    with pytest.raises(feuread.CFeuError, match="too short"):
        feuabcread.read(b"\0")
    with pytest.raises(feuread.CFeuError, match="version 47"):
        feuabcread.read(raw[:2] + b"\x2f\x00" + raw[4:])
    with pytest.raises(feuread.CFeuError, match="follow the last method body"):
        feuabcread.read(raw + b"\0")
    with pytest.raises(feuread.CFeuError, match="cut off"):
        feuabcread.read(raw[:-5])
    with pytest.raises(feuread.CFeuError, match="do not fit"):
        feuabcread.read(raw[:4] + b"\xff\xff\xff\xff\x0f")
    marked = raw.replace(bytes([0x1B, 1]), bytes([0x2B, 1]), 1)  # the stack-name multiname turned into no kind
    with pytest.raises(feuread.CFeuError, match="multiname kind 0x2b"):
        feuabcread.read(marked)


def test_a_count_larger_than_the_bytes_left_is_refused_before_anything_loops():
    header = struct.pack("<HH", 16, 46)
    huge = leb128.encode(0x7FFFFFFF)  # a double count of two billion in a 17 byte block hung the reader for seconds
    blocks = (header + b"\x00\x00" + huge + b"ongeR!t", header + b"\x01\x01" + huge, header + b"\x01\x01\x01" + huge)
    for block in blocks:
        for reader in (feuabc.read_pool, feuabcread.read):
            with pytest.raises(feuread.CFeuError, match="do not fit"):
                reader(block)
    for short in (header, header + b"\x00"):  # a block that ends inside the pool: no IndexError
        for reader in (feuabc.read_pool, feuabcread.read):
            with pytest.raises(feuread.CFeuError, match="cut off|too short|do not fit"):
                reader(short)
    cut_string = header + b"\x01\x01\x01\x02" + leb128.encode(50) + b"x"  # empty int, uint, double pools; one string
    with pytest.raises(feuread.CFeuError, match="string constant runs past"):
        feuabc.read_pool(cut_string)


def test_a_type_name_that_contains_itself_stops_instead_of_recursing():
    abc = feuabcread.read(abc_file())
    wide = feuabcread.SMultiname(feuabcread.TYPE_NAME, base=1, arguments=(1,) * 30)  # 30 arguments, each itself
    loop = dataclasses.replace(abc, multinames=(None, wide))
    text = loop.multiname_text(1)
    # 30 ** 8 names if neither the depth nor the argument count were capped: here 4 ** 8
    assert "?" in text and len(text) < 4**feuabcread.MAX_TYPE_ARGUMENTS * 8**4


def test_a_name_index_outside_the_pool_is_a_feu_error_not_an_index_error():
    abc = feuabcread.read(abc_file())
    bad_name = feuabcread.SMultiname(feuabcread.QNAME, name=99, namespace=1)
    broken = dataclasses.replace(abc, multinames=(None, bad_name))
    with pytest.raises(feuread.CFeuError, match="string 99"):
        broken.multiname_text(1)
    bad_space = feuabcread.SMultiname(feuabcread.QNAME, name=1, namespace=99)
    with pytest.raises(feuread.CFeuError, match="namespace 99"):
        dataclasses.replace(abc, multinames=(None, bad_space)).multiname_text(1)
    first = abc.instances[0]
    wild = dataclasses.replace(first, traits=(dataclasses.replace(first.traits[0], name=999),))
    with pytest.raises(feuread.CFeuError, match="trait name 999"):
        feuscreens.method_owners(dataclasses.replace(abc, instances=(wild, *abc.instances[1:])), {})


def test_the_instructions_come_out_with_absolute_jump_targets():
    code = op("jump", 2) + op("pushbyte", -1) + op("pushshort", 300) + op("iftrue", -3) + op("returnvoid")
    found = feuabcops.disassemble(code)
    assert [(i.offset, i.name, i.operands) for i in found] == [
        (0, "jump", (6,)),
        (4, "pushbyte", (-1,)),
        (6, "pushshort", (300,)),
        (9, "iftrue", (10,)),
        (13, "returnvoid", ()),
    ]
    assert str(found[1]) == "    4  pushbyte -1"
    switch = (
        bytes([0x1B]) + (9).to_bytes(3, "little") + bytes([1]) + (9).to_bytes(3, "little") + (3).to_bytes(3, "little")
    )
    assert feuabcops.disassemble(switch)[0].operands == (9, 9, 3)
    debug = bytes([0xEF, 1, 5, 2, 0, 0xF1, 3])
    assert [i.name for i in feuabcops.disassemble(debug)] == ["debug", "debugfile"]
    with pytest.raises(feuread.CFeuError, match="unknown opcode 0xff at 1"):
        feuabcops.disassemble(op("nop") + b"\xff")
    with pytest.raises(feuread.CFeuError, match="cut off"):
        feuabcops.disassemble(b"\x10\x00")


def test_the_stack_gives_a_call_its_arguments_and_a_property_write_its_value():
    abc = feuabcread.read(abc_file())
    events = feuabcsim.trace(abc, feuabcops.disassemble(abc.bodies_by_method()[1].code))
    assert events[0].kind == "get" and events[0].name == "Name"  # the frame name is read before the call
    first = next(e for e in events if e.kind == "call")
    assert (first.kind, first.receiver.text, first.name) == ("call", "flash.external::ExternalInterface", "call")
    assert [str(a) for a in first.arguments] == ["this.Name", "'OnGo'"]
    listener = events[-1]
    assert listener.name == "addEventListener" and [str(a) for a in listener.arguments] == ["'click'", "this.OnClick"]
    sets = feuabcsim.trace(abc, feuabcops.disassemble(abc.bodies_by_method()[7].code))
    assert [(e.kind, e.receiver.text, e.name, str(e.arguments[0])) for e in sets if e.kind == "set"] == [
        ("set", "this.btn", "componentInspectorSetting", "true"),
        ("set", "this.btn", "label", "'Close'"),
    ]


def test_a_screens_calls_listeners_parameters_and_data_fields_are_sorted_by_class():
    abc = feuabcread.read(abc_file())
    reports = feuscreens.analyse(abc)
    screen, base = reports["Screen"], reports["ScreenFrameBase"]
    assert screen.super_name == "ScreenFrameBase"
    assert screen.external_calls == [feuscreens.SExternalCall("OnGo", "this.Name", "OnGo", 0, ())]
    assert screen.listeners == [feuscreens.SListener("OnGo", "this.btn", "click", "this.OnClick")]
    assert screen.label_jumps == [("OnClick", "gotoAndStop", "closed")]
    assert screen.parameters == [feuscreens.SParameters("__setProp_btn_0", "btn", (("label", "'Close'"),))]
    assert screen.data_reads == ["label"]
    assert base.data_fields == [feuscreens.SDataField("Title", "String", "Set_Title")]
    assert base.defaults == [("Set_Title", "'Title'")]
    assert feuscreens.registry(abc, "MenuController") == [
        feuscreens.SRegistryEntry(("screen.feu",), ("ScreenType",), ("layoutMain",))
    ]
    with pytest.raises(feuread.CFeuError, match="no menu controller"):
        feuscreens.registry(abc)


GAME = os.environ.get("ANNO2205_DIR")


@pytest.mark.skipif(not GAME, reason="needs the installed game: ANNO2205_DIR")
def test_every_code_block_of_the_install_reads_cuts_into_instructions_and_names_its_screens():
    from annotoolbox.othergames import ui2205
    from annotoolbox.othergames.installs import GAMES

    ui = ui2205.CUiFiles(GAMES["anno2205"].tree(Path(GAME)))
    blocks = 0
    for path in ui.movies():
        for _, tag in feuread.walk(ui.movie(path).tags):
            if tag.code == feuread.DO_ABC:
                abc = feuabcread.read(feuread.read_abc(tag).abc)
                blocks += 1
                for body in abc.bodies:
                    feuabcops.disassemble(body.code)
                if path.endswith("ui_release.feu"):
                    assert sum(len(entry.classes) for entry in feuscreens.registry(abc)) == 103
    assert blocks == 82
