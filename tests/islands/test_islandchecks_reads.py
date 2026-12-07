"""Reads the attribute renames (``m_`` on classes, plain fields on records) had left on the old spelling, in the island
checks: each test drives the reader with the real class, or a stand-in carrying the real class's names."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from annotoolbox.formats import filedb


def test_the_island_checks_read_the_material_weights_through_the_builders_method():
    from annotoolbox.islands.islandchecks import CIslandChecks

    class CBuilder(CIslandChecks):
        material_set = "data/m.xml"
        files = SimpleNamespace(m_game="", where=lambda path: "game")

        def materials(self):
            return {3: {"file": "data/m3.xml", "maps": {}}}

        def weights(self):
            return np.array([3, 5]), np.array([1.0, 0.0])

    builder = CBuilder()
    bits = filedb.SAttrib("UsedMaterialBits", (1 << 3).to_bytes(4, "little"))
    builder.rd3d = filedb.STag("", [filedb.STag("Terrain", [bits])])
    report = builder.check_materials()
    assert any(line.startswith("OK material maps use [3]") for line in report), report


def test_a_file_the_game_lacks_is_not_in_the_game_and_a_fault_of_the_reader_surfaces():
    import pytest

    from annotoolbox.islands import islandchecks

    def reading(error: BaseException):
        def read(path: str) -> bytes:
            raise error

        return SimpleNamespace(m_game=SimpleNamespace(read=read))

    assert islandchecks._in_game(SimpleNamespace(m_game=SimpleNamespace(read=lambda path: b"x")), "data/a.xml")
    for missing in (FileNotFoundError("a"), KeyError("a"), ValueError("not an archive")):
        assert not islandchecks._in_game(reading(missing), "data/a.xml")
    with pytest.raises(AttributeError):
        islandchecks._in_game(reading(AttributeError("a bug")), "data/a.xml")
