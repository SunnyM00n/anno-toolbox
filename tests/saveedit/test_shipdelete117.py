"""The delete of one ship from a synthetic 117 save: the plan (what is removed, set to none, left and refused), the
written file read back (the ship and every reference it owned gone, the rest of the save as it was), and the refusals
(a ship at a harbor, in a group, referred to from a place the delete does not know)."""

from __future__ import annotations

import struct

import pytest
from tests.saveedit.saveeditfakes import (
    ITEM_A,
    META_A,
    META_B,
    SHIP_A,
    SHIP_B,
    SHIP_C,
    A,
    T,
    ship_data,
    ship_session,
    ships_save,
    u64,
)

from annotoolbox.formats import filedb, savegame117
from annotoolbox.saveedit import container, shipdelete117, ships117
from annotoolbox.saveedit.shipdelete117 import CLEARED, KEPT, REMOVED


def opened(path):
    save = container.open_file(path, "anno117")
    return save, {ship.object_id: ship for ship in ships117.read(save)}


def actions(planned) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for reference in planned.references:
        out.setdefault(reference.action, set()).add(reference.reason)
    return out


def test_the_plan_of_a_free_ship_removes_what_it_owns_and_leaves_what_the_game_leaves(tmp_path):
    save, ships = opened(ships_save(tmp_path))
    planned = shipdelete117.plan(save, ships[SHIP_A])
    found = actions(planned)
    assert not planned.refused
    assert found[REMOVED] == {
        "saves.ship_removed_object", "saves.ship_removed_unit", "saves.ship_removed_behaviour",
        "saves.ship_removed_item", "saves.ship_removed_effects", "saves.ship_removed_meta_object",
        "saves.ship_removed_route_place",
    }  # fmt: skip
    assert found[CLEARED] == {"saves.ship_cleared_last_attacker"}
    assert found[KEPT] == {"saves.ship_kept_attack_memory", "saves.ship_kept_message"}
    text = shipdelete117.describe(planned)
    assert text.index("Removed (7):") < text.index("Set to none (1):") < text.index("Left as they are")


def test_the_written_save_has_no_ship_and_no_reference_it_owned(tmp_path):
    path = ships_save(tmp_path)
    original = path.read_bytes()
    save, ships = opened(path)
    written = shipdelete117.write_beside(save, shipdelete117.plan(save, ships[SHIP_A]))
    assert written == path.with_name("s (edited).a8s") and path.read_bytes() == original
    after, left = opened(written)
    assert set(left) == {SHIP_B, SHIP_C}
    old, new = savegame117.read(path), savegame117.read(written)
    assert [part for part in savegame117.PARTS if old.docs[part] != new.docs[part]] == ["data.a7s"]
    data = filedb.read(new.docs["data.a7s"])
    entries = data.path("MetaGameManager/MetaGameObjectManager/MetaObjectMap").children
    metas = [entry.find("ID").data for entry in entries if entry.find("ID") is not None]  # the human's has none here
    assert u64(META_A) not in metas and u64(META_B) in metas
    route = data.path("MetaGameManager/SessionTradeRouteManager/RouteMap/#1")
    assert route.find("Ships").data == u64(META_B) and route.find("Name").data == "Jul - Sep".encode("utf-16-le")
    assert data.path("MetaGameManager/MetaEffectManager/LocalEffects").children == []
    assert data.path("MetaGameManager/NotificationSystem/ArchiveArray/Archive/#1/ObjectID").data == u64(SHIP_A)  # kept
    session = filedb.read(data.path("MetaGameManager/GameSessions/#1/SessionData/BinaryData").data)
    manager = session.find("GameSessionManager")
    units = manager.path("SessionUnitManager/UnitSystem")
    assert [unit.find("ID").data for unit in units.find("Units").children] == [
        u64(SHIP_B),
        u64(SHIP_C),
        u64(1 << 32 | 31),
    ]
    assert [b.find("m_ID").data for b in units.path("GroupBehaviorHandler/Behaviors").children] == [u64(501), u64(502)]
    assert manager.path("ItemSessionManager/ItemMap").children == []
    harbour = manager.path("AreaManagers/AreaManager_8577/AreaObjectManager/GameObject/objects/#1")
    assert harbour.path("Health/LastAttackerID").data == bytes(8)  # set to none
    assert units.path("AttackLocationHandler/UnitData").children[0].data == u64(SHIP_A)  # kept, as the game keeps it
    assert ITEM_A.to_bytes(8, "little") not in data.path("MetaGameManager/GameSessions/#1/SessionData/BinaryData").data


@pytest.mark.parametrize(
    ("ship", "reason"),
    [(SHIP_B, "saves.ship_refused_harbor"), (SHIP_C, "saves.ship_refused_group")],
)
def test_a_ship_at_a_harbor_or_in_a_group_is_refused_and_nothing_is_written(tmp_path, ship, reason):
    path = ships_save(tmp_path)
    save, ships = opened(path)
    planned = shipdelete117.plan(save, ships[ship])
    assert [ref.reason for ref in planned.refused] == [reason]
    with pytest.raises(shipdelete117.CShipDeleteError):
        shipdelete117.write_beside(save, planned)
    assert sorted(p.name for p in path.parent.iterdir()) == ["s.a8s"]  # the reserved name was given back


def test_a_reference_in_a_place_the_delete_does_not_know_is_refused_with_its_path(tmp_path):
    mystery = T("MysteryManager", T("Things", A("Thing", u64(SHIP_A))))
    save, ships = opened(ships_save(tmp_path, data=ship_data(ship_session(mystery))))
    refused = shipdelete117.plan(save, ships[SHIP_A]).refused
    assert [(ref.reason, ref.place) for ref in refused] == [
        ("saves.ship_refused_unknown", "session 3245: GameSessionManager/MysteryManager/Things/Thing")
    ]


def test_a_ship_travelling_to_another_session_is_refused(tmp_path):
    queued = T("MetaUnitManager", T("QueuedTransfers", T("#1", A("TargetGameObject", u64(META_A)))))
    save, ships = opened(ships_save(tmp_path, data=ship_data(ship_session(), queued)))
    assert [ref.reason for ref in shipdelete117.plan(save, ships[SHIP_A]).refused] == ["saves.ship_refused_travel"]


def test_a_transfer_of_the_ships_group_behaviour_is_refused_though_another_ship_is_its_target(tmp_path):
    queued = T(
        "MetaUnitManager", T("QueuedTransfers", T("#1", A("TargetGameObject", u64(999)), A("GroupID", u64(500))))
    )
    save, ships = opened(ships_save(tmp_path, data=ship_data(ship_session(), queued)))
    assert [ref.reason for ref in shipdelete117.plan(save, ships[SHIP_A]).refused] == ["saves.ship_refused_travel"]


@pytest.mark.parametrize(
    ("in_session", "ident"),
    [(True, ITEM_A), (False, ITEM_A), (False, 781 | 1 << 63)],
    ids=["item-in-session", "item-in-data", "module-effect-in-data"],
)
def test_an_item_or_module_effect_the_delete_removes_but_referred_to_elsewhere_is_refused(tmp_path, in_session, ident):
    mystery = T("MysteryManager", A("Thing", u64(ident)))
    session, extra = (ship_session(mystery), ()) if in_session else (ship_session(), (mystery,))
    save, ships = opened(ships_save(tmp_path, data=ship_data(session, *extra)))
    refused = shipdelete117.plan(save, ships[SHIP_A]).refused
    assert [(ref.reason, ref.place.split(": ")[1]) for ref in refused] == [
        (
            "saves.ship_refused_unknown",
            f"{'GameSessionManager' if in_session else 'MetaGameManager'}/MysteryManager/Thing",
        )
    ]


def test_a_number_like_the_ids_in_a_goods_storage_or_a_counter_is_no_reference(tmp_path):
    storage = T("AreaInfo", T("#1", T("AreaEconomy", A("StrgLrg", struct.pack("<QQ", 7, SHIP_A)))))
    counter = T("MetaProfileCounter", A("Value", u64(META_A)))
    save, ships = opened(ships_save(tmp_path, data=ship_data(ship_session(storage), counter)))
    assert not shipdelete117.plan(save, ships[SHIP_A]).refused


def test_deleting_from_a_save_without_its_world_state_is_refused_by_its_own_error(tmp_path):
    save, ships = opened(ships_save(tmp_path))
    planned = shipdelete117.plan(save, ships[SHIP_A])
    save.parts = [part for part in save.parts if part.m_name != "data.a7s"]
    with pytest.raises(shipdelete117.CShipDeleteError, match="no data.a7s"):
        shipdelete117.delete(save, planned)


def test_a_ship_no_longer_in_its_session_is_said(tmp_path):
    save, ships = opened(ships_save(tmp_path))
    gone = ships117.SShip(**{**ships[SHIP_A].__dict__, "object_id": SHIP_A + 99})
    with pytest.raises(shipdelete117.CShipDeleteError, match="not in session 3245"):
        shipdelete117.plan(save, gone)
