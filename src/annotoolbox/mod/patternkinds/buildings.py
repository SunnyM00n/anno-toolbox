"""The building kinds of the asset reference sheet: one kind per sort of building 117 has a comparable of.

Each kind picks 117's assets by template and name. The worked example of docs/reference/asset-patterns.md.
"""

from __future__ import annotations

from ..patternkind117 import SKind, SSelector

AREA = "buildings"

KINDS = (
    SKind(
        "building-production",
        AREA,
        "a factory: the Roman production buildings",
        (SSelector("Production", " Roman "),),
    ),
    SKind(
        "building-farm",
        AREA,
        "a farm with fields: the Roman production buildings that own field modules",
        (SSelector("Production Field", " Roman "),),
    ),
    SKind(
        "building-field",
        AREA,
        "a field module of a farm",
        (SSelector("ModuleField"),),
    ),
    SKind(
        "building-slot-factory",
        AREA,
        "a factory on a slot: a mine, a river or an oil field, a power plant or a special building on one",
        (SSelector("SlotFactoryBuilding7"),),
    ),
    SKind(
        "building-residence",
        AREA,
        "a home of a population level",
        (SSelector("ResidenceBuilding", " Roman "),),
    ),
    SKind(
        "building-public",
        AREA,
        "a public service building",
        (SSelector("PublicServiceBuilding", "^Public Roman "),),
    ),
    SKind(
        "building-wonder",
        AREA,
        "a wonder of a region",
        (SSelector("PublicServiceBuilding", "^Wonder "),),
    ),
    SKind(
        "building-institution",
        AREA,
        "a fire, police or hospital institution that sends units to incidents",
        (SSelector("CityInstitutionBuilding", "^Institution Roman "),),
    ),
    SKind(
        "building-warehouse",
        AREA,
        "a warehouse",
        (SSelector("Warehouse", "Roman 0[123]$"),),
    ),
    SKind(
        "building-kontor",
        AREA,
        "the harbor warehouse that founds a Kontor",
        (SSelector("HarborWarehouse", "Roman 0[123]$"),),
    ),
    SKind(
        "building-trader-harbor",
        AREA,
        "a third party's harbor: the trader's harbor warehouse that a profile owns",
        (SSelector("HarborWarehouse", r"Trader0\d"),),
    ),
    SKind(
        "building-harbor-yard",
        AREA,
        "a shipyard or an airport: a building that recruits units",
        (SSelector("RecruitmentBuilding", "^(Harbor Shipyard|Military Roman Barracks)"),),
    ),
    SKind(
        "building-repair",
        AREA,
        "the harbor repair crane",
        (SSelector("RepairCrane", "^Harbor Repair Crane Roman"),),
    ),
    SKind(
        "building-tower",
        AREA,
        "a defensive tower with attack elements",
        (SSelector("MilitaryTowerUnit", "^Military Roman Tower "),),
    ),
    SKind(
        "building-monument",
        AREA,
        "a monument and its construction stages",
        (SSelector("Monument"),),
    ),
    SKind(
        "building-ornament",
        AREA,
        "a decoration",
        (SSelector("OrnamentalBuilding"),),
    ),
    SKind(
        "building-street",
        AREA,
        "a street, a bridge or a quay-side road",
        (SSelector("Street", "^Street Roman |Bridge$"),),
    ),
    SKind(
        "building-quay",
        AREA,
        "a quay: the polygon object that makes a coast buildable",
        (SSelector("PolygonObject", "^Quay Roman"),),
    ),
    SKind(
        "building-work-area",
        AREA,
        "the work area of a slot building",
        (SSelector("WorkArea"),),
    ),
)
