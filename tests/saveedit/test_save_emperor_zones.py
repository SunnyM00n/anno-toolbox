"""A reputation change across a zone border on synthetic saves (docs/formats/save-emperor.md, "A zone change"): the zone,
the old zone's effects ended and the new zone's started, the unlocks switched, what is refused, and the write through
the Saves app."""

from __future__ import annotations

import struct
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace

import pytest
from tests.saveedit.saveeditfakes import BOUNDS, CALIDUS, JULIA, A, T, enum, human, save_with, u32

from annotoolbox.formats import filedb, savegame117
from annotoolbox.saveedit import container, edits, emperor117, emperoredit, emperorzones

Z = emperor117.SZoneEffects
ZONES = (Z((1001,), (501, 502)), Z((1002,), (503,)), Z((), (504,)), Z((1003,), (504, 505)), Z((1004,), (504, 505, 506)))
SCOPES = {1001: "Meta", 1002: "Meta", 1003: "Meta", 1004: "Meta"}
RULES = emperor117.SRules({CALIDUS: "same", JULIA: "same"}, BOUNDS, {CALIDUS: ZONES, JULIA: ZONES}, SCOPES)
ALL = sorted({g for z in ZONES for g in z.unlocks})
BIT = 1 << 63


def test_a_started_effect_without_a_guid_is_a_reason_not_a_type_error():
    found = {7: emperorzones._SEffect(None, None, 41), 8: emperorzones._SEffect(None, 1001, 41)}
    reason = emperorzones._check_as_left([7, 8], [], found, {}, 41, Z((1001, 1002), ()), [])
    assert "not the zone's" in reason


def effect(guid: int, ident: int, target: int) -> filedb.STag:
    return T("#1", A("Guid", u32(guid)), A("Id", struct.pack("<Q", ident)), A("TargetParticipant", u32(target)),
             T("EndTimestamp"), T("Scope", T("value", A("id", struct.pack("<H", 12)))))  # fmt: skip


def lock(guid: int, value: int = 0) -> list:
    return [A("#32768", u32(guid)), T("#1", T("value", T("value", A("value", u32(value)))))]


def standing(reputation: int, zone: int, ident: int | None) -> filedb.STag:
    """A record as ``zone`` leaves it: its started effect (``ident``) and its unlocks."""
    started = struct.pack("<Q", ident) if ident is not None else b""
    return T("#1", A("CurrentReputation", struct.pack("<i", reputation)),
             enum("ActiveZone", None if zone == emperor117.CASUAL else zone), T("SpecialState"),
             A("StartedEffects", started), A("UnlockedAssets", struct.pack(f"<{len(ZONES[zone].unlocks)}I", *ZONES[zone].unlocks)),
             T("ActiveEmperorQuest"), A("NextEmperorQuestTimestamp", bytes(8)))  # fmt: skip


def zone_doc(kept: tuple[int, ...] = (), next_index: int = 0x20, scope_entry: bool = True) -> bytes:
    """``data.a7s`` with Calidus' book: the player in the Unruly zone at -40 (effect 0x10), rival 31102 in the
    Casual zone at 10; the effect manager and both participants' unlock state as their zones left them, but the
    player's ``kept`` assets in the state 2 (unlocked and kept, which no zone asset of the game was seen in)."""
    book = [A("#32768", u32(41)), standing(-40, 1, BIT | 0x10), A("#32768", u32(31102)), standing(10, 2, None)]
    meta = T("MetaEmperor", T("ReputationMap", *book), T("PendingEmperorChangeDecision"), A("PossibleConsuls", b""))
    objects = [human(), T("#1", A("guid", u32(CALIDUS)), T("MetaParticipant"), meta),
               T("#1", A("guid", u32(JULIA)), T("MetaParticipant"), T("MetaEmperor", T("ReputationMap")))]  # fmt: skip
    effects = [effect(77, BIT | 0x05, 41), effect(1002, BIT | 0x10, 41)] if scope_entry else []
    manager = T("MetaEffectManager", A("NextEffectIndex", struct.pack("<Q", next_index)), T("Effects", *effects))
    locks_41 = [x for g in ALL if g not in ZONES[1].unlocks for x in lock(g, 2 if g in kept else 0)]
    locks_rival = [x for g in ALL if g not in ZONES[2].unlocks for x in lock(g)]
    data = T("Data", A("#32768", u32(41)), T("#1", T("LockState", *lock(9999, 1), *locks_41)),
             A("#32768", u32(31102)), T("#1", T("LockState", *locks_rival)))  # fmt: skip
    root = T("MetaGameManager", T("MetaGameObjectManager", T("MetaObjectMap", *objects)),
             T("ParticipantManager", A("ActiveEmperor", u32(CALIDUS))), manager,
             T("ParticipantUnlockManager", T("UnlockData", data)),
             T("QuestManager", T("CampaignHandler", T("ActiveChapter"))))  # fmt: skip
    return filedb.write(T("", root))


def seen(doc: bytes, who: int) -> dict:
    """What a zone leaves, read back from the whole document (``filedb.read``, not the scan the module uses)."""
    mgr = filedb.read(doc).find("MetaGameManager")
    book = mgr.path("MetaGameObjectManager/MetaObjectMap").children[1].path("MetaEmperor/ReputationMap").children
    rec = next(v for k, v in zip(book[::2], book[1::2], strict=True) if k.u32() == who)
    data = mgr.path("ParticipantUnlockManager/UnlockData/Data").children
    locks = next(v for k, v in zip(data[::2], data[1::2], strict=True) if k.u32() == who).find("LockState").children
    zone = rec.path("ActiveZone/id")
    return {
        "reputation": struct.unpack("<i", rec.find("CurrentReputation").data)[0],
        "zone": None if zone is None else struct.unpack("<H", zone.data)[0],
        "started": [hex(i) for i in struct.unpack(f"<{len(rec.find('StartedEffects').data) // 8}Q", rec.find("StartedEffects").data)],
        "unlocked": list(struct.unpack(f"<{len(rec.find('UnlockedAssets').data) // 4}I", rec.find("UnlockedAssets").data)),
        "effects": [(e.find("Guid").u32(), hex(struct.unpack("<Q", e.find("Id").data)[0]), e.find("TargetParticipant").u32())
                    for e in mgr.path("MetaEffectManager/Effects").children],
        "next": hex(struct.unpack("<Q", mgr.path("MetaEffectManager/NextEffectIndex").data)[0]),
        "locked": sorted(k.u32() for k in locks[::2] if k.u32() in ALL),
    }  # fmt: skip


def test_down_a_zone_ends_its_effect_starts_the_new_one_and_switches_the_unlocks():
    doc = zone_doc()
    out = emperorzones.set_reputation(doc, 41, -80, RULES)
    assert seen(out, 41) == {
        "reputation": -80, "zone": 0, "started": [hex(BIT | 0x20)], "unlocked": [501, 502],
        "effects": [(77, hex(BIT | 0x05), 41), (1001, hex(BIT | 0x20), 41)], "next": "0x21",
        "locked": [503, 504, 505, 506],
    }  # fmt: skip
    rival = ("reputation", "zone", "started", "unlocked", "locked")
    assert [seen(out, 31102)[k] for k in rival] == [seen(doc, 31102)[k] for k in rival]  # the rival's stay


def test_into_the_casual_zone_the_zone_is_left_out_and_no_effect_runs():
    out = emperorzones.set_reputation(zone_doc(), 41, 0, RULES)
    got = seen(out, 41)
    assert got["zone"] is None and got["started"] == [] and got["unlocked"] == [504]
    assert (
        got["effects"] == [(77, hex(BIT | 0x05), 41)]
        and got["next"] == "0x20"
        and got["locked"] == [501, 502, 503, 505, 506]
    )
    assert emperor117.read(out).standing(41).zone == emperor117.CASUAL


def test_out_of_the_casual_zone_the_zone_is_written_and_shared_unlocks_stay():
    out = emperorzones.set_reputation(zone_doc(), 31102, 60, RULES)
    got = seen(out, 31102)
    assert got["zone"] == 3 and got["unlocked"] == [504, 505] and got["locked"] == [501, 502, 503, 506]
    assert got["effects"][-1] == (1003, hex(BIT | 0x20), 31102) and got["next"] == "0x21"


def test_a_change_within_the_zone_is_still_four_bytes():
    doc = zone_doc()
    out = emperorzones.set_reputation(doc, 41, -55, RULES)
    assert len(out) == len(doc) and seen(out, 41) == {**seen(doc, 41), "reputation": -55}


def test_zone_after_zone_every_step_leaves_what_its_zone_leaves():
    doc = zone_doc()
    for value, zone in ((-80, 0), (0, 2), (-40, 1), (90, 4), (60, 3)):  # down from Challenge: Effort up to 70
        doc = emperorzones.set_reputation(doc, 41, value, RULES)
        got = seen(doc, 41)
        assert got["unlocked"] == list(ZONES[zone].unlocks) and len(got["started"]) == len(ZONES[zone].effects)
        assert got["locked"] == [g for g in ALL if g not in ZONES[zone].unlocks]
        assert emperor117.read(doc).standing(41).zone == zone
    assert [e[0] for e in seen(doc, 41)["effects"]] == [77, 1003]  # one zone effect at a time


@pytest.mark.parametrize(
    ("doc", "rules", "message"),
    [
        (zone_doc(kept=(501,)), RULES, "an asset the new zone unlocks has a lock state"),
        (zone_doc(scope_entry=False), RULES, "started effects are not the zone's"),
        (zone_doc(next_index=0x08), RULES, "next index is not above"),
        (zone_doc(), emperor117.SRules(RULES.emperors, BOUNDS, {}, SCOPES), "no zone configuration"),
        (zone_doc(), emperor117.SRules(RULES.emperors, BOUNDS, RULES.zones, {**SCOPES, 1001: "Area"}), "scope Area"),
    ],
    ids=["kept unlock", "effect missing", "low next index", "no zones", "not meta"],
)
def test_a_zone_change_the_save_does_not_show_as_known_is_refused(doc, rules, message):
    with pytest.raises(emperor117.CEmperorError, match=message):
        emperorzones.set_reputation(doc, 41, -80, rules)


def test_the_zones_effects_unlocks_and_scopes_come_from_the_games_assets():
    def asset(template: str, body: str) -> ET.Element:
        return ET.fromstring(f"<Asset><Template>{template}</Template><Values>{body}</Values></Asset>")

    def zone(name: str, effects: tuple, unlocks: tuple) -> str:
        e = "".join(f"<Item><Effect>{g}</Effect></Item>" for g in effects)
        u = "".join(f"<Item><Asset>{g}</Asset></Item>" for g in unlocks)
        return f"<{name}><ZoneEffects><ActiveEffects>{e}</ActiveEffects><AssetUnlocks>{u}</AssetUnlocks></ZoneEffects></{name}>"

    config = "".join(zone(n, z.effects, z.unlocks) for n, z in zip(emperor117.ZONES, ZONES, strict=True))
    bounds = "".join(
        f"<{n}><ZoneLowerBound>{a}</ZoneLowerBound><ZoneLowerInnerBound>{b}</ZoneLowerInnerBound>"
        f"<ZoneUpperInnerBound>{c}</ZoneUpperInnerBound><ZoneUpperBound>{d}</ZoneUpperBound></{n}>"
        for n, (a, b, c, d) in zip(emperor117.ZONES, BOUNDS, strict=True)
    )
    elements = {
        CALIDUS: asset(emperoredit.EMPEROR_TEMPLATE, f"<Emperor><ZoneConfiguration>{config}</ZoneConfiguration></Emperor>"),
        38180: asset("ReputationFeature", f"<ReputationFeature><ReputationZones>{bounds}</ReputationZones></ReputationFeature>"),
        **{g: asset("Effect", "<Effect><EffectScope>Meta</EffectScope></Effect>") for g in (1001, 1002, 1003)},
    }  # fmt: skip
    index = SimpleNamespace(
        m_by_guid={g: SimpleNamespace(guid=g, template=e.findtext("Template")) for g, e in elements.items()},
        element=elements.__getitem__,
    )
    rules = emperoredit.rules_from_index(index)
    assert rules.zones[CALIDUS] == ZONES and rules.scopes == {
        1001: "Meta",
        1002: "Meta",
        1003: "Meta",
    }  # 1004: no asset


def test_the_saves_app_writes_a_zone_change_beside_the_original(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(emperoredit, "rules_of", lambda _settings: RULES)
    save = container.open_file(save_with(tmp_path, zone_doc()), "anno117")
    dest = edits.write_beside(save, {"reputation:41": -80})
    assert seen(savegame117.read(dest).docs["data.a7s"], 41)["zone"] == 0
