# System patterns for Anno 117

[The asset patterns](asset-patterns.md) say which blocks the assets of one kind carry. This page says what each of Anno
117's systems is as a whole: the assets that are the system's own, the blocks and fields of other assets that take part,
what links to what, and the Lua classes its panels read. Use it to shape a new asset after the right system, and to find
every place a change has to reach.

Every fact is read from the installed game's asset list, its templates and the Lua interface list
([the Lua API list](../formats/lua-api.md)). The counts are the install's assets. Nothing here says what the engine does
beyond what the data holds.

## What a system file holds

A system is not a kind: it spans kinds and templates. Its stored file is plain JSON, written from the installed game with
the build recorded, and holds:

| Part | What |
|---|---|
| `features` | the system's own assets: the configuration, balancing and feature assets, and the assets of its templates. Each group has its template, an optional name pattern, its count, three example GUIDs and names, the property blocks it carries, its links (what a field points to: an asset by template, a file, a text line) and its enum fields |
| `ui_features` | the scene assets that show the system (an object menu scene, a panel scene), in the same shape |
| `participants` | the blocks and fields of other assets that take part, by tag: how many assets carry it, on which templates, at which paths (a list item is `*`), the values it holds and the links under it |
| `lua` | the Lua classes its panels read, with their field and method counts |
| `kinds` | the asset kinds of the asset patterns that belong to it |
| `facts` | plain statements read from the data |

The command is the one of the asset patterns:

```
anno-toolbox patterns 117 show   --system NAME
anno-toolbox patterns 117 update --src <install> --system NAME
anno-toolbox patterns 117 check  --src <install> --system NAME
```

`check` prints what drifted (a feature group or a Lua class new or gone, a tag on a new template or gone from one, a
changed asset count) and exits 1, which is how a game update shows. The systems below are the 28 stored from the install
`zz_patchfiles_302.rda`. The Toolbox lists them in its navigator, each with its templates, asset counts and the section
of this page.

## Incidents

An incident is an asset of one of four templates, and a building takes part through one block.

- **Own assets (12 groups):** `GeneralIncidentConfiguration` (1), `FireIncident` (131), `RiotIncident` (130),
  `IllnessIncident` (127), `TremoreIncident` (4), `IncidentInfection` (8), `IncidentCounterMeasure` (96),
  `IncidentResolverUnit` (6), `IncidentResolverFeedbackObject` (1), `StandaloneIncidentEffectConfiguration` (30), and the
  volcano: `VolcanoEruptionManagerBalancing` (1) with its `VolcanoPhase` assets (5: inactive, prelude, eruption).
- **Taking part:** `IncidentInfectable` on 333 buildings (137 `Production`, 30 `Production Field`, 30
  `PublicServiceBuilding`, 26 `SlotFactoryBuilding7`, the residences, the recruitment buildings, ...: heat values per
  incident kind, a destruction score, the tremor numbers), `IncidentResolver` on the city institutions (6
  `CityInstitutionBuilding` and 3 marsh ones), `IncidentInfectableUpgrade` on 1,682 buffs and the infections,
  `IncidentEffectConfiguration`, `IncidentParticipantConfig` (the rival and the human), `ResolverResolveDurationUpgrade`
  on 7 buffs and the `Tremors` fields (on the buildings' infectable block and on the city status).
- **Lua:** 13 classes (the area, meta and global incident managers, the object menu's institution data, the HUD's major
  incident data, the infectable property), among them the volcano's.
- **For an extension:** to add an incident kind, write the asset of the template of its sort and name its infection
  (`Incident/Infection`); to make a building catch it, write its `IncidentInfectable`; to resolve it, an
  `IncidentResolver` with the unit (the template has no default for it).

## Faith

- **Own assets:** one balancing asset `ReligionBalancing` (the patrons list, the devotion rate by devotion reached, the
  thresholds of the dominant patron, of a wonder and of a ritual, the time per belief step), 11 `Patron` assets, the
  temples (`PublicServiceRitualBuilding`, 3), 6 `ReligionObjectiveComponent`s and the two scenes of the panel
  (`ReligionScene`, `ObjectMenuReligionScene`).
- **Belief is an attribute**, a key in the attribute blocks of other assets: 39 needs give it
  (`Need/NeedAttributes/Belief`), 133 buffs add it (`BuildingUpgrade/AdditionalAttributes/Belief`), 27 area buffs bonus
  it, and the city status reads it (`CityStatus/AttributeEffects{Roman,Mixed,Regional}/Belief`, 99 each); the belief's
  festivals are a list (`Festivals/*/Festival`, 21).
- **Devotion** is a milestone list of each `Patron` (242 entries) and a counter (`PlayerCounterConfig`); a quest, an
  achievement, a diplomacy reason and an item boost ask for a dominant patron (`ConditionDominantPatron`, 29).
- **Lua:** 17 classes (the area and meta religion managers, the governor's domain data, the object menu's religion data
  and scene object, the deity buttons and pins).

## Festivals

- **Own assets (4 groups):** `FestivalFeature` (1: the lists of festivals per region and attribute, one festival per
  patron, the Colosseum's and the Hippodrome's, the three notifications), `Festival` (21: duration, feedback duration,
  effects, item reward pool, a decision, a parade), `FestivalDecision` (23, a `Decision` with a governor request) and
  `Parade` (22: segments, the buildings it may start from, a decoration). No scene of its own: the banner is drawn from
  Lua data.
- **Taking part:** `Festivals` lists (18, on the feature, per region and attribute, 108 festival links),
  `AreaFestivalAttributeUpgrade` on 271 area buffs, `PreventFestivals` on the volcano's phases (3), `ActionStartFestival`
  in a quest sequence, `ConditionFestivalActive` on an item boost, `AutoAcceptFestivals` in the account settings,
  `ParadeTrainConfig` on the feedback descriptions (3).
- **Lua:** 3 classes (the area festival manager, the banner data, a virtual space).
- **For an extension:** a festival is a `Festival` asset linked from the `FestivalFeature` list of its attribute (and
  region); give it a `FestivalDecision` and a `Parade` (`ParadeFeedback`); a patron's own festival goes into
  `DeityFestivals` (faith).

## Romanization

- **Own assets:** none besides the choice scene `RomanizationChoiceScene` (1: per region the first choice, its cards, their
  benefits). The system is data on others.
- **Taking part:** the `Romanization` block (101 assets: `RomanizationType` Roman or Regional, `RomanizationValue`) on 30
  public services, 29 mini institutions, 14 residences, the towers and gates, 3 temples and aqueduct slots and
  distributors; a residence's `RomanizationUpgradeType`; a patron's `RomanizationType` and `RomanizationValuePerDevotion`
  (8, 0.1); `Region/IsRomanizationActive` (2 regions); `ConditionRomanization` (26: quest triggers, diplomacy reasons,
  item boosts, an achievement).
- **Lua:** 8 classes (the manager, the governor's domain data, the scene data and object, the regional choice card, the
  property block).

## Aqueducts and irrigation

Two systems.

- **Aqueducts, own assets:** `AqueductFeature` (1), the producers (`AqueductProducerSlot` 2, `AqueductProducer` 1), the
  distributors (`AqueductDistributor` 2, `AqueductDistributorWithIrrigationSource` 1), the connectors
  (`AqueductConnector` 3, one per region, naming source and distribution building), `OrnamentalAqueductBuilding` (1) and
  the scene `ObjectmenuAqueduct`.
- **Taking part:** `AqueductConsumer` on 251 buildings (type Optional 39, Mandatory 6; a productivity buff and a tech
  unlock), `AqueductUpgrade` on every building buff (1,682), `NeedsAqueductConnection` on 5 monument events.
- **Irrigation, own assets:** `IrrigationFeature` (2), `IrrigationPropagationSource` (1) and `_Marsh` (1),
  `IrrigationConsumer` (1), `Canal` (4). **Taking part:** `ModuleIrrigation` on 37 fields and pastures,
  `IrrigationUpgrade` on every building buff, `ConditionIrrigationPercentage`, an `IrrigationSource` block on the Egyptian
  aqueduct distributor.
- **Lua:** 9 aqueduct classes, 2 irrigation classes.
- **Finding:** the aqueduct and the irrigation meet in the Egyptian distributor, which is both; Romanization sits on the
  aqueduct slots and distributors as well.

## Research and techs

- **Own assets:** `Tech` (249, 30 of them marked Roman or Celtic), `TechCategory` (6, each lists its techs), one
  `TechsFeature` (the category order, three notifications), the unlock assets: `TechFeatureUnlock` (50, the lines a part
  of a feature shows in the tree), `FeatureUnlock` (109, a trigger over `Locked`), `UnlockableAsset` (295),
  `UnlockableAssetNamed` (26), `UnlockNextList` (7), `UiConfigUnlock`, and the scenes `TechTreeScene` and
  `NeedsUnlockNotificationScene`.
- **A lock** is the `Locked` component: a tech, a `TechFeatureUnlock` and an `UnlockableAsset` carry it. A `FeatureUnlock`
  holds the conditions (a researched tech, the population by level, another unlock) and the action `ActionUnlockAsset`
  (or `ActionLockAsset`).
- **Taking part:** `Tech/KnowledgeNeeded` (211), `TechResearchableTrigger` (81), `TechVisibilityTrigger` (38), the list
  `Tech/Rewards/Unlocks`; `ConditionTechResearched` (144 assets: achievements, feature unlocks, triggers, objectives) and
  `ConditionUnlocked` (244); `ActionUnlockAsset` (464: sequences, triggers, feature unlocks); `RequiredUnlock` on 542
  diplomacy reasons and `UnlockToActivateConsumption` on 47 consumers; `TechHandler` on every participant; the
  `Knowledge` attribute (buildings, needs, buffs, the city status).
- **Lua:** 35 classes (the tree's scene and its data, the unlock manager, the tech handler, the need unlock
  notification).
- **Finding:** `StateChecker` is a quest component with no tech or unlock condition; it belongs to the quests. For an
  extension: to gate something, write an `UnlockableAsset` (or a `FeatureUnlock` that switches it on a condition) and name
  it where the thing asks (`ConditionUnlocked`, `RequiredUnlock`); a new tech is a `Tech` listed in a `TechCategory`.

## Diplomacy

- **Own assets:** `DiplomacyBalancing` (1: the actions by name, the states and sub-states, the notifications, the alliance
  names and icons), the actions in ten templates (`DiplomacyTreatyAction` 6, `...BreakAction` 3, `...RenewAction` 2,
  `...WarAction` 2, `DiplomacyActionGift` 3, `...LoanAction` 6, `...RansomAction` 1, `...SubjugationAction` 2,
  `...SpecialAction` 5, `DiplomacyActionGroup` 4), `DiplomacyReason` (1,217), the impacts `DiplomacyImpactTendency` (975),
  `...ReputationCost` (70) and `...MoneyCost` (4), `DiplomacyConversation` (69), `DiplomacyParticipantGroup` (17),
  `UIConfigDiplomacy`, `ReputationFeature`, and the scenes `DiplomacyScene`, `WarDeclarationScene`, `ReputationScene`.
- **How a relation moves:** a reason has one of eight reason types (quest condition 591, composition 320, action resolved
  118, always true 83, treaty 55, ladder 14, participant 11, game event 3), says whom it is checked against (human, second
  party, third party) and may need an unlock; an impact holds a value per action name (`RequestTradeTreaty`,
  `RequestAllianceTreaty`, `DeclareWar`, `MakePeace`, ...). A treaty action names the state it leads to, the states it
  starts from, the governor decision that accepts it and an optional unlock trigger.
- **Taking part:** `Diplomacy` and `DiplomacyMessages` on the participants (19 and 5), `ConditionDiplomacyState` (192:
  functions, story lines, item boosts, reasons), `ActionForceDiplomacyRelation`, `ActionExecuteDiplomacyAction`,
  `RequiredDiplomacyState` on a participant's message reactions, the rival's `DefendAlly`. `Diplomacy` is also a currency
  in the traders' reroll costs: the path tells them apart.
- **Lua:** 39 classes (the manager, the action, impact and relation handlers, the scene data of the panel and its tabs, the
  participants' data, the reputation scene).
- **Finding:** `DiplomacyImpactMoneyCost` is the economy system's row too (money cost of an action); the diplomacy
  actions can be gated by a `TechFeatureUnlock` (`UnlockTrigger`: 4 of the actions), so research switches them.

## Trade routes

- **Own assets:** `TradeRouteFeature` (1: the 16 warnings, the default names, the ship to rent, the session lines),
  `PassiveTradeFeature` (1, named TradeBalancing: the blocks `GenericTradeFeature`, `PassiveTradeFeature`,
  `ActiveTradeFeature`), `PassiveTradeAllGoods` (1), `TradeBuilding` (3 harbor piers: building type Warehouse, GUI type
  TradePier), `UiConfigActiveTrade`, `KontorFeature`, and the scenes `TradeRouteScene`, `ObjectMenuTradePier`,
  `TransferGoodsScene`.
- **No asset is a route:** a route is the player's data in the session (the Lua class `CSessionTradeRoute`, the route
  manager). The assets give what every route shares: the warnings, the names, the rent ship, the piers.
- **Taking part:** `TradeRouteVehicle` on 15 naval units (with `TradeShipPoints`), `TradeShipUpgrade` on 118 ship buffs
  (11 with `ActiveTradePriceInPercent`), `Trader` on the third parties and the pirate (`ItemTrader` 7, `ShipTrader` 3,
  `GoodsTrader` 1, budgets per difficulty, duty slots and ship presets, reroll costs, offered goods with unlock
  conditions), `AreaPassiveTradeUpgrade` on 271 area buffs, `TradePrice` on 505 items, `ConditionTradeRouteCount` (21:
  item boosts, achievements, triggers, functions) and its filters, the difficulty's trader budget, stock, refill rate and
  prices (`DifficultyBalancing`, `DifficultySetup`), the rival's `TradeRules`.
- **Lua:** 90 classes (the route manager and its data, the active trade's scene data and exchange data, the passive trade
  controller and data, the trade pier, the ship's trade data, the sector project's route views).
- **Finding:** the active trade's embargo, better-price and reroll gates are `UnlockableAssetNamed` assets that the
  `PassiveTradeFeature` names, so research and quests switch them (see research and techs); the trader's offered goods and
  item slots ask `FeatureUnlock`s the same way.

## The military, land and naval

- **Own assets (24 groups):** the troops and ships (`LandUnit` 12, `NavalUnit` 15, `UnitEquivalence` 24), the damage rules
  (`AttackType` 11, `AttackModifier` 4), the weapon elements (`DetachedElement` 12 for a soldier, `LinkedElement` 7 for a
  ship module, tower or harbor weapon), the ships' parts (`ShipConfiguration` 182, `ShipModule` 18, `ShipModuleConfig` 1,
  `ShipModuleBuffData` 4), the buffs (`TroopBuff` 30, `ShipBuff` 118, `DefenseBuildingBuff` 34), the buildings
  (`RecruitmentBuilding` 13, `UnitCamp` 9, `MilitaryTowerUnit` 9 and its spawner 4, `MilitaryWall` 22, `MilitaryGate` 2), the
  AI's `MilitaryAssetGroup` 48 and `GlobalMilitaryAIBalancing`, `UnitFeature` (the attack behavior table per defender type,
  line of sight, morale) and `UnitStatusEffect`. Scenes: the unit, recruitment, defensive building, ship modules, unit
  banner and military takeover scenes.
- **Combat is data in the elements:** an element's `AttackBehaviors` (melee, range, torch, charge) name an `AttackType` and
  an `AttackModifier` (88 behaviors on 12 + 7 elements); `ArmorType` (light, medium, heavy) sits on the soldier elements and
  the modifier's `ArmorPiercingType` answers it.
- **Recruitment:** a `Recruitment` block (15 assets: 13 buildings and 2 villas) lists `AssemblyOptions`; an entry's `Vehicle`
  is a `ShipConfiguration` (shipyards) or a `LandUnit` (barracks and the like). `RecruitmentUpgrade` is how 1,690 buffs and
  infections change it.
- **A ship is a hull and modules:** `ShipModuleOwner` on every naval unit (12 with `ShipModulesConfig`), a configuration's
  `ShipHullGUID` and `ShipModules` (164), a module's `ShipModuleType` (16).
- **Counted by the AI:** `MilitaryScoreRating` (83 assets, with `MilitaryDefensePoints` on towers), `DefenseByAIFactor` (58)
  and the participants' `MilitaryAI` and `NavalMilitaryAI` (12 each; `AttackTargetPrio`, `MilitaryStrengthRatio`).
- **Lua:** 42 classes (the land combat and wall managers, the object menu's unit, ship, recruitment and camp data, the
  governors bar's land combat data, the construction menu's ship and unit data, the macro map's markers, the takeover
  scene).
- **For an extension:** a new troop is a `LandUnit` plus a `DetachedElement` for its soldier and a recruitment entry; a new
  ship is a `NavalUnit` with a `ShipConfiguration` list and modules, and `ShipModuleConfig` places them.

## Seasons and weather

- **Own assets (4):** `Season` (2: DrySeason and FloodSeason), `SeasonPool` (1: the seasons in order, a start season and its
  duration, `LoopAfterLastSeason`), `SeasonFeature` (1: `SeasonConfig` with the default pool and whether rivers are
  adjusted) and `WeatherFeature` (1, only an empty `WindFeature` block in this build).
- **A season** holds its duration, its `Ambients` (assets with a blend duration and start offset), its `SeasonEffects`
  (effect assets per affected profile), the river height and the time to change it, a `GlobalIncidentType` and an
  activation notification. A region takes part through `Region/SeasonConfig`; a story line can start the cycle
  (`ActionEnableSeasonCycle`, 4).
- **The volcano's phases share the shape** (their assets are the incidents system's): `EnvironmentSettings` with `Ambients`,
  a `PhaseFadeInAmbient` and an `EnvironmentEffect` with `RainDensity`, and a `GlobalIncidentType`. The same fields are the
  way data sets the sky, the rain and the sound of a session.
- **The wind** is not a weather asset: it is the `Movement/Wind` block of the ships (speed factors at favourable and
  unfavourable wind; 5 naval units) and the ship buffs' wind angle and wind impact fields (`MovementUpgrade`, 10 and 12
  buffs).
- **Panels:** none of its own. The governors bar names an info tip (`SeasonInfotipGuid`), the area productivity scene the
  embankment texts. **Lua:** 5 classes (the season manager and its virtual space, the weather manager, the shop's seasons).
- **Open:** how the engine picks the ambient by season is not read from data.

## Workforce and city status

Two systems.

- **Workforce (own asset: `UIConfigWorkforce`, the display order of 14 workforces and a text style).** A workforce is a
  `Product` with `IsWorkforce` (14); a `PopulationLevel` carries `ConnectedWorkforce` and `PopulationToWorkforceFactor`
  (0.1 to 0.5). A building asks for it as an entry of its `Maintenance/Maintenances` list; buffs change it
  (`WorkforceModifierInPercent` 32, `WorkforceMaintenanceFactorUpgrade` 87, `AdditionalWorkforces` 20, `ReplaceWorkforce`
  15) and 31 area buffs add workforce to an area. The economy feature holds the shortage thresholds, the player counters
  the totals, and the unit feature's morale has a `LowWorkforce` threat. **Lua:** 3 classes (the area workforce manager,
  the workforce map).
- **City status (own assets: `CityStatus`, 105).** A level sets three attribute-effect sets (`AttributeEffectsRoman`,
  `Mixed`, `Regional`: belief, fire safety, happiness, health, knowledge, prestige), an `IncidentInterval` (disease, fire,
  inferno, plague), an `AssemblySeatPrice` and a `MilitaryTakeoverResilience`. The economy feature lists them per region
  (Roman, Celtic, Egyptian). Readers: triggers, achievements and story lines (`ConditionCityStatus`, 27), the visitors'
  delivery time by level (36), the difficulty's incident interval and minimum status, and the notifications. **Lua:** 2
  classes (the banner and notification data).

## Population and needs

- **Own assets:** `PopulationLevel` (14: Roman 4, Celtic 3, Roman-Celtic 2, Egyptian 3, Greco-Roman 2) with its
  participant, tier, `ConnectedWorkforce` and `PopulationToWorkforceFactor`; `PopulationGroup7` (3, one per region, the list
  of its levels); `ResidenceBuilding` (14); `Need` (151); the one `NeedCategoryConfig` (six categories) and the one
  `NeedAttributeFeature` (the attributes' icons, texts, the prestige limit). **Scenes:** `UIConfigPopulation`,
  `ObjectmenuResidenceScene`, `NeedsUnlockNotificationScene`.
- **A residence** names its level (`Residence7/PopulationLevel`), its needs (`Residence7/NeedsList`: items that link a
  `Need` asset, 307, and give a consumption rate, `NeedConsumptionRate`, 221) and the thresholds that upgrade it
  (`UpgradeThreshold`: Public, Food, Fashion).
- **A need** names its good (`NeedProduct`), its category (`NeedCategoryType`, 124 needs), its supply weight and the
  attributes it gives (`NeedAttributes`: Population 71, Money 98, Prestige 50, Happiness 49, Belief 39, Health 35,
  Knowledge 31, FireSafety 21). The same attribute keys are in the buffs' blocks and in the city status (see faith).
- **Taking part:** 106 building buffs change a residence's needs (`ResidenceUpgrade/NeedProvidedNeedAttributes`,
  `AdditionalNeedAttributes`, `ChangeNeedAttributesOf`), 60 provide a need (`ProvidedNeedUpgrade`), 8 raise the demand
  (`AdditionalNeedsDemand`), 271 area buffs bonus attributes (`AreaNeedAttributeBuff`), two regions unlock the residence
  upgrades (`RomanResidenceUpgradeUnlock`, `RegionalResidenceUpgradeUnlock`). Readers: the conditions of quests, diplomacy
  reasons, triggers and achievements (`ConditionNeedAttributeCounter` 130, `ConditionNeedCategoryFulfillment` 58,
  `ConditionNeedFulfillment` 46, `ConditionQuestNeedCategoryFulfillment` 29, `ConditionNeedTrend` 7) and the sequences'
  random pool entry that waits for an unlocked need (`EntryNeedsToBeUnlocked`).
- **Lua:** 24 classes (the area population, need-attribute, need-unlock and residence-consumption managers, the object
  menu's residence data, the need progress, effect and category data, the unlock notification).
- **For an extension:** to add a need, write a `Need` asset (good, category, attributes) and list it in the `NeedsList` of
  the residences that ask for it; the categories are the six of the config (whether one can be added is not read from
  data).
- **Open:** what decides a need's rate between the residences' items and the difficulty's `NeedConsumption` is not read
  from data.

## Production

- **Own assets (16 groups):** the factory buildings by template (`Production` 137, `Production Field` 30,
  `SlotFactoryBuilding7` 26, `Production Area` 13, `ProductionEmbankmentModuleOwner` 13, the marsh, embankment and silo
  variants), `ProductionChain` (138), `Product` (195, the goods), and the land they work: `Fertility` (37), `FertilitySet`
  (37), `FertilityPool` (20). **Scenes:** `ObjectmenuProductionScene`, `OnScreenAreaProductivityScene`.
- **A factory** carries `Factory7` and `FactoryBase` (264 buildings): `FactoryInputs` and `FactoryOutputs` as items of a
  product, an amount and a storage amount, `CycleTime`, `IsMainFactory`, `MaxTransporterRange`, `NeedsFuelInput`. The
  template chooses the land: a slot factory names a fertility (`Factory7/NeededFertility`), a field factory is a
  `ModuleOwner`, an area factory has `FreeAreaProductivity` (with `NeededArea` and `FreeAreaType`).
- **Taking part:** `FactoryUpgrade` on 1,691 buffs (`ProductivityUpgrade` 234, `AdditionalOutput` with
  `AdditionalOutputCycle` 70, `AddedFertility` 57, `FertilityPercent` 32), `AddedAreaFertility` on 10 area buffs, the water
  supply's `ProductivityBuff` (39 factories), `IsWorkforce` on 14 goods, the achievements' and quests' productivity
  conditions.
- **Lua:** 40 classes (the factory property, the free-area productivity, the object menu's production data, the chain
  panel, the production statistics).
- **For an extension:** a factory is a copy of the template that fits its land, with its inputs, outputs, cycle and a
  `LogisticNode`; chain panels read the `ProductionChain` assets.

## Storage and logistics

- **Own assets (11 groups):** `Warehouse` (7), `HarborWarehouse` (14), `HarborWarehouseSlot7` (2), `WarehouseEmbankment` (6),
  `Warehouse_Marsh` (3), `HarborDepot` (3), `Transporter` (2), `WarehouseBuff`, `ProductStorageList`, `UiConfigStorage` and
  its search. **Scenes:** `ObjectmenuKontor`, `OnScreenTransporterInfoScene`.
- **A warehouse** has `Warehouse/WarehouseStorage/StorageMax` and `StorageBase` (which goods it stores, 39); the harbor
  warehouses add a `LoadingPier` and a `Distribution` block of deltas; the overflow storage is marked
  (`IsStorageConsideredOverflowStorage`, `OverflowStorageRiskMultiplier`).
- **The logistic node** is on 435 buildings (every factory, institution and residence), with `TransporterCountMax` on 37.
- **Taking part:** `WarehouseUpgrade` and `DistributionUpgrade` on the building buffs (storage capacity modifier, overflow
  risk), the stock conditions of quests (`ConditionInStorage` 32, `ConditionProductCapacityReached` 14).
- **Lua:** 29 classes (the logistic node, warehouse and distribution properties, the Kontor's warehouse data, the transfer
  and storage statistics).
- **Open:** how a good is routed between two nodes is not in the data.

## The economy

- **Own assets:** `EconomyFeature` (productivity speed, the missing-workforce warning, the consumption saturation, fuel,
  the city status cooldown, the five construction area sizes with their land tax and settlement rights),
  `EconomyStatisticFeature`, `DiplomacyImpactMoneyCost` (4), `SettlementRight` (3), `MetaBuff` (8), `WinLoseFeature` (the
  bankruptcy and the bailout), the difficulty's `DifficultyBalancing` (a level per setting: taxes, maintenance, start
  credits, bailout, settlement cost) and the 5 `DifficultySetup` presets that pick a level each, and the one
  `PlayerCounterConfig` (money balance, trade money, bankruptcies). **Scenes:** `StatisticsMenu`, `GovernorsBarScene`,
  `ObjectmenuSettlementRightsScene`.
- **Upkeep:** a building's `Maintenance/Maintenances` list (504 assets) with an `IncomeCategory` (76) for the statistics;
  buffs change it (`MaintenanceUpgrade` 1,872, the factors, 271 area buffs with `AreaMaintenanceUpgrade`, `LandTax` 6,
  `MeshGraphUpkeep` 7); streets, canals, walls and aqueduct connectors pay per unit of length
  (`MeshGraphStyle/MaintenancePerUnitLength`, 37).
- **Money** is also an attribute (`Money` 286, see population and needs), a `MetaBuff` adds money income
  (`MetaEconomyBuff/AdditionalMoneyIncome`).
- **Lua:** 17 classes (the area and meta economy and money managers, the economy statistics, the maintenance property, the
  governance statistics' finance data).
- **For an extension:** `IncomeCategory` holds words (5 in use) and the statistics menu names them
  (`IncomeCategoryNames`); the upkeep of a new building is its `Maintenance` block; the balance is the difficulty presets'.
- **Open:** which of the `IncomeCategory` words the engine knows without the statistics menu naming them is not read from
  data.

## Items

Three systems: `items`, `item-sockets` and `crafting`.

- **Own assets (`items`, 15 groups):** the item templates `Item` (406: specialists, captains), `ItemWithBoost` (140),
  `ItemWithUI` (78: letters, resource packs), `ItemQuest` (131) and `HallOfFameItem` (147, the profile's trophies, no `Item`
  block); `ItemBalancing` (1: icon and text of each rarity, the nine niches and the scopes), `ItemFilter`,
  `ItemFilterKeywords`, `ItemKeywords`, `ItemSearchConfig`, `ItemInfotipTextFeature`, `ItemRacerPreset` (14), `Effect`
  (1,419 stand-alone effects), `RewardPool` (245) and `FlotsamFeature`.
- **An item** has the `Item` block (rarity Rare to Mythic, Unique, Quest, Narrative; niche; `ItemType` Captains, Specialist
  or NonSocketable; allocation Ship; origin; flotsam and bark pool) and an `Effect` block: the scope (`Radius` for 342 of
  406, else `ObjectsInArea` or `Area`), the source category `Item`, buffs and targets. `ItemWithBoost` adds `BoostBuffs`
  that hold while a condition list holds (player counter, object count, need attribute, religion, diplomacy state, emperor
  relation); `ItemWithUI` runs an action list on click (text popup 40, notification 13, goods into an item container 10,
  script 9) and may destroy itself.
- **Where items come from:** `RewardPool` lists items (`ItemLink`, 4,998 entries); a trader's `ItemRewards` select a pool by
  price range, a festival names an `ItemRewardPool`, a quest's `RewardAssets` name items, `FlotsamFeature` names the flotsam
  on water and land.
- **Sockets and storage (`item-sockets`):** `ItemContainer` is on 59 assets (26 collectables, 15 naval units, 9 unit camps,
  the 3 guest houses with `SocketCount`, 2 villas, 2 specialists, the hippodrome, `ItemStorage`); the island's item storage
  is one asset with unlimited slots and stacks; 118 ship buffs carry `ItemContainerUpgrade` (`SocketCountUpgrade`). Scenes:
  the villa and guest house object menus.
- **Crafting (`crafting`):** `Craftable` with `CraftingTime` on 45 units and ship modules (18 modules, 15 naval units, 12
  land units); the rival's `CrafterConfiguration` counts crafters per progress level; `ItemCrafted` is a player counter.
- **Lua:** 26 classes for items (the item asset, session manager, socket buttons, hall of fame), 6 for sockets, 1 for
  crafting.
- **For an extension:** an item is a copy of the template of its sort with an `Effect` (scope, buffs, targets); to make it
  appear, list it in a `RewardPool` or a trader's `ItemRewards`. The asset patterns' kinds are `item-effect`, `item-ui`,
  `item-quest` and `item-target-pool`.

## Quests and story

Four systems: `story-lines`, `quest-objectives`, `quest-sequences` and `notifications`.

- **Story lines and pools (`story-lines`):** `StoryLine` (402: a pre-condition list, `StorylineVariables`, a start
  connector), `QuestLine` (516), `QuestEntry` (245: the tracker's entry, name, icon, style, province), `QuestPool` (41:
  `StoryLines` behind pre-conditions), `Trigger` (128), `TriggerQuest` (61) and `TriggerIntermediateLevel` (106),
  `QuestConfig`, `QCSideQuestPoolConfig`, `ThirdPersonQuest` (12) and the scene `UiConfigQuests`. A quest is a graph of
  components (`QuestComponent`, 20,432 assets carry it) that hand over through `QuestComponentConnector`; a trigger's
  `TriggerSetup` holds conditions and its actions start a story line (`ActionStartStoryline`, 79) or unlock a feature.
- **Objectives (`quest-objectives`):** `Objective` (1,424) and seven component templates (`DeliveryObjectiveComponent` 300,
  `SelectObjectiveComponent` 253, `GoToObjectiveComponent` 204, `StatusQuoObjectiveComponent` 156,
  `DestroyObjectiveComponent` 104, `PickUpObjectiveComponent` 18, `ReligionObjectiveComponent` 6), each with the
  `Objective`, `QuestComponent` and `Reward` blocks; the condition is a `ConditionQuest...` block (delivery, go to,
  destroy, select, status quo, sustainable, escort, tutorial). `Starter` (222) offers a quest from an object or a docking
  place and hands over by accept, decline and time-out; `QuestInteractionWindow` (337) is the dialog (headline,
  description, portrait). A reward is `Reward/RewardAssets` (goods, quest items, items) and a `DistributionNotification`.
- **Sequences (`quest-sequences`):** `Sequence` (7,772), `SequenceCharNotif` (1,369: shows a character notification),
  `SequenceSpeechBubble` (109), `CameraSequence` (16), `DummySequenceAsset` (15) and the scene `NarrativeSequenceScene`; a
  sequence is a `SequenceActions` list (start a narrative sequence, notify, update or delete a quest entry, end an
  objective, change a participant's ownership) with a left and a right portrait participant.
- **Notifications (`notifications`):** `Notification` (460: the sort is a nested template, side 136, character 33, major
  21, main 2, on-screen 1, campaign 1; the `BaseNotification` block has text, topic, tone, priority, group, audio),
  `NotificationConfiguration`, `NotificationFilter` (21), `RuinNotificationFeature` and four scenes. Raised by a sequence
  action (`ActionNotification`), a trigger, an incident, a decision (`CharacterNotificationTrigger`) or a participant's
  messages.
- **Lua:** 46 classes for the story lines (the quest conditions, the quest map markers, the quest tracker data), 17 for the
  objectives, 11 for the sequences, 33 for the notifications.
- **For an extension:** to add a quest, write a `StoryLine` whose start connector leads into components (a `Starter`, a
  `Sequence`, an objective, a reward), a `QuestEntry` for the tracker, and a `QuestPool` entry or a `TriggerQuest` that
  starts it; a notification is a `Notification` of the sort asked for. The asset patterns' kinds are `quest-*`,
  `notification` and `sequence-*`.
- **Not covered:** `StateChecker` (178), a quest component that holds no tech or unlock condition; it is not in these
  four systems' feature lists yet.

## AI players

Four systems: `participants`, `construction-ai`, `military-ai` and `diplomacy-ai`.

- **Participants:** a profile asset whose template says its kind: `Participant 2ndParty (Rival)` (1), `Participant
  3rdParty` (7 traders), `... Emperor` (3), `... Pirate` (1), `... NoTrader NoInteraction NoDiplomacy` (6), `Participant
  Human` (1), `Participant Campaign Placeholder` (1), `Participant3rdPartySectorProject` (1) and `Participant Narrative
  Character (Can Not Own Objects)` (39: speakers only); `ParticipantColor` (27: UI and in-game colour). The blocks tell what
  it does: `IslandOwner` (15), `Trader`, `Interaction`, `Diplomacy` (19), `MilitaryAI` (12), `ConstructionAI` (the rival
  only), `TechHandler` (13), `UniqueBuildingHandler` (the human and the rival), `ParticipantMessageObject` (60).
- **Construction AI:** `ConstructionAIFeature` (1), `GlobalConstructionAIBalancing` (1: a placement score per sort of
  placement), `ConstructionCategory` (98: a building list and an icon), `ConstructionStampCategory` (3); the rival's
  `ConstructionAI` (desired money ratio per progress level, trade-ship ratio, target need supply per region, maintenance
  factor), `LookAndFeel` (ornaments per region and usage, preferred patron) and `CrafterConfiguration`; 58 buildings carry
  a `DefenseByAIFactor`.
- **Military AI:** `MilitaryAI`, `NavalMilitaryAI` and `LandMilitaryAI` on the 12 fighting participants (the human has a
  `HumanLandMilitaryAI`): `StrengthLevels` (inferior, equal, superior: attack, escort, patrol, defense and invasion ratios,
  a budget threshold, an update interval) and the prioritized `AttackTargetPrio`; `GlobalMilitaryAIBalancing` (1). The
  units and the buildings are the military system's.
- **Diplomacy AI:** the `Diplomacy` and `DiplomacyMessages` blocks of the participants, `RivalBehaviours` (21 actions) and
  `PirateBehaviours` of the diplomacy actions, `DiplomacyParticipantGroup` (17), the military AI's reason conditions
  (`ConditionMilitaryAIHasTarget`, `...Scared`). The reasons and actions themselves are the diplomacy system's.
- **Lua:** 16 classes for the participants (the participant manager and property, the rival slot data, the diplomacy
  encounter data), 3 for the construction AI, 3 for the military AI, 4 for diplomacy.
- **For an extension:** a new computer player is a profile asset of the template of its kind, with `IslandOwner`, a colour,
  and the AI blocks it needs; only the rival template carries a `ConstructionAI`. The asset patterns' kinds are
  `world-participant-*` and `actor-pamsy-base`.

## Monuments and their events

Two systems: `monuments` and `monument-events`.

- **Own assets:** `Monument` (11: a unique building with the factory, culture and quest-object blocks of any building, so
  it is placed like one) and `MonumentEvent` (6).
- **Taking part:** `MonumentEventBuilding` (on 2 assets: the building that holds an event), `MonumentEventStarts` (1),
  `MonumentEventStartedFestival` (1: an event may begin a festival), `MonumentEventsActive` (16 assets) and
  `ConditionMonumentEventsActive` (20: a trigger condition asks whether events are on). Five monument events carry
  `NeedsAqueductConnection` and some `NeededWorkforceAmount`.
- **For an extension:** a monument is a `Monument` asset; give it a `MonumentEvent` and, to begin a festival, the festival
  block of the event.

## Build permits

One system: `build-permits`.

- **Own assets:** none. There is no template of a permit building; the one `MetaBuff` that matters lists permits in its
  `AdditionalBuildPermits` (an entry is a `Permit`), and one item text names them (`BuffAdditionalPermit`).
- **For an extension:** a permit is an entry of that list; it raises how many of a building the player may place. A monument
  event, research or a workshop can hand one out as a buff reward or an unlock.

## World and sessions

One system: `world-and-sessions`.

- **Own assets (5 groups):** `SessionModerate` (6: the session of a region, with its locked block and text), `Region` (4),
  `MapTemplate` (38) with its `MapTemplateType` (6) and `RandomIsland` (74: the pieces a template fills).
- **Taking part:** `SessionOrRegion`, `IslandType`, `IslandRegion`, `IslandDifficulty`, `IslandSize` and `MinimapToken` on
  the assets that belong to one session or region.
- **Files, not assets:** an island is three files (game data, info, 3D file; 146 islands) and a template two (51); the
  [asset patterns](asset-patterns.md) list them as kinds of files.
- **For an extension:** a map is a template whose slots name random islands by type, size and difficulty; a session lists
  its regions and templates.
## What the system level does not say

It records what the data holds, not what the engine needs: a tag found on many assets is not required by the engine, and
a template with no default for a block is the only hint here that a block is required. The tags are what the first read of
a system names; a tag the stored file misses is not on this page.
