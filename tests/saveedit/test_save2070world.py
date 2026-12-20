"""2070 saves: the credits and licences of every player, the warehouses' goods and items, the lists of used items; the
edits written beside the original and read back, the refusals, the names."""

from __future__ import annotations

from pathlib import Path

import pytest
from tests.saveedit.saveeditfakes import fake_save2070, section

from annotoolbox.formats import savegame2070, savegame2070world
from annotoolbox.infra.i18n import tr
from annotoolbox.saveedit import container, edits, edits2070, names, records, summary
from annotoolbox.saveedit.names import CGameNames


@pytest.fixture
def played(tmp_path: Path) -> savegame2070.SSave2070:
    return savegame2070.read_bytes(fake_save2070(tmp_path / "a.sww", world=True).read_bytes())


def test_licences_are_read_and_set_like_credits(played):
    assert savegame2070.read_licences(played, 0) == 2619 and savegame2070.read_licences(played, 2) == 500
    edited = savegame2070.set_licences(played, 9999, 2)
    assert savegame2070.read_licences(edited, 2) == 9999 and savegame2070.read_licences(played, 2) == 500
    assert savegame2070.read_licences(edited, 0) == 2619
    stored = savegame2070.participants(edited.trees["save.sww"])[1].path("m_Resource/Licences").text
    assert stored == str(9999 * 1024)  # the fraction of the stored value (none here) is kept


@pytest.mark.parametrize("amount", [-1, savegame2070.LICENCE_MAX + 1])
def test_licences_outside_the_games_cap_are_refused(played, amount):
    with pytest.raises(savegame2070.CSave2070Error, match="outside"):
        savegame2070.set_licences(played, amount, 0)


def test_a_player_without_licences_or_not_in_the_save_has_none_to_set(played):
    with pytest.raises(savegame2070.CSave2070Error, match="no participant 5"):
        savegame2070.set_licences(played, 5, 5)
    assert savegame2070.read_money(savegame2070.set_money(played, 7, 2), 2) == 7  # a rival's money
    assert savegame2070.read_money(played, 0) == 80000  # the human's stays


def test_a_rivals_money_does_not_touch_the_load_list(played):
    edited = savegame2070.set_money(played, 7, 2)
    assert edited.trees["stats.xml"].path("GameStats/GoldAmount").text == "80000"
    assert savegame2070.set_money(played, 7).trees["stats.xml"].path("GameStats/GoldAmount").text == "7"


def test_the_warehouses_are_read_with_their_goods_and_items(played):
    houses = {(h.island, h.player): h for h in savegame2070world.warehouses(played)}
    assert set(houses) == {(1, 0), (1, 2), (1, 3)}
    mine = houses[(1, 0)]
    assert (mine.island_name, mine.capacity, mine.goods, mine.items) == (
        "N_L13",
        200999,
        {"BuildingModules": 40000, "Tools": 40999},
        (60002,),
    )
    assert houses[(1, 2)].goods == {"Tools": 20000, "Glass": 5000} and not houses[(1, 3)].has_stock
    assert savegame2070world.known_goods(played) == ["BuildingModules", "Tools", "Glass"]


def test_a_stock_is_set_in_whole_tons_and_keeps_its_fraction(played):
    edited = savegame2070world.set_stock(played, 1, 0, "Tools", 50)
    assert {h.player: h.goods for h in savegame2070world.warehouses(edited)}[0]["Tools"] == 50999
    assert {h.player: h.goods for h in savegame2070world.warehouses(played)}[0]["Tools"] == 40999  # the original stays


def test_a_good_is_inserted_where_the_save_lists_it_and_zero_removes_it(played):
    edited = savegame2070world.set_stocks(
        played, {(1, 2, "BuildingModules"): 3, (1, 0, "Glass"): 4, (1, 2, "Glass"): 0}
    )
    houses = {h.player: h for h in savegame2070world.warehouses(edited)}
    assert list(houses[2].goods) == ["BuildingModules", "Tools"] and houses[2].goods["BuildingModules"] == 3000
    assert list(houses[0].goods) == ["BuildingModules", "Tools", "Glass"]


def test_a_stock_edit_that_the_save_cannot_hold_is_refused_whole(played):
    for change in (
        {(1, 0, "Tools"): 211},  # capacity 200 t and the measured 10 t
        {(1, 0, "Tools"): -1},
        {(1, 0, "Gold"): 1},  # no store of the save has it
        {(1, 3, "Tools"): 1},  # a store without a goods list
        {(9, 0, "Tools"): 1},  # an island that is not there
        {(1, 0, "m_storage"): 1},  # a tag that is no good
    ):
        with pytest.raises(savegame2070.CSave2070Error):
            savegame2070world.set_stocks(played, {(1, 0, "Tools"): 5, **change})


def test_the_unlocks_of_a_player_are_read(played):
    got = savegame2070world.unlocks(played, 0)
    assert got["used_items"] == [60002, 60840] and got["finished_items"] == [60840] and got["upgrades"] == [40000153]
    assert not any(savegame2070world.unlocks(played, 2).values())


def test_the_form_has_a_row_for_every_player_and_every_good_of_every_store(played):
    keys = [f.key for f in edits2070.fields(played)]
    assert keys[:4] == ["money:0", "licences:0", "money:2", "licences:2"]
    stocks = [k for k in keys if k.startswith("stock:1:")]
    assert stocks[:3] == ["stock:1:0:BuildingModules", "stock:1:0:Tools", "stock:1:0:Glass"]  # the human's: every good
    assert stocks[3:] == ["stock:1:2:Tools", "stock:1:2:Glass"]  # a rival's: the goods it holds; none for store 3
    stock = next(f for f in edits2070.fields(played) if f.key == "stock:1:2:Glass")
    assert stock.value == 5 and edits.who_text(stock, None) == "N_L13 (1), 2: Glass"
    assert edits.who_text(stock, None, lambda tag: "Glas" if tag == "Glass" else "") == "N_L13 (1), 2: Glas"


def test_every_row_written_beside_reads_back(tmp_path: Path):
    path = fake_save2070(tmp_path / "w.sww", world=True)
    save = container.open_file(path, "anno2070")
    changes = {"money:2": 123, "licences:0": 7, "stock:1:0:Tools": 12, "stock:1:0:Glass": 8}
    dest = edits.write_beside(save, changes)
    back = savegame2070.read_bytes(dest.read_bytes())
    assert (savegame2070.read_money(back, 2), savegame2070.read_licences(back, 0)) == (123, 7)
    houses = {h.player: h for h in savegame2070world.warehouses(back)}
    assert houses[0].goods["Tools"] == 12999 and houses[0].goods["Glass"] == 8000
    assert path.read_bytes() == fake_save2070(tmp_path / "again.sww", world=True).read_bytes()  # the original stays


def test_unchanged_values_write_the_original_bytes(tmp_path: Path):
    path = fake_save2070(tmp_path / "w.sww", world=True)
    save = container.open_file(path, "anno2070")
    same = {"money:2": 51200, "licences:2": 500, "stock:1:0:Tools": 40, "stock:1:2:Tools": 20}
    assert edits.write_beside(save, same).read_bytes() == path.read_bytes()


def test_a_row_the_save_does_not_have_is_refused(tmp_path: Path):
    save = container.open_file(fake_save2070(tmp_path / "w.sww", world=True), "anno2070")
    with pytest.raises(edits.CEditError, match="licences:3"):
        edits.write_beside(save, {"licences:3": 1})
    with pytest.raises(edits.CEditError, match="no such value"):
        edits2070.apply(savegame2070.read_bytes(save.data), {"items:1": 1})


def test_the_summary_lists_licences_goods_items_and_unlocks(tmp_path: Path):
    save = container.open_file(fake_save2070(tmp_path / "w.sww", world=True), "anno2070")
    s = summary.summarize(save)
    players = section(s, "Players").table
    assert [row[-1] for row in players.rows] == ["2,619"] and tr(players.headers[-1]) == "Licences"
    house = section(s, "Warehouses").table.rows[0]
    assert house[:3] == ["N_L13 (1)", "0", "200"] and house[3] == "BuildingModules: 40,000, Tools: 40,999"
    assert isinstance(house[3], records.CRef) and house[4].m_keys == (60002,)
    unlocks = section(s, "Items and upgrades of the players").table.rows
    assert unlocks[0][:2] == ["0", "60002, 60840"] and isinstance(unlocks[0][1], records.CRef)


class _Game:
    """An opened 2070 as ``CGameNames`` reads it: an empty asset index, the texts, a file tree with the goods table."""

    class m_layout:
        key = "anno2070"

    class m_index:
        m_by_guid: dict = {}

    class m_files:
        class tree:
            @staticmethod
            def read(path: str) -> bytes:
                table = "<ProductIconGUID><Tools><icon>2500001</icon></Tools></ProductIconGUID>"
                return table.encode() if path.endswith("properties.xml") else b"<x/>"

    @staticmethod
    def texts(language: str) -> dict[str, str]:
        return {"2500001": "Tools", "60840": "Wanted Person"}


def test_goods_and_items_are_named_from_the_games_texts():
    found = CGameNames(_Game, "english")
    assert (found.ware("Tools"), found.ware("Nothing")) == ("Tools", "")
    assert found.asset(60840) == "Wanted Person" and found.asset(1) == ""  # an item the asset index lacks
    cell = records.wares_ref([("Tools", 40999), ("Glass", 0)])
    assert found.resolve(cell) == "Tools 40" and str(cell) == "Tools: 40,999"
    assert found.resolve(records.wares_ref([("Odd", 2000)])) == "Odd 2"  # a good the game does not name: its tag
    assert found.resolve(records.guid_ref(60840, 1)) == "Wanted Person (60840), 1"


def test_the_names_are_applied_to_the_summary(tmp_path: Path):
    s = summary.summarize(container.open_file(fake_save2070(tmp_path / "w.sww", world=True), "anno2070"))
    names.apply(s, CGameNames(_Game, "english"))
    assert section(s, "Warehouses").table.rows[0][3].shown() == "BuildingModules 40, Tools 40"
