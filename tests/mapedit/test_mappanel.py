"""The map editor's right panel, offscreen: a type the app has no name for is kept when the fields are applied."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from tests.mapedit.mapeditfakes import TWW_2070

from annotoolbox.gamedata.maptemplates import KIND_SLOT, TYPES, SElement
from annotoolbox.mapdata import pool
from annotoolbox.mapedit import mapdoc, worlds
from annotoolbox.mapedit.mappanel import CMapPanel


def test_a_type_without_a_name_is_shown_and_applied_as_it_is(qt):
    applied = []
    panel = CMapPanel(applied.append, lambda _v: None, lambda: None)
    panel.show_element(SElement(KIND_SLOT, 8, 16, type=12))
    assert panel.m_type.currentData() == 12 and panel.m_type.count() == len(TYPES) + 1
    panel._element_values()
    assert applied[-1]["type"] == 12
    panel.show_element(SElement(KIND_SLOT, 8, 16, type=3))  # the odd entry goes again with the next element
    assert panel.m_type.currentData() == 3 and panel.m_type.count() == len(TYPES)


def test_a_random_map_templates_slots_get_their_climate_box(qt):
    maps = pool.CGameMaps(m_game="anno2070")
    doc = mapdoc.CMapDoc("anno2070", "r.tww", worlds.read(TWW_2070, "anno2070"), TWW_2070, maps, m_tree=None)
    panel = CMapPanel(lambda _v: None, lambda _v: None, lambda: None)
    panel.show_map(doc)
    panel.show_element(doc.elements[0], doc.size_index(doc.elements[0]))
    assert panel.m_is_random and panel.m_clime.isEnabled()
