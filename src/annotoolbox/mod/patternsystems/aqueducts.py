"""The aqueduct and irrigation systems of the reference sheet: the water that is produced, distributed and consumed
(docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "aqueducts",
        "aqueducts",
        "Aqueducts: the feature, the producers, distributors and connectors, the slots, the ornamental aqueduct and "
        "the consumers",
        features=(
            SSelector("AqueductFeature"),
            SSelector("AqueductProducer"),
            SSelector("AqueductDistributor"),
            SSelector("AqueductConnector"),
            SSelector("AqueductProducerSlot"),
            SSelector("AqueductDistributorWithIrrigationSource"),
            SSelector("OrnamentalAqueductBuilding"),
        ),
        ui_features=(SSelector("ObjectmenuAqueduct"),),
        tags=(
            "AqueductConsumer",
            "AqueductConsumptionType",
            "AqueductConsumedWaterSupply",
            "AqueductConsumptionBuffEffect",
            "AqueductUpgrade",
            "AqueductConsumedWaterUpgrade",
            "AqueductWaterSupplyUpgrade",
            "NeedsAqueductConnection",
            "AqueductProducer",
            "AqueductDistributor",
            "AqueductSegment",
            "BuffAqueductConsumption",
            "BuffAqueductProduction",
        ),
        lua=(r"Aqueduct",),
        kinds=(),
        facts=(
            "One feature asset (AqueductFeature) holds the look and rules of the network: the height limits and their"
            " visualization, the water flow feedback, the sounds, the info layer icons (no water, paused, not connected) and"
            " the unlock that allows splitting; per skin it names the connector and its nodes.",
            "A network is three building templates: a producer (AqueductProducerSlot, the Roman and the Celtic basin, and"
            " AqueductProducer, the Egyptian basin), a distributor (AqueductDistributor 2, and the Egyptian"
            " AqueductDistributorWithIrrigationSource) and a connector (AqueductConnector, one per region); the connector"
            " names its source and distribution building (AqueductSegment).",
            "A building consumes water through AqueductConsumer (251: 137 production, 30 fields, 30 public services, 26"
            " slot factories, the embankments, the temples, the villas); the type is Optional (39, with a productivity buff:"
            " AqueductConsumptionBuffEffect) or Mandatory (6); 47 name a tech unlock that switches the consumption on.",
            "Buffs change it through AqueductUpgrade (every building buff carries the block): the water consumed and the water"
            " supply.",
            "A monument event can need a connection (MonumentEvent/NeedsAqueductConnection, 5); the ornamental aqueduct"
            " building (cDLC02 garden temple) is an account-unlocked ornament that consumes water.",
            "The object menu is one scene asset (ObjectmenuAqueduct) over the aqueduct data, scene data and scene object Lua"
            " classes and the connected-building class.",
        ),
    ),
    SSystem(
        "irrigation",
        "aqueducts",
        "Irrigation: the feature, the propagation sources (land and marsh), the consumers and the buffs",
        features=(
            SSelector("IrrigationFeature"),
            SSelector("IrrigationConsumer"),
            SSelector("IrrigationPropagationSource"),
            SSelector("IrrigationPropagationSource_Marsh"),
            SSelector("Canal"),
        ),
        tags=(
            "IrrigationUpgrade",
            "ModuleIrrigation",
            "IrrigationRequirement",
            "IrrigationSource",
            "IrrigationFertilizerType",
            "ConditionIrrigationPercentage",
            "BuffIrrigationCapacity",
        ),
        lua=(r"Irrigation",),
        kinds=(),
        facts=(
            "Irrigation is the Egyptian and Celtic counterpart of the aqueduct: one IrrigationFeature asset per region"
            " (Celtic, Egyptian) holds the empty and filled canal, the spreading rule (Euler distance, a number of ticks"
            " between spreads), the tile definitions, the canal flow feedback and the build and destroy confirmation"
            " popups; one of them names the marsh fertilizer.",
            "Water enters at a source: IrrigationPropagationSource (the Egyptian canal water source), its marsh twin"
            " (IrrigationPropagationSource_Marsh) and the Egyptian aqueduct distributor, which carries an IrrigationSource"
            " block (AutoWaterBaseTile names the tile it spreads).",
            "The consumer of the canal is IrrigationConsumer (the Egyptian canal well, a TileConnector of type Canal); the"
            " canal itself is four Canal assets (two Celtic, two Egyptian; two of them on marsh).",
            "A field takes part through ModuleIrrigation (33 polygon fields, 4 irrigated pastures; 10 fields need the"
            " Farmland irrigation requirement); buffs change it through IrrigationUpgrade (the block of every building"
            " buff).",
            "A diplomacy reason and an achievement ask for the irrigated share of an area (ConditionIrrigationPercentage).",
            "The panels read two Lua classes (the irrigation manager and the irrigation source property); the aqueduct's"
            " object menu shows the irrigation icon.",
        ),
    ),
)
