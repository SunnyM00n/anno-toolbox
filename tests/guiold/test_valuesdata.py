"""The data of the fill plans: reached levels, a building's needed level and costs, the add-on's presence."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame


def test_reached_levels_and_costs(tmp_path):
    data = CFakeGame(tmp_path).m_data
    assert data.reached({"Ecos1": 10}) == {"IntermediateEcos", "Intermediate1"}
    assert data.reached({"Ecos1": 200}) >= {"Intermediate2"}
    assert data.reached({}) == set()
    assert data.needed_level(300) == "Intermediate2" and data.needed_level(100) == "" and data.needed_level(1) == ""
    assert data.costs(102) == (300, {"Tools": 3})  # 2500 kilos are 3 whole tons
    assert data.costs(1) == (0, {})


def test_the_addon_is_found_by_its_balancing(tmp_path):
    assert not CFakeGame(tmp_path / "a").m_data.has_addon
    assert CFakeGame(tmp_path / "b", has_addon=True).m_data.has_addon
