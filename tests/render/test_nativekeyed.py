"""Constant buffers of the native frame parts filled only when their inputs changed (``keyed`` fills): an equal key
leaves the buffers as they are, another key fills them, and the check mode finds a key that stands for too little."""

from __future__ import annotations

import struct

import pytest

pytest.importorskip("PySide6")

from annotoolbox.infra.dxc import SConstantBuffer, SVariable
from annotoolbox.render import nativecompute, nativeforeign
from annotoolbox.render.gamebind import keyed, moving
from annotoolbox.render.nativegpu import CKeptBuffers

BUFFER = SConstantBuffer("cbTest", 16, [SVariable("cValue", 0, 4, "float")])


class FakeBuffer:
    size = 256


class FakeDevice:
    def buffer(self, *_args, **_kwargs):
        return FakeBuffer()


class FakeList:
    def __init__(self) -> None:
        self.written: list = []

    def write_buffer(self, _buffer, data) -> None:
        self.written.append(bytes(data))


def _foreign() -> nativeforeign.CForeignKernel:
    kernel = object.__new__(nativeforeign.CForeignKernel)
    kernel.m_name, kernel.m_cbuffers = "test", {"cbTest": BUFFER}
    kernel.m_buffers, kernel.m_keyed = CKeptBuffers(FakeDevice(), 256), {}
    return kernel


def _compute() -> nativecompute.CKernel:
    kernel = object.__new__(nativecompute.CKernel)
    kernel.m_name, kernel.m_cbuffers = "test", {"cbTest": BUFFER}
    kernel.m_buffers, kernel._m_sent = {"cbTest": FakeBuffer()}, (None, {})
    return kernel


class Source:
    """What a fill reads; ``fills`` counts how often it was asked."""

    def __init__(self) -> None:
        self.value, self.fills = 1.0, 0

    def filler(self):
        """A fill function of its own each time (a bound method takes no key)."""

        def fill(constants) -> None:
            self.fills += 1
            constants.set("cValue", self.value)

        return fill


def test_a_fill_with_the_key_of_the_last_one_is_not_made_and_nothing_is_written_again():
    kernel, commands, source = _foreign(), FakeList(), Source()
    first = kernel.write(commands, 0, keyed(source.filler(), ("a", 1)))
    again = kernel.write(commands, 0, keyed(source.filler(), ("a", 1)))
    assert source.fills == 1 and len(commands.written) == 1 and again is first
    kernel.write(
        commands, 0, keyed(source.filler(), ("a", 2))
    )  # another key: filled (its bytes did not change: no write)
    assert source.fills == 2
    source.value = 2.0
    kernel.write(commands, 0, keyed(source.filler(), ("a", 3)))
    assert source.fills == 3 and len(commands.written) == 2


def test_a_fill_without_a_key_is_made_every_time_and_keeps_no_key():
    kernel, commands, source = _foreign(), FakeList(), Source()
    kernel.write(commands, 0, keyed(source.filler(), ("a",)))
    kernel.write(commands, 0, source.filler())
    kernel.write(commands, 0, source.filler())
    assert source.fills == 3 and kernel.m_keyed == {}


def test_each_slot_keeps_its_own_key():
    kernel, commands, source = _foreign(), FakeList(), Source()
    kernel.write(commands, 0, keyed(source.filler(), ("a",)))
    kernel.write(commands, 1, keyed(source.filler(), ("a",)))
    kernel.write(commands, 0, keyed(source.filler(), ("a",)))
    kernel.write(commands, 1, keyed(source.filler(), ("a",)))
    assert source.fills == 2


def test_the_check_mode_fills_a_skipped_buffer_afresh_and_finds_a_key_that_stood_for_too_little(monkeypatch):
    monkeypatch.setattr(nativecompute, "VERIFY_KEYS", True)
    kernel, commands, source = _foreign(), FakeList(), Source()
    kernel.write(commands, 0, keyed(source.filler(), ("a",)))
    kernel.write(commands, 0, keyed(source.filler(), ("a",)))  # the same inputs: filled again and equal
    assert source.fills == 2
    source.value = 3.0  # an input the key does not name
    with pytest.raises(AssertionError, match="cbTest"):
        kernel.write(commands, 0, keyed(source.filler(), ("a",)))


TWO = SConstantBuffer("cbTwo", 16, [SVariable("cCamera", 0, 4, "float"), SVariable("cRest", 4, 4, "float")])


def _two_kernel() -> nativeforeign.CForeignKernel:
    kernel = _foreign()
    kernel.m_cbuffers = {"cbTwo": TWO}
    return kernel


class Moving:
    """A fill of two members, the camera's and the rest's; counts the fills and the moves."""

    def __init__(self) -> None:
        self.camera, self.rest, self.fills, self.moves = 1.0, 10.0, 0, 0

    def fill(self, key, rest=("r",), is_blind: bool = False):
        def fill(constants) -> None:
            self.fills += 1
            constants.set("cCamera", self.camera)
            constants.set("cRest", self.rest)

        def move(constants) -> None:
            self.moves += 1
            if not is_blind:
                constants.set("cCamera", self.camera)

        return moving(fill, key, rest, move)


def test_a_fill_of_another_camera_but_the_same_rest_moves_the_held_bytes_instead_of_being_made(monkeypatch):
    monkeypatch.setattr(nativecompute, "VERIFY_KEYS", True)  # every moved buffer is also made afresh and compared
    kernel, commands, source = _two_kernel(), FakeList(), Moving()
    kernel.write(commands, 0, source.fill(("c", 1)))
    source.camera = 2.0
    kernel.write(commands, 0, source.fill(("c", 2)))
    assert (source.fills, source.moves) == (2, 1)  # one made, one moved (the check's own fill is the second)
    assert struct.unpack("<ff", commands.written[-1][:8]) == (2.0, 10.0)
    source.rest = 11.0  # the rest changed too: made afresh
    kernel.write(commands, 0, source.fill(("c", 3), rest=("r2",)))
    assert source.moves == 1 and source.fills == 3 and struct.unpack("<ff", commands.written[-1][:8]) == (2.0, 11.0)


def test_a_move_that_leaves_a_member_of_the_camera_out_is_found_by_the_check(monkeypatch):
    monkeypatch.setattr(nativecompute, "VERIFY_KEYS", True)
    kernel, commands, source = _two_kernel(), FakeList(), Moving()
    kernel.write(commands, 0, source.fill(("c", 1)))
    source.camera = 2.0
    with pytest.raises(AssertionError, match="cbTwo"):
        kernel.write(commands, 0, source.fill(("c", 2), is_blind=True))


def test_a_volatile_buffer_is_written_for_every_use_but_filled_only_when_the_key_changed():
    kernel, commands, source = _compute(), FakeList(), Source()
    for _ in range(3):
        kernel.write(commands, keyed(source.filler(), ("b",)))
    assert source.fills == 1 and len(commands.written) == 3 and len(set(commands.written)) == 1
    kernel.write(commands, source.filler())
    assert source.fills == 2


def test_a_volatile_buffer_checked_against_its_key(monkeypatch):
    monkeypatch.setattr(nativecompute, "VERIFY_KEYS", True)
    kernel, commands, source = _compute(), FakeList(), Source()
    kernel.write(commands, keyed(source.filler(), ("b",)))
    source.value = 5.0
    with pytest.raises(AssertionError, match="cbTest"):
        kernel.write(commands, keyed(source.filler(), ("b",)))
