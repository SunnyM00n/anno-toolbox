# Anno 117's enums

Generated from the installed game's `data/base/config/game/datasets.xml` and Lua stubs (newest patch archive `zz_patchfiles_302.rda`); do not edit by hand. 604 data enums with 5276 items in 53 groups (`data/base/config/game/datasets.xml`), 7 enums only in the Lua stubs, 229 engine enums exposed to Lua.

- **Data id**: the item's `Id` in `datasets.xml`. Asset files name an item by its name; the id is what the data stores.
- **Lua**: the item's value in the generated Lua stub (`datasets.<Name>.<Item>`), an index that often differs from the data id (`Region`: `Roman` is data id 7, Lua 1). Empty: the stub lacks the item.
- **Not exported in**: the game versions whose data leaves the item out (DLC groundwork and test values).
- **Fixed by the engine**: enums the engine sizes its tables by and branches on; a mod cannot add values.
- **Engine enums** (`halo.*`): C++ enums the game exports to Lua; their numbers are name hashes, not indexes.

## Groups

- Global: AdditionalContentGroup, AITargetType, AmbientZone, AreaState, AttackCondition, AutoAcceptFestivals, BuffCategory, BuildingTerrainType2, BuildingType, ComparisonOperator, CriticalErrorType, CultureType, DynamicSpawnArea, DynamicVariationType, EasingType, EconomyIncomeCategory, EnvironmentEffectType, EnvironmentEffectType2, ErrorCategory, FeedbackSequenceType, GameCameraControl, GameObjectState, GamepadPreset, HallOfFameRewardDisplayStyle, HappinessCategory, HappinessState, HighscoreCategory, IncidentCategory, IncidentCommunication, IncidentGraphicEffect, IncidentScale, IncidentType, InputMode, Language, LockScope, MeshPlacement, ModuleType, MonumentConstructionState, MonumentConstructionUpdate, MouseAction, NonCriticalErrorType, NotesSortingMode, ObjectSpawnerContextType, PlatformAvailability, PlatformType, PlaystationActivityState, PlaystationTrophyGrade, PolygonCategory, PopulationTier, PopupButtonShortcut, ProgressLevel, ProsperoRegion, QualityLevelClipping, RangeOperator, Region, RenderBorderLineTechnique, RenderCondition, Rotation90, SeasonType, SectorProjectStage, SelectionColor, SellUnitReplenishmentType, SessionDirection, SessionObjectFilter, ShipFilter, ShipyardFilter, ShortcutPreset, SimpleEventType, SlotType, SpawnArea, SubRegion, TargetMode, TrackingProgressionEventType, TradeRouteError, TradeRouteTransportationType, TradeRouteWarningType, TraderShipProductionQueue, TransportGoodsType, UplayProductPromotionType, UplayProductType, VariableModifyOperator, VariationVisibleFlag, VegetationType, VersionType, VFXDummyVisibilityCondition, WinLoseState
- Sequences: SequenceAction, SequenceCompatibilityCategory, SequenceEvent, SequenceInfo, SequenceMarker
- Dummies: DummyMetaTagContextType
- Monuments: MonumentBuildingType, MonumentEventDifficulty, MonumentEventType
- ToolOne: ValueOperation
- Matches: Matchflag, MatchType, PositionCheck
- GUI: BenchmarkData, BuildGridDisplay, BuildModeDragCategory, BuildModeDragTypes, BuildModeGridCategory, BuildModeGridTileCategory, ColorBlindMode, ConstructionMenuBuildSetting, ConstructionMenuMode, ConstructionMenuOrnamentsMode, ConstructionMode, ContextualCommands, CosmeticContentType, DestructionType, DiplomacyCharacterEffect, DiplomacySlotType, DragType, EconomyStatsCategory, EconomyStatsItemCategory, EconomyStatsProductionCategory, EconomyStatsStorageCategory, FeatureButton, GamepadActionContext, GamepadAdaptiveTriggerEffect, GamepadAdaptiveTriggerEffectType, GamepadButtonEventType, GamepadButtonRemappingType, GamepadButtonType, GamepadDisplayMovement, GamepadSelectionOrder, GamepadVibrationEffect, GamesetupNavigationPages, GranaryOverflowUIStates, GUIColors, GUIState, HighscoreType, HighscoreUICardType, HighscoreUISubCategory, HudMode, InputAllowDevices, ItemCollectionCategory, ItemSocketItemUsage, KeyboardKeyType, KeyboardLayout, KeyEventType, LighthouseForbiddenType, LoadingUiHintInputDevice, MetaAccountNavigationPages, MinimapButtonTypes, MinimapFilters, MouseButtonType, OnScreenUiType, OptionsPage, PauseMenuButton, PortraitMenuType, ProductionRawResourceType, RecipeListType, RomanizationStage, SelectionUI, ShipListCategories, ShopSceneTabs, ShortcutContext, StampPopupFolderType, StaticHelpType, StatisticBuildingState, StatisticGraphTexture, StatisticScreenGovernanceCategory, StatisticScreenGovernanceSubCategory, StreetOverlayGradientType, SubtitlesColorOption, TextPopupLayout, TitleButton, TradeRouteErrorDisplayType, TradeRouteIslandAction, TradeRouteOverviewAction, TradeRouteShipAction, TutorialCondition, TutorialConditionUIState, TutorialUiHintAnchor, TutorialUiHintEndCondition, TutorialUiHintType, TutorialUiStyle, UICirclePointerType, UiFeatureLink, UIPreloadCategory, UiScaling, UnitCommands, UnitShipGroupCategory, UnitTroopGroupCategory, UnitUiStates, VideoEvents
- Achievements: AchievementCategory, AchievementDifficulty, AchievementRewardCategory
- Audio: AudioMarkerType, AudioQuadrantDirection, CommandBarkType, EnvironmentType, GameAudioState, GlobalSoundGameObjects, MaterialType, MurmurType, SelectionOwnershipState, SoundEmitterTypes, SoundEventType, VideoPortraitType, VideoTimeType
- Music: AudioSessionType, IncidentMusicType, MusicEnding, MusicType
- Counter: CounterContextEvaluation, CounterScope, CounterValueProgression, CounterValueType, PlayerCounter, TrackedCounterType
- Profiles: AISquadCommands, DifficultyRating, EmperorTraitIntensityModifier, EmperorTraits, HelpAlliesMode, MetaParticipantCreateMode, MilitaryState, MilitaryStrengthLevel, ProfileType, SessionParticipantCreateMode, ThirdPartyIslandPlacement
- ParticipantMessages: ParticipantMessageCategory, ParticipantMessageRole, ParticipantMessageTrigger
- Item: ActionID, ActionScope, EffectIndicatorIcon, EffectRangeType, ExternalBuffTarget, ItemAllocation, ItemGender, ItemKeywordCategory, ItemNiche, ItemOrigin, ItemRacerAttribute, ItemSearchMenu, ItemSearchSubCategory, ItemSource, ItemSourceDropType, ItemStorageStatus, ItemType, NotSockableReason, Rarity, ReapplyVersion, Scope, SocketExclusiveGroup
- Feedback: FeedbackMemoryLimits, RacerDriverVariation, RacerHorseVariation
- Traffic: FarmVehicleFeedbackType, FeedbackBalancingOverwrite, FeedbackBehaviour, FeedbackBuildingGroupRole, FeedbackClassFlag, FeedbackDangerReationType, FeedbackReaction, FeedbackResidentCamInteraction, FeedbackSpecialLayer, FeedbackTrailerStyle, FeedbackTransporterType, FeedbackUnitCategories, FeedbackUnitSpeedSource, FeedbackUnitType, FeedbackWoodWorkerType, Moods
- Clipping: FeedbackSizeCategory
- Animals: AnimalSizeCategory, DynamicAutoSpawning, FishWaterLayer, HerdBlockingMode, HerdSpawningType, LandingSpotTypes
- Incident: DummyFallbackPriority
- Memory: FeedbackMemoryCategory
- Quest: CampaignSpecialActions, ContractObjectiveType, DecimateObjectiveUnitType, DecisionChallengeType, DecisionOptionCategory, DecisionScreenAudioNotification, DecisionUIType, GameTimeType, NarrativeSequenceBackground, ObjectiveState, PirateRaidState, QuestAllowedInRangeObjects, QuestCampaignChapter, QuestComponentInputCombination, QuestComponentState, QuestComponentType, QuestDeliveryObjectLayer, QuestDestroyTargetUnitBehaviour, QuestEntryCategory, QuestEntryLifetime, QuestEntryType, QuestEscortMoveTarget, QuestInteractionWindowType, QuestJumpToButtonVisibility, QuestObjectDespawn, QuestObjectiveEndState, QuestObjectiveTextDisplay, QuestPicturePuzzleMobSequence, QuestPicturePuzzleObjectBehaviour, QuestScope, QuestSpawnTiming, QuestState, QuestSystemType, SpecialLogicQuestComponentType, ThirdPersonCharacterMode, TutorialLevel, TutorialStandaloneFeature
- ConditionsAndActions: ActionMoveSearchType, ActionType, CameraMovementAction, ConditionComparisonMode, ConditionNeedCategoryFulfillmentCalculation, ConditionOverflowCheck, ConditionResult, ConditionType, GoodsInRangeType, ItemUsedCalculationType, MiscActions, PlayerCounterScopeSelection, RaceTrackState, SpawnBorderDistance, SpawnIslandDistance, SpecialAssetVariableSetter, SpecialTextVariableSetter, SpecialVariableSetter, SubConditionCompletionOrder, Tristate, VariableType, WaterLocation
- GameSetup: BannerType, Channel, GameType, HappyDayEvent, MPCoopPeer, MPGameMode, MPSlot, Peer, PersistentCoopCanCreateState
- Difficulty: CorporationDifficulty, DCConstructionCostRefund, DCContinentalIslandAllowRivalSettling, DCContinentalIslandSettlementCosts, DCContinentalIslandStart, DCContractCooldown, DCCustomVictoryConditionType, DCDistributionWorkforce, DCDLC3MainStory, DCEnableGameSeedInRacerAttributeCalculations, DCFertilities, DCGoodsOverflow, DCGoodsRemoval, DCHippodromeBetting, DCInactiveCosts, DCIncidentPrevention, DCIncidents, DCIncludeShipsForAnnihilation, DCLossCondition, DCMaintenance, DCMetaInventoryAccess, DCMoneyBailout, DCNeedConsumption, DCNegativeCityStatusAttributes, DCOverSupplyBonus, DCPiratesDormancy, DCPiratesPatrols, DCPiratesRaids, DCPiratesWarFleetSize, DCPiratesWarThreats, DCRacerHighlight, DCRawMaterials, DCRelocateBuildings, DCResearchSpeed, DCRevealedMap, DCSettlementCost, DCShowHippodromeRacerStats, DCStartCredits, DCStartForestSize, DCStartGoods, DCStartSessionIslandSize, DCStartShips, DCStartWithKontor, DCTaxes, DCTraderPassiveTradeBudget, DCTraderPassiveTradeStock, DCTraderRefillRate, DCTraderTradePrices, DCVictoryConditionAllOrOne, DCVictoryConditionDiplomacy, DCVictoryConditionIncome, DCVictoryConditionInvestors, DCVictoryConditionMonuments, DCVictoryConditionPopulation, DCVictoryConditionWealth, DCVolcanoEruptionActive, DCVolcanoIncidents, DCVolcanoObsidianDeposits, DCVolcanoObsidianDrops, DCVolcanoSchedulerEruptionLength, DCVolcanoSchedulerIntervalDuration, DifficultyCategory
- Objects: BuildingBlockType, ConnectorType, FarmType, MultiSelectionType, ObjectPositionType, ObjectType, RestrictionCategories, RomanizationType, SkinCategoryType, SkinDefaultType, TrailerType, UniqueScope, UniqueType, UpgradeMode, VariationControl
- Walking: PathPlannerLayer, PathPlannerTopology, UnitUniqueType
- Military: DangerLayer, TakeoverCosts, TakeOverTransformation
- Collectables: CollectableType
- Aqueducts: AqueductNodeAssetType
- MeshGraph: MeshGraphAdditionalConfigType, MeshGraphBridgeArchType, MeshGraphBuildProblem, MeshGraphCrossingReason, MeshGraphType
- MapGenerator: ConstructionAreaSize, IslandDifficulty, IslandForcedRotation, IslandGameType, IslandSize, IslandType, MapTemplateSize, ResourceAmount
- Jira: JiraFeedbackTopic, JiraFeedbackType
- Economy: FreeAreaType, IndustrializationType, MotorizableType, NeedAttributeType, NeedCategoryType, RecipeBuildingType, StorageLevel, StorageType
- Notifications: NotificationArchiveCategory, NotificationCallbackType, NotificationConnectedFeature, NotificationDiplomacyConversationType, NotificationDurationSetting, NotificationGroup, NotificationTone, NotificationTopic, NotificationType, UIScenesEnterableByGovernorRequests
- ConstructionAI: AIAvenueEndsOrientation, AIAvenueMiddleOrientation, AIAvenueOrnamentalRotationDeprecated, AIBlockLayoutTypes, AIBudgets, AIBuildableTypes, AICityBlockTypes, AICityWallsShape, AIIslandPriority, AIMaterialReservationBudget, AIOrnamentalArea, AISessionRole, AISettlePreventTypes, AITakeoverStrategy, AITowerCategory, AITradeProductionBalancing, AIUnitPurpose, ConstructionOrientation, RomanizationDirection
- Ratings: AIFreeformInnerRatioType, AIPlacementScoreTypes, AIRatingDistanceMetric, AIRatingDistanceTargets, AIRatingOverlapType, AIRatingStateCategories, AIRatingSubRects, AIRatingWithinRangeType
- DayNight: DaytimePeriod, DaytimePresets, DaytimeSetting, FeedbackUnitNightBehavior, LocalFeedbackNightBehavior
- Fertilizer: FertilizerType, IrrigationLevel, IrrigationRequirement, IrrigationTileType, WaterSpreadRule
- PhoenixGenerated: AqueductConsumptionType, CampaignBanner, CityStatusSize, DeityColors, GamepadAction, GameSpeed, GameSpeedState, GlobalIncidentUiType, InfoTipDirection, MajorNotificationType, MinimapMarkerType, OptionalNeedsStatus, PassiveTradeState, PhotoModeLogoPosition, PortraitMood, ProductivityWheelSpeed, QuestObjectiveStyle, QuestStyle, QuestTrackerState, ResidenceRiskState, RuinsConstructionBuildingType, ScenarioType, ScreenAreaOption, ScreenOption, SplendourRank, SubtitlesColors, SubtitlesSize, TechItemCategoryColor, TextPopupType, TextSizeGameOption, TutorialUiCategory, WarningType
- Scenario: ScenarioAchievementType, ScenarioVictoryConditionType
- Test: TestVisibilityMode
- Seasons: SeasonSelectionOrderType
- Reputation: ReputationSpecialState, ReputationZones
- Units: AIUnitCategory, AttackBehaviorType, AttackPiercingType, GroupBehaviorType, HealthChangeCause, LandAISpareTimeActivityType, LineOfSightHeightCategory, MoraleShockEventType, ObjectMatcherUnitCategory, ObjectMatcherUnitType, ProjectileArcTraversalMode, ProjectileImpactMaterial, ProjectileRotationMode, RuinStateBehavior, ShipHullType, ShipModulePlacement, ShipModuleType, SituationalThreatGlobal, SituationalThreatLocal, SituationalThreatLocalGroup, UnitActorType, UnitApplyCondition, UnitArmorType, UnitAttackerType, UnitDefenderType, UnitDispositionState, UnitJaggednessType, UnitLineOfSightType, UnitShieldType, UnitStance, UnitStatType, UnitStatusEffect
- AccountSettings: AccountSetting, StampSortMode
- System: AutosaveLimit
- Text: TextStyleRuleRounding, TextStyles
- Tracking: TrackingBuildingChangedType, TrackingFinishedReasonType, TrackingGameFinishedType, TrackingInvasionType, TrackingItemState, TrackingMatchMakingType, TrackingSkinObjectType, TrackingUnitDestroyContext, TrackingUnitType, TrackingWarChangeReason
- Tech: TechCategory, TechStateForConditionCheck
- Challenges: ChallengeDisplaySetting, ChallengeEventAttributeIDs, ChallengeEventSignalIDs
- Diplomacy: DiplomacyAction, DiplomacyActionBlockReason, DiplomacyReasonGameEvent, DiplomacyRebellionJoinState, DiplomacyState, DiplomacySubState, DiplomacyWarScoreType, DiplomacyWarState, DiplomacyWarType
- InWorldFeedback: GradientRadiusType
- Religion: ReligionNotificationType

## Global

### AdditionalContentGroup

Group Global, dataset id 2479.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `YearOne` | 0 | 0 |  |
| `YearTwo` | 1 | 1 |  |

### AITargetType

Group Global, dataset id 255.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `TradeShip` | 0 | 0 |  |
| `WarShip` | 1 | 1 |  |
| `Kontor` | 2 | 2 |  |
| `DefenseBuilding` | 3 | 3 |  |
| `Beach` | 7 | 4 |  |
| `EmbarkementShip` | 8 | 5 |  |

### AmbientZone

Group Global, dataset id 254.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `North` | 0 | 0 |  |
| `South` | 1 | 1 |  |

### AreaState

Group Global, dataset id 2367.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Unclaimed` | 0 | 0 | The area does not belong to anyone |
| `PartiallyClaimed` | 1 | 1 | The area is owned by a participant, but not yet fully claimed |
| `FullyClaimed` | 2 | 2 | The are is fully claimed by a participant (e.g by placing the governor villa) |

### AttackCondition

Group Global, dataset id 256.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `IsStronger` | 0 | 0 |  |
| `IsWeaker` | 1 | 1 |  |
| `IsFarther` | 2 | 2 |  |
| `IsNearer` | 3 | 3 |  |
| `LowHitpoints` | 4 | 4 |  |
| `IsSmallerHarbour` | 7 | 5 |  |
| `IsLargerHarbour` | 8 | 6 |  |
| `MoreWarscore` | 9 | 7 |  |
| `OnStrongerIsland` | 10 | 8 |  |
| `OnWeakerIsland` | 11 | 9 |  |
| `OnMoreWarscoreIsland` | 12 | 10 |  |
| `OwnedByMoreWarTendencyOpponent` | 14 | 11 |  |
| `IsHuman` | 15 | 12 |  |
| `MoreGoods` | 16 | 13 |  |
| `OnMoreGoodsIsland` | 17 | 14 |  |

### AutoAcceptFestivals

Group Global, dataset id 2720.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AlwaysAsk` | 15 | 0 |  |
| `PayGoodsOrMoneyIfAvailable` | 16 | 1 |  |
| `PayMoneyIfAvailable` | 17 | 2 |  |
| `PayGoodsIfAvailable` | 18 | 3 |  |

### BuffCategory

Group Global, dataset id 2458.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Adjacency` | 0 | 0 |  |
| `Aqueduct` | 1 | 1 |  |
| `Assembly` | 2 | 2 |  |
| `Diplomacy` | 3 | 3 |  |
| `Incident` | 4 | 4 |  |
| `MajorIncident` | 5 | 5 |  |
| `Institution` | 6 | 6 |  |
| `Item` | 7 | 7 |  |
| `Religion` | 8 | 8 |  |
| `Tech` | 9 | 9 |  |
| `Threat` | 10 | 10 |  |
| `Wonder` | 11 | 11 |  |
| `Generic` | 12 | 12 |  |
| `Festival` | 13 | 13 |  |
| `Volcano` | 14 | 14 | not exported in main;cdlc01 |

### BuildingTerrainType2

Group Global, dataset id 2709.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Water` | 0 | 0 |  |
| `Coast` | 1 | 1 |  |
| `Embankment` | 2 | 2 |  |
| `NormalLand` | 3 | 3 |  |
| `Marsh` | 4 | 4 |  |
| `MarshStatic` | 5 | 5 |  |

### BuildingType

Group Global, dataset id 258.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Other` | 0 | 0 |  |
| `Residence` | 1 | 1 |  |
| `Factory` | 2 | 2 |  |
| `Mine` | 3 | 3 |  |
| `Logistic` | 4 | 4 |  |
| `Public` | 5 | 5 |  |
| `BuildingModule` | 6 | 6 |  |
| `Warehouse` | 7 | 7 |  |

### ComparisonOperator

Group Global, dataset id 259.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AtLeast` | 0 | 0 | comparison operator: >= |
| `AtMost` | 1 | 1 | comparison operator: <= |
| `Equals` | 2 | 2 | comparison operator: == |
| `LessThan` | 3 | 3 | comparison operator: < |
| `MoreThan` | 4 | 4 | comparison operator: > |

### CriticalErrorType

Group Global, dataset id 260.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `UplayApiDisconnected` | 0 | 0 |  |
| `UplayAccountShared` | 1 | 1 |  |
| `UplayOwnershipRevoked` | 2 | 2 |  |
| `FreeTrialEnded` | 5 | 3 |  |
| `FreeTrialNeedsConnection` | 6 | 4 |  |

### CultureType

Group Global, dataset id 2512. **Fixed by the engine: cannot grow by data.**

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Roman` | 1 | 1 |  |
| `Celtic` | 2 | 2 |  |
| `RomanCeltic` | 3 | 3 |  |

### DynamicSpawnArea

Group Global, dataset id 2329.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Marsh` | 0 | 0 |  |
| `Meadow` | 1 | 1 |  |
| `Forest` | 2 | 2 |  |

### DynamicVariationType

Group Global, dataset id 261.

Distinguishes between different usages of DynamicVariation Property

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `TestData` | 0 | 0 | Chooses Variation from .cfg in Test-Data-Folder |
| `SequenceAsset` | 1 | 1 | Used by Camera Sequences |
| `RuinStateMeshReplacement` | 2 | 2 |  |

### EasingType

Group Global, dataset id 2150.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Linear` | 18 | 0 |  |
| `EaseInQuad` | 0 | 1 |  |
| `EaseOutQuad` | 1 | 2 |  |
| `EaseInOutQuad` | 2 | 3 |  |
| `EaseInSine` | 3 | 4 |  |
| `EaseOutSine` | 4 | 5 |  |
| `EaseInOutSine` | 5 | 6 |  |
| `EaseInExpo` | 6 | 7 |  |
| `EaseOutExpo` | 7 | 8 |  |
| `EaseInOutExpo` | 8 | 9 |  |
| `EaseInElastic` | 9 | 10 |  |
| `EaseOutElastic` | 10 | 11 |  |
| `EaseInOutElastic` | 11 | 12 |  |
| `EaseInBounce` | 12 | 13 |  |
| `EaseOutBounce` | 13 | 14 |  |
| `EaseInOutBounce` | 14 | 15 |  |
| `EaseBackIn` | 15 | 16 |  |
| `EaseBackOut` | 16 | 17 |  |
| `EaseBackInOut` | 17 | 18 |  |
| `EaseInCubic` | 20 | 19 |  |
| `EaseOutCubic` | 21 | 20 |  |
| `EaseInOutCubic` | 22 | 21 |  |
| `EaseInCirc` | 23 | 22 |  |
| `EaseOutCirc` | 24 | 23 |  |
| `EaseInOutCirc` | 25 | 24 |  |

### EconomyIncomeCategory

Group Global, dataset id 1842.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AdministrationBuildings` | 4 | 0 |  |
| `BoughtAssemblyFaction` | 14 | 1 |  |
| `CityInstitutionBuildings` | 3 | 2 |  |
| `CultureBuildings` | 5 | 3 |  |
| `HarbourBuildings` | 6 | 4 |  |
| `InfrastructureBuildings` | 1 | 5 |  |
| `LostAssemblyFaction` | 9 | 6 |  |
| `ProductionBuildings` | 0 | 7 |  |
| `PublicServiceBuildings` | 2 | 8 |  |
| `RoyalTaxes` | 8 | 9 |  |
| `Residences` | 15 | 10 |  |
| `TradeShips` | 11 | 11 |  |
| `WarShips` | 12 | 12 |  |
| `LandUnit` | 26 | 13 |  |
| `LandTax` | 22 | 14 |  |
| `DiplomacyLoan` | 25 | 15 |  |
| `OtherAttribute` | 27 | 16 |  |
| `MetaBuffs` | 28 | 17 |  |
| `AreaBuffs` | 29 | 18 |  |
| `MilitaryBuildings` | 30 | 19 |  |
| `Ruins` | 31 | 20 |  |
| `Ships` | 32 | 21 |  |

### EnvironmentEffectType

Group Global, dataset id 2069.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SnowDensity` | 4 | 0 |  |
| `RainDensity` | 0 | 1 |  |
| `RainGusts` | 5 | 2 |  |
| `AirQuality` | 1 | 3 |  |
| `SoilQuality` | 2 | 4 |  |
| `WaterQuality` | 3 | 5 |  |
| `Wetness` | 7 | 6 |  |

### EnvironmentEffectType2

Group Global, dataset id 2658.

This is a dataset for DLC01 and is only used until Johannes and Jan Gihr implement the new weather/season/environment manager structure.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FoliageDensity` | 0 | 0 |  |
| `AshDensity` | 1 | 1 |  |
| `RainDensity` | 2 | 2 |  |

### ErrorCategory

Group Global, dataset id 2088.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 10 | 0 |  |
| `Default` | 0 | 1 |  |
| `Multiplayer` | 1 | 2 |  |
| `Savegames` | 2 | 3 |  |
| `FirstParty` | 4 | 4 |  |
| `Ubiservices` | 7 | 5 |  |
| `Mods` | 11 | 6 |  |
| `Challenges` | 12 | 7 |  |

### FeedbackSequenceType

Group Global, dataset id 262.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `Work` | 1 | 1 |  |
| `LowProductivity` | 2 | 2 |  |
| `Cheer` | 3 | 3 |  |
| `Boosted` | 4 | 4 |  |
| `Riot` | 5 | 5 |  |
| `RiotSpecial01` | 6 | 6 |  |
| `RiotSpecial02` | 7 | 7 |  |
| `RiotSpecial03` | 8 | 8 |  |

### GameCameraControl

Group Global, dataset id 263.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Free` | 0 | 0 |  |
| `Anno` | 1 | 1 |  |

### GameObjectState

Group Global, dataset id 1719.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `GameLogic` | 0 | 0 |  |
| `Blueprint` | 1 | 1 |  |
| `Visible` | 2 | 2 |  |

### GamepadPreset

Group Global, dataset id 2407.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `OneHandedRight` | 1 | 1 |  |
| `OneHandedLeft` | 2 | 2 |  |
| `UpsideDown` | 3 | 3 |  |

### HallOfFameRewardDisplayStyle

Group Global, dataset id 2590.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `Logo` | 1 | 1 |  |
| `Color` | 2 | 2 |  |
| `Portrait` | 3 | 3 |  |
| `Skin` | 4 | 4 |  |
| `Ornament` | 5 | 5 |  |
| `God` | 6 | 6 |  |
| `Tech` | 7 | 7 |  |
| `Music` | 8 | 8 |  |
| `Item` | 9 | 9 |  |

### HappinessCategory

Group Global, dataset id 1925.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `WorkingConditions` | 0 | 0 |  |
| `Pollution` | 1 | 1 |  |
| `Needs` | 2 | 2 |  |
| `War` | 3 | 3 |  |
| `Hotspots` | 5 | 4 |  |

### HappinessState

Group Global, dataset id 1727.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Angry` | 0 | 0 |  |
| `Unhappy` | 1 | 1 |  |
| `Neutral` | 2 | 2 |  |
| `Happy` | 3 | 3 |  |
| `Euphoric` | 4 | 4 |  |

### HighscoreCategory

Group Global, dataset id 2139.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `GlobalPopulation` | 0 | 0 |  |
| `EconomicBalance` | 1 | 1 |  |
| `ProductionAndStorage` | 2 | 2 |  |
| `Fleet` | 3 | 3 |  |
| `ItemPossession` | 4 | 4 |  |

### IncidentCategory

Group Global, dataset id 2273.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Fire` | 0 | 0 |  |
| `Riot` | 1 | 1 |  |
| `Illness` | 2 | 2 |  |
| `Tremors` | 3 | 3 |  |

### IncidentCommunication

Group Global, dataset id 1736.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FireDefault` | 0 | 0 |  |
| `FireIndustry` | 1 | 1 |  |
| `FireExplosion` | 5 | 2 |  |
| `FireShipped` | 9 | 3 |  |
| `FireFromMob` | 11 | 4 |  |
| `FireCheat` | 13 | 5 |  |
| `RiotDefault` | 3 | 6 |  |
| `RiotIndustry` | 4 | 7 |  |
| `RiotCheat` | 14 | 8 |  |
| `IllnessDefault` | 6 | 9 |  |
| `IllnessIndustry` | 7 | 10 |  |
| `IllnessCheat` | 15 | 11 |  |
| `IllnessShipped` | 17 | 12 |  |
| `AnarchyFire` | 19 | 13 |  |
| `AnarchyRiot` | 20 | 14 |  |

### IncidentGraphicEffect

Group Global, dataset id 1747.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Vertical` | 0 | 0 |  |
| `Horizontal` | 1 | 1 |  |
| `General` | 2 | 2 |  |

### IncidentScale

Group Global, dataset id 2319.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Minor` | 0 | 0 |  |
| `Major` | 1 | 1 |  |

### IncidentType

Group Global, dataset id 266.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Fire` | 0 | 0 |  |
| `Unrest` | 1 | 1 |  |
| `Disease` | 2 | 2 |  |
| `Inferno` | 7 | 3 |  |
| `Rebellion` | 8 | 4 |  |
| `Plague` | 9 | 5 |  |
| `Tremors` | 10 | 6 |  |

### InputMode

Group Global, dataset id 2091.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MouseKeyboard` | 0 | 0 |  |
| `Gamepad` | 1 | 1 |  |

### Language

Group Global, dataset id 294.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `English` | 0 | 0 |  |
| `German` | 5 | 1 |  |
| `Spanish` | 4 | 2 |  |
| `French` | 1 | 3 |  |
| `Italian` | 12 | 4 |  |
| `Japanese` | 9 | 5 |  |
| `Korean` | 10 | 6 |  |
| `Polish` | 2 | 7 |  |
| `Brazilian` | 13 | 8 |  |
| `Russian` | 3 | 9 |  |
| `Simplified_Chinese` | 7 | 10 |  |
| `Traditional_Chinese` | 8 | 11 |  |

### LockScope

Group Global, dataset id 1742.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Account` | 0 | 0 |  |
| `MetaGame` | 1 | 1 |  |
| `Participant` | 2 | 2 |  |
| `CrossPlatform` | 4 | 3 |  |

### MeshPlacement

Group Global, dataset id 269.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `OnTerrain` | 1 | 1 | Place object on terrain height |
| `OnTerrainPhysics` | 2 | 2 | For cars: Place on terrain height with physical height movement simulation |
| `OnTerrainSlope` | 3 | 3 | Rotate by terrain slope |
| `OnWater` | 4 | 4 | Place object on water wave height |
| `OnWaterSlope` | 5 | 5 | Rotate by water wave movement |
| `IgnoreTerrain` | 6 | 6 |  |

### ModuleType

Group Global, dataset id 1843.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Main` | 0 | 0 |  |
| `Connector` | 2 | 1 |  |
| `AdditionalModule` | 4 | 2 |  |
| `FertilizerModule` | 11 | 3 |  |
| `VillaModule` | 16 | 4 |  |

### MonumentConstructionState

Group Global, dataset id 270.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NotAffordable` | 7 | 0 | Ruins (no factory input) have start costs |
| `NotStarted` | 6 | 1 |  |
| `Interrupted` | 0 | 2 |  |
| `OutOfWorkforce` | 1 | 3 |  |
| `WaitingForResources` | 2 | 4 |  |
| `Processing` | 3 | 5 |  |
| `WaitingForOrders` | 4 | 6 | Construction finished and can be upgraded to next phase |
| `Completed` | 5 | 7 | final phase reached (normally not a monument anymore) |

### MonumentConstructionUpdate

Group Global, dataset id 271.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MonumentPhaseStarted` | 0 | 0 |  |
| `MonumentPhaseFinished` | 1 | 1 |  |
| `MonumentFinished` | 2 | 2 |  |

### MouseAction

Group Global, dataset id 2487.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Click` | 0 | 0 |  |
| `DragFrame` | 1 | 1 |  |
| `Pan` | 2 | 2 |  |

### NonCriticalErrorType

Group Global, dataset id 272.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `CorporationIdentifierInvalid` | 0 | 0 |  |
| `CorporationNotFound` | 1 | 1 |  |
| `CorporationBankrupt` | 2 | 2 |  |

### NotesSortingMode

Group Global, dataset id 2677.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `CreationTime` | 0 | 0 |  |
| `ExpiredTime` | 1 | 1 |  |
| `PlayerVsCOOP` | 2 | 2 |  |

### ObjectSpawnerContextType

Group Global, dataset id 273.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Random` | 0 | 0 |  |
| `ClientKontor` | 1 | 1 |  |
| `ClientObject` | 6 | 2 |  |
| `PlayerKontor` | 2 | 3 |  |
| `Object` | 3 | 4 |  |
| `Area` | 4 | 5 |  |
| `ForceContextPosition` | 7 | 6 |  |

### PlatformAvailability

Group Global, dataset id 2083.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `PC` | 1 | 0 |  |
| `Xbox` | 4 | 1 |  |
| `PS` | 5 | 2 |  |
| `Luna` | 7 | 3 |  |

### PlatformType

Group Global, dataset id 2169.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `PC` | 0 | 0 |  |
| `Console` | 1 | 1 |  |
| `Any` | 2 | 2 |  |

### PlaystationActivityState

Group Global, dataset id 2120.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MainMenu` | 0 | 0 |  |
| `CreateGame` | 6 | 1 |  |
| `Campaign` | 1 | 2 |  |
| `CompletedCampaign` | 12 | 3 |  |
| `Sandbox` | 2 | 4 |  |
| `Multiplayer` | 13 | 5 |  |

### PlaystationTrophyGrade

Group Global, dataset id 2133.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Bronze` | 0 | 0 |  |
| `Silver` | 1 | 1 |  |
| `Gold` | 2 | 2 |  |

### PolygonCategory

Group Global, dataset id 2356.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Quay` | 2 | 0 |  |
| `Field` | 0 | 1 |  |
| `Plaza` | 1 | 2 |  |
| `Fence` | 3 | 3 |  |
| `Garden` | 4 | 4 |  |

### PopulationTier

Group Global, dataset id 274.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Level1` | 0 | 0 |  |
| `Level2` | 1 | 1 |  |
| `Level3` | 2 | 2 |  |
| `Level4` | 3 | 3 |  |

### PopupButtonShortcut

Group Global, dataset id 2480.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Confirm` | 1 | 1 |  |
| `Cancel` | 2 | 2 |  |
| `ConfirmOrCancel` | 3 | 3 |  |

### ProgressLevel

Group Global, dataset id 275.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `EarlyGame` | 0 | 0 |  |
| `EarlyMidGame` | 1 | 1 |  |
| `MidGame` | 2 | 2 |  |
| `LateMidGame` | 3 | 3 |  |
| `LateGame` | 4 | 4 |  |
| `EndGame` | 5 | 5 |  |

### ProsperoRegion

Group Global, dataset id 2165.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SIEE` | 0 | 0 |  |
| `SIEA` | 1 | 1 |  |
| `SIEJA` | 2 | 2 |  |

### QualityLevelClipping

Group Global, dataset id 277.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Low` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `High` | 2 | 2 |  |
| `VeryHigh` | 3 | 3 |  |
| `UltraHigh` | 4 | 4 |  |

### RangeOperator

Group Global, dataset id 278.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 | No element in the range |
| `Any` | 1 | 1 | Any element in the range |
| `All` | 2 | 2 | All elements in the range |
| `NotAll` | 3 | 3 | Not all elements in the range -> Either None or Any |

### Region

Group Global, dataset id 279. **Fixed by the engine: cannot grow by data.**

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Meta` | 0 | 0 |  |
| `Roman` | 7 | 1 |  |
| `Celtic` | 8 | 2 |  |
| `Egyptian` | 12 | 3 |  |

### RenderBorderLineTechnique

Group Global, dataset id 2040.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `DefaultNoZ` | 1 | 1 |  |
| `DefaultFade` | 2 | 2 |  |
| `ModularBuildingEffect` | 3 | 3 |  |
| `IntersectionArea` | 4 | 4 |  |
| `IntersectionBorder` | 5 | 5 |  |
| `Dashed` | 6 | 6 |  |
| `Sketchy` | 7 | 7 |  |

### RenderCondition

Group Global, dataset id 280.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ColorTransform` | 0 | 0 |  |
| `PhysicsTransform` | 1 | 1 |  |
| `DestructionTransform` | 2 | 2 |  |
| `Selected` | 3 | 3 |  |
| `Unselected` | 4 | 4 |  |
| `Common01` | 5 | 5 |  |
| `Common02` | 6 | 6 |  |
| `Common03` | 7 | 7 |  |
| `Common04` | 8 | 8 |  |
| `Common05` | 9 | 9 |  |
| `Common06` | 10 | 10 |  |
| `Common07` | 11 | 11 |  |
| `Common08` | 12 | 12 |  |
| `Common09` | 13 | 13 |  |
| `Common10` | 14 | 14 |  |
| `Common11` | 15 | 15 |  |
| `SkyDay` | 16 | 16 |  |
| `EffectShield` | 17 | 17 |  |
| `EffectRepair` | 18 | 18 |  |
| `EffectStun` | 19 | 19 |  |
| `EffectBurn` | 20 | 20 |  |
| `ShowWarningLights` | 21 | 21 |  |
| `Riot` | 22 | 22 |  |
| `RiotSpecial01` | 23 | 23 |  |
| `NoInhabitants` | 24 | 24 |  |
| `Ruin` | 25 | 25 |  |
| `Irrigated` | 27 | 26 |  |
| `GroundDecalDefault` | 28 | 27 |  |
| `GroundDecalVariation` | 29 | 28 |  |
| `Electricity` | 30 | 29 |  |
| `Common12` | 52 | 30 |  |
| `EnableShipWave` | 53 | 31 |  |

### Rotation90

Group Global, dataset id 1845.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `_0` | 3 | 0 |  |
| `_90` | 0 | 1 |  |
| `_180` | 1 | 2 |  |
| `_270` | 2 | 3 |  |

### SeasonType

Group Global, dataset id 2081.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `DrySeason` | 0 | 0 |  |
| `FloodSeason` | 1 | 1 |  |

### SectorProjectStage

Group Global, dataset id 2678.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Any` | 0 | 0 |  |
| `Delivery` | 1 | 1 |  |
| `Cooldown` | 2 | 2 |  |

### SelectionColor

Group Global, dataset id 1732.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `DefaultSelectionColor` | 1 | 0 |  |
| `ParticipantColor` | 0 | 1 |  |
| `PropertySelectionColor` | 2 | 2 |  |
| `NoColor` | 3 | 3 |  |

### SellUnitReplenishmentType

Group Global, dataset id 2429.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AfterSell` | 0 | 0 |  |
| `AfterDestruction` | 1 | 1 |  |

### SessionDirection

Group Global, dataset id 1801.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NorthEast` | 0 | 0 |  |
| `SouthEast` | 1 | 1 |  |
| `SouthWest` | 2 | 2 |  |
| `NorthWest` | 3 | 3 |  |

### SessionObjectFilter

Group Global, dataset id 1679.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Easy` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Hard` | 2 | 2 |  |

### ShipFilter

Group Global, dataset id 283.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Idle` | 1 | 1 |  |
| `Session` | 2 | 2 |  |

### ShipyardFilter

Group Global, dataset id 2125.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `All` | 0 | 0 |  |
| `Attacker` | 1 | 1 |  |
| `NonAttacker` | 2 | 2 |  |

### ShortcutPreset

Group Global, dataset id 2403.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Modern` | 2 | 0 |  |
| `Legacy` | 3 | 1 |  |

### SimpleEventType

Group Global, dataset id 284.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SessionLoad` | 8 | 0 | Needs context: GUID of the session |
| `SessionLoaded` | 9 | 1 | Signals that a single session is loaded |
| `SessionEnter` | 13 | 2 | Needs context: GUID of the session |
| `QuestObjectCollected` | 26 | 3 | Needs context: id of the quest that waits for the objects to be collected |
| `ObjectDestroyed` | 31 | 4 |  |
| `CameraSequenceEnd` | 36 | 5 |  |
| `LeaveUIState` | 57 | 6 | Triggered as soon as the UI is completely left, so after a potential close             transition is finished (also check the CloseUIState Event) |
| `GameObjectSold` | 69 | 7 |  |

### SlotType

Group Global, dataset id 285.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Coast` | 2 | 1 |  |
| `River` | 4 | 2 |  |
| `ClaimingBuilding` | 6 | 3 |  |
| `Mountain` | 7 | 4 |  |
| `WorkArea` | 15 | 5 |  |
| `Marsh` | 23 | 6 |  |

### SpawnArea

Group Global, dataset id 286.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ConstructionArea` | 0 | 0 |  |
| `Water` | 1 | 1 |  |
| `Water_01` | 2 | 2 |  |
| `Water_02` | 3 | 3 |  |
| `Underwater_01` | 4 | 4 |  |
| `Underwater_02` | 5 | 5 |  |
| `Land_01` | 6 | 6 |  |
| `Land_02` | 7 | 7 |  |
| `Land_03` | 8 | 8 |  |
| `Land_04` | 9 | 9 |  |
| `Mountain_01` | 10 | 10 |  |
| `Mountain_02` | 11 | 11 |  |
| `Campaign_01` | 12 | 12 |  |
| `Campaign_02` | 13 | 13 |  |
| `Campaign_03` | 14 | 14 |  |
| `Campaign_04` | 15 | 15 |  |
| `Campaign_05` | 20 | 16 |  |

### SubRegion

Group Global, dataset id 1822.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `PrimaryRegion` | 0 | 0 |  |
| `SecondaryRegion` | 1 | 1 |  |

### TargetMode

Group Global, dataset id 2245.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 4 | 0 |  |
| `Attack` | 19 | 1 |  |
| `Brush` | 6 | 2 |  |
| `CannotCollect` | 22 | 3 |  |
| `Collect` | 18 | 4 |  |
| `CollectOnClick` | 24 | 5 |  |
| `CoopPing` | 7 | 6 |  |
| `Copy` | 8 | 7 |  |
| `CreatePatrol` | 5 | 8 |  |
| `Customize` | 28 | 9 |  |
| `Demolish` | 2 | 10 |  |
| `Disembark` | 33 | 11 |  |
| `Embark` | 32 | 12 |  |
| `Escort` | 21 | 13 |  |
| `MoveBuilding` | 10 | 14 |  |
| `Downgrade` | 27 | 15 |  |
| `Upgrade` | 26 | 16 |  |
| `SetRallyPoint` | 11 | 17 |  |
| `UseItem` | 13 | 18 |  |
| `Walk` | 23 | 19 |  |
| `MoveFormation` | 34 | 20 |  |
| `CannotEmbark` | 35 | 21 |  |
| `CannotAttack` | 37 | 22 |  |
| `Note` | 38 | 23 |  |
| `MultiEmbark` | 39 | 24 |  |

### TrackingProgressionEventType

Group Global, dataset id 288.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `QUEST_MILESTONES` | 0 | 0 |  |
| `CORPORATION_LEVEL` | 1 | 1 |  |
| `POPULATION_LEVEL` | 2 | 2 |  |

### TradeRouteError

Group Global, dataset id 1755.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NotEnoughSlots` | 0 | 0 |  |
| `NotEnoughStations` | 1 | 1 |  |
| `IslandUnderSiege` | 2 | 2 |  |
| `NoValidPier` | 3 | 3 |  |
| `NoTradeRights` | 4 | 4 |  |
| `ConfiguredGoodNotTraded` | 5 | 5 |  |
| `LoadedGoodNeverUnloaded` | 6 | 6 |  |
| `UnloadedGoodNeverLoaded` | 7 | 7 |  |
| `GoodsDontMatch` | 8 | 8 |  |
| `StorageFull` | 9 | 9 |  |
| `StorageEmpty` | 14 | 10 |  |
| `NoGoods` | 10 | 11 |  |
| `NoShips` | 11 | 12 |  |
| `AllShipsPaused` | 12 | 13 |  |
| `LongWaitingTime` | 15 | 14 |  |
| `MismatchingGood` | 17 | 15 |  |
| `GoodsDropped` | 18 | 16 |  |
| `RiverShipOnOcean` | 19 | 17 |  |
| `OceanShipOnRiver` | 20 | 18 |  |

### TradeRouteTransportationType

Group Global, dataset id 1699.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Normal` | 0 | 0 |  |

### TradeRouteWarningType

Group Global, dataset id 1757.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Notification` | 1 | 1 |  |
| `Warning` | 2 | 2 |  |

### TraderShipProductionQueue

Group Global, dataset id 289.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `WarShip` | 0 | 0 |  |
| `TradeShip` | 1 | 1 |  |
| `SellShip` | 2 | 2 |  |
| `SellTroop` | 3 | 3 |  |
| `WarTroop` | 4 | 4 |  |

### TransportGoodsType

Group Global, dataset id 2428.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Raw` | 0 | 0 |  |
| `Intermediate` | 1 | 1 |  |
| `Needs` | 2 | 2 |  |
| `Material` | 3 | 3 |  |

### UplayProductPromotionType

Group Global, dataset id 1863.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Large` | 0 | 0 |  |
| `Medium` | 5 | 1 |  |
| `Small` | 2 | 2 |  |

### UplayProductType

Group Global, dataset id 1815.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SeasonPass` | 5 | 0 |  |
| `DLC` | 2 | 1 |  |
| `CosmeticDLC` | 7 | 2 |  |
| `PreOrderBonus` | 3 | 3 |  |
| `TwitchDrop` | 6 | 4 |  |
| `LanguagePack` | 8 | 5 |  |

### VariableModifyOperator

Group Global, dataset id 1808.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Set` | 0 | 0 |  |
| `Add` | 1 | 1 |  |
| `Subtract` | 4 | 2 |  |
| `Multiply` | 2 | 3 |  |
| `Divide` | 3 | 4 |  |

### VariationVisibleFlag

Group Global, dataset id 2332.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `random_variation_01` | 0 | 0 |  |
| `random_variation_02` | 1 | 1 |  |
| `random_variation_03` | 2 | 2 |  |

### VegetationType

Group Global, dataset id 290.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Tree` | 1 | 1 |  |

### VersionType

Group Global, dataset id 1912.

The order of the entries needs to be the order of the Releases!

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `main` | 0 | 0 |  |
| `dlc01` | 2 | 1 |  |
| `dlc02` | 3 | 2 |  |
| `dlc03` | 4 | 3 |  |
| `cdlc01` | 11 | 4 |  |
| `cdlc02` | 12 | 5 |  |
| `cdlc03` | 13 | 6 |  |
| `test` | 17 | 7 |  |

### VFXDummyVisibilityCondition

Group Global, dataset id 2708.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FloodingSeason` | 0 | 0 |  |
| `VolcanoPhase` | 1 | 1 |  |
| `Daytime` | 2 | 2 |  |
| `None` | 3 | 3 |  |

### WinLoseState

Group Global, dataset id 1771.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Win` | 0 | 0 |  |
| `Lose` | 1 | 1 |  |
| `Defeat` | 2 | 2 |  |


## Sequences

### SequenceAction

Group Sequences, dataset id 2375.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Legacy` | 0 | 0 |  |
| `Combat` | 1 | 1 |  |
| `Audience` | 2 | 2 |  |
| `Building` | 3 | 3 |  |
| `Freetime` | 4 | 4 |  |
| `Negative` | 5 | 5 |  |
| `Neutral` | 6 | 6 |  |
| `Portrait` | 7 | 7 |  |
| `Positive` | 8 | 8 |  |
| `Protest` | 9 | 9 |  |
| `Riding` | 10 | 10 |  |
| `Social` | 11 | 11 |  |
| `Transport` | 12 | 12 |  |
| `TransportIdle` | 13 | 13 |  |
| `TransportWalk` | 14 | 14 |  |
| `Work` | 15 | 15 |  |
| `Melee` | 16 | 16 |  |
| `Charge` | 17 | 17 |  |
| `Ranged` | 18 | 18 |  |
| `Door` | 19 | 19 |  |
| `Unused01` | 20 | 20 |  |
| `Unused02` | 21 | 21 |  |
| `Unused03` | 22 | 22 |  |
| `Unused04` | 23 | 23 |  |
| `Unused05` | 24 | 24 |  |
| `Unused06` | 25 | 25 |  |
| `Unused07` | 26 | 26 |  |
| `Unused08` | 27 | 27 |  |
| `Unused09` | 28 | 28 |  |
| `Unused10` | 29 | 29 |  |
| `Unused11` | 30 | 30 |  |
| `Unused12` | 31 | 31 |  |
| `Unused13` | 32 | 32 |  |
| `Unused14` | 33 | 33 |  |
| `Unused15` | 34 | 34 |  |
| `Unused16` | 35 | 35 |  |
| `Unused17` | 36 | 36 |  |
| `Unused18` | 37 | 37 |  |
| `Unused19` | 38 | 38 |  |
| `Unused20` | 39 | 39 |  |
| `Unused21` | 40 | 40 |  |
| `Unused22` | 41 | 41 |  |
| `Unused23` | 42 | 42 |  |
| `Unused24` | 43 | 43 |  |
| `Unused25` | 44 | 44 |  |
| `Unused26` | 45 | 45 |  |
| `Unused27` | 46 | 46 |  |
| `Unused28` | 47 | 47 |  |
| `Unused29` | 48 | 48 |  |
| `Unused30` | 49 | 49 |  |

### SequenceCompatibilityCategory

Group Sequences, dataset id 2713.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `TransportItem01` | 0 | 0 |  |
| `TransportItem02` | 1 | 1 |  |
| `TransportItem03` | 2 | 2 |  |
| `TransportItem04` | 3 | 3 |  |
| `TransportItem05` | 4 | 4 |  |
| `TransportItem06` | 5 | 5 |  |
| `TransportItem07` | 6 | 6 |  |
| `TransportItem08` | 7 | 7 |  |

### SequenceEvent

Group Sequences, dataset id 2377.

test

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `TestEvent` | 1 | 0 |  |
| `CitylifeDefaultIdle` | 3 | 1 |  |
| `CitylifeDefaultWalk` | 5 | 2 |  |
| `CitylifeDefaultWalkOrRun` | 74 | 3 |  |
| `CitylifeWalkOrRunChild` | 242 | 4 |  |
| `CitylifeStationary` | 21 | 5 |  |
| `CitylifeStationaryInteraction` | 22 | 6 |  |
| `CitylifeWorking` | 23 | 7 |  |
| `CitylifeTalk` | 97 | 8 |  |
| `CitylifeBuy` | 24 | 9 |  |
| `CitylifeGreet` | 99 | 10 |  |
| `CitylifePray` | 25 | 11 |  |
| `CitylifeCheer` | 98 | 12 |  |
| `CitylifeCelebrate` | 26 | 13 |  |
| `CitylifeLaydown` | 27 | 14 |  |
| `CitylifeFishing` | 28 | 15 |  |
| `CitylifeFishingWaitAtSpot` | 88 | 16 |  |
| `CitylifeDonate` | 29 | 17 |  |
| `CitylifeSit` | 30 | 18 |  |
| `CitylifeProtestStanding` | 31 | 19 |  |
| `CitylifeProtestWalking` | 32 | 20 |  |
| `CitylifeProtestStartFire` | 33 | 21 |  |
| `CitylifeFightPolice` | 34 | 22 |  |
| `CitylifeFightRioter` | 35 | 23 |  |
| `CitylifeWalkWorker` | 37 | 24 |  |
| `CitylifeWalkDrunk` | 38 | 25 |  |
| `CitylifeRunning` | 39 | 26 |  |
| `CitylifeFleeing` | 40 | 27 |  |
| `CitylifeLogisticWalkEmpty` | 41 | 28 |  |
| `CitylifeLogisticWalkFull` | 42 | 29 |  |
| `CitylifeLogisticIdleEmpty` | 43 | 30 |  |
| `CitylifeLogisticIdleFull` | 44 | 31 |  |
| `CitylifeStationaryInteractWithPerson` | 2 | 32 |  |
| `CitylifeWorkerWall` | 45 | 33 |  |
| `CitylifeWorkerFloor` | 46 | 34 |  |
| `CitylifeWorkerShovel` | 47 | 35 |  |
| `CitylifeWorkerThink` | 48 | 36 |  |
| `CitylifeWorkerHands` | 49 | 37 |  |
| `CitylifeTouristsStationary` | 50 | 38 |  |
| `CitylifeHunterWalking` | 51 | 39 |  |
| `CitylifeHunterSneaking` | 52 | 40 |  |
| `CitylifeHunterCarryPrey` | 53 | 41 |  |
| `CityLifeHunterShoot` | 75 | 42 |  |
| `CitylifeVisitingCreatureIdle` | 54 | 43 |  |
| `CitylifeVisitingCreatureWalking` | 57 | 44 |  |
| `CitylifeVisitingCreatureRunning` | 58 | 45 |  |
| `CitylifeVisitingCreatureReactToBuilding` | 59 | 46 |  |
| `CitylifeVisitingCreatureWait` | 60 | 47 |  |
| `CitylifeWoodcutterCollect` | 85 | 48 |  |
| `CitylifeWoodcutterCut` | 86 | 49 |  |
| `CitylifeWoodcutterPlant` | 87 | 50 |  |
| `CitylifeFarmerWork` | 89 | 51 |  |
| `CitylifeStageSpeaker` | 90 | 52 |  |
| `InfolayerDefault` | 10 | 53 |  |
| `InfolayerBlink` | 11 | 54 |  |
| `IncidentEffectDefault` | 12 | 55 |  |
| `FirstPersonEnterMovingBuilding` | 13 | 56 |  |
| `FirstPersonSwanCompanionIdle` | 14 | 57 |  |
| `FirstPersonSwanCompanionWalk` | 15 | 58 |  |
| `FirstPersonRenderChildIdleDefault` | 16 | 59 |  |
| `FirstPersonRenderChildWalkDefault` | 17 | 60 |  |
| `UnitDecalDefault` | 18 | 61 |  |
| `UnitDecalAttackInRange` | 19 | 62 |  |
| `GenericDeath` | 20 | 63 |  |
| `WorldMapMarkerIdle` | 55 | 64 |  |
| `WorldMapMarkerSelected` | 56 | 65 |  |
| `CollectableDefault` | 61 | 66 |  |
| `CollectableCollected` | 62 | 67 |  |
| `MeshFeedbackIdle` | 65 | 68 |  |
| `MeshFeedbackWork` | 66 | 69 |  |
| `MeshFeedbackRectruitmentProgress` | 67 | 70 |  |
| `WorkAreaPathIdle` | 68 | 71 |  |
| `WorkAreaPathWork` | 69 | 72 |  |
| `ProjectileLaunch` | 72 | 73 |  |
| `ProjectileExplode` | 73 | 74 |  |
| `AnimalLifeIdle` | 76 | 75 |  |
| `AnimalLifeWalk` | 77 | 76 |  |
| `AnimalLifeRun` | 78 | 77 |  |
| `AnimalLifeSpecial` | 79 | 78 |  |
| `AnimalLifeFly` | 80 | 79 |  |
| `AnimalLifeGlide` | 81 | 80 |  |
| `AnimalLifeLand` | 82 | 81 |  |
| `AnimalLifeBirdIdle` | 83 | 82 |  |
| `AnimalLifeBirdWalk` | 84 | 83 |  |
| `AnimalLifeSwimIdle` | 234 | 84 |  |
| `AnimalLifeSwimWalk` | 233 | 85 |  |
| `ResidentCamCoopBoringIdle` | 91 | 86 |  |
| `ResidentCamCoopBoringWalk` | 92 | 87 |  |
| `ResidentCamCoopStationary` | 93 | 88 |  |
| `ResidentCamCoopMove` | 94 | 89 |  |
| `IrrigationConnected` | 95 | 90 |  |
| `IrrigationNotConnected` | 96 | 91 |  |
| `FlotsamMove` | 100 | 92 |  |
| `FlotsamIdle` | 101 | 93 |  |
| `MilitaryRegularIdle` | 114 | 94 | Played for elements that idle while not engaged in combat. Has drawn weapon, but not in attack pose |
| `MilitaryRegularWalk` | 108 | 95 | Played for elements that are walking while not engaged in combat. Has drawn weapon, but not in attack pose |
| `MilitaryRegularJog` | 107 | 96 | Played for elements that are jogging while not engaged in combat. Has drawn weapon, but not in attack pose |
| `MilitaryRegularRun` | 106 | 97 | Played for elements that are running while not engaged in combat. Has drawn weapon, but not in attack pose |
| `MilitaryHiddenIdle` | 169 | 98 | Played for linked elements during peace times |
| `MilitaryTurnClockwiseStill` | 109 | 99 | Played for elements that have special turning animations (e.g. catapult), both while engaged and while not engaged in combat |
| `MilitaryTurnCounterClockwiseStill` | 110 | 100 | Played for elements that have special turning animations (e.g. catapult), both while engaged and while not engaged in combat |
| `MilitaryTurnClockwiseWalk` | 172 | 101 |  |
| `MilitaryTurnCounterClockwiseWalk` | 173 | 102 |  |
| `MilitaryCombatIdleMeleeFrontline` | 111 | 103 | Played in between attacks for elements that are in the frontline of melee combat |
| `MilitaryCombatIdleMeleeBackline` | 112 | 104 | Played for elements that are in the backline of melee combat while they are not being hit |
| `MilitaryCombatIdleRanged` | 118 | 105 | Played in between attacks for elements that are in ranged combat |
| `MilitaryCombatIdleTorch` | 119 | 106 | Played in between torch throws for elements that are in torch combat |
| `MilitaryCombatWalkMelee` | 104 | 107 | Played for elements that are walking while engaged in melee combat |
| `MilitaryCombatRunCharge` | 105 | 108 | Played for elements that are charging into combat (e.g. cavalry, but also some types of infantry) |
| `MilitaryCombatWalkRanged` | 122 | 109 | Played for elements that are walking while engaged in ranged combat. This happens often for non-stationary ranged attackers, e.g. the chariot |
| `MilitaryCombatWalkTorch` | 123 | 110 | Played for elements that are walking while engaged in torch combat. Can happen while throwing torches in tight areas |
| `MilitaryPerformMeleeAttack` | 116 | 111 | Played for elements that are performing a melee attack. Each sequence in this event should contain exactly one attack and be the same length |
| `MilitaryPerformRangedAttack` | 120 | 112 | Played for elements that are performing a ranged attack. Each sequence in this event should contain exactly one attack and be the same length |
| `MilitaryPerformMovingRangedAttack` | 201 | 113 | Like MilitaryPerformRangedAttack, but played for elements that are moving during their ranged attack |
| `MilitaryPerformTorchAttack` | 121 | 114 | Played for elements that are performing a torch attack. Each sequence in this event should contain exactly one attack and be the same length |
| `MilitaryPerformChargeAttack` | 154 | 115 | Played for elements that are performing a charge attack. Each sequence in this event should contain exactly one attack |
| `MilitaryReceiveHit` | 117 | 116 | Played for elements that have been hit, e.g. by a melee or ranged attack. Element holds its main weapon in this sequence event. Each sequence in this event should contain exactly one reaction to a hit |
| `MilitaryReceiveHitMelee` | 185 | 117 | Played for elements that have been hit, e.g. by a melee or ranged attack. Element holds its secondary(melee) weapon in this sequence event. Each sequence in this event should contain exactly one reaction to a hit |
| `MilitaryStunnedNonDirectional` | 115 | 118 | Played for elements that are stunned from a non directional hit, e.g. a catapult stone |
| `MilitaryStunnedDirectional` | 184 | 119 | Played for elements that are stunned from a directional hit, e.g. a catapult charge |
| `MilitaryCheer` | 113 | 120 | Played for elements that cheer after a won fight |
| `MilitaryDesert` | 103 | 121 | Played for elements that are deserting (fleeing from combat) |
| `MilitaryDeath` | 102 | 122 | Played for elements that are dying. Should contain the death animation, not loop, and end on a frame that will be hold for a good while until the remains of the element is faded out |
| `MilitaryGateOpen` | 170 | 123 |  |
| `MilitaryGateClose` | 171 | 124 |  |
| `CitylifeWorkerWalk` | 133 | 125 |  |
| `LFinspect01` | 124 | 126 |  |
| `LFtalkfriendly` | 125 | 127 |  |
| `LFtalkneutral` | 126 | 128 |  |
| `LFtalkangry` | 127 | 129 |  |
| `LFsitting01` | 128 | 130 |  |
| `LFfishwithrod` | 129 | 131 |  |
| `LFaudienceneutral` | 130 | 132 |  |
| `LFaudiencepositive` | 131 | 133 |  |
| `LFaudiencenegative` | 132 | 134 |  |
| `LFtalkAll` | 134 | 135 |  |
| `LFidleStand` | 135 | 136 |  |
| `LFcarryIndustrialGoods` | 136 | 137 |  |
| `LFcarryNaturalGoods` | 137 | 138 |  |
| `UnitRegularIdle` | 139 | 139 | Played on idling ships and towers. Not used for land units |
| `UnitRegularMovePositive` | 140 | 140 | Played on straight moving ships. Not used for land units |
| `UnitRegularMoveNegative` | 195 | 141 |  |
| `UnitRegularTurnClockwise` | 186 | 142 | Played on ships turning clockwise. Not used for land units |
| `UnitRegularTurnCounterClockwise` | 187 | 143 | Played on ships turning counter-clockwise. Not used for land units |
| `UnitCombatIdle` | 191 | 144 |  |
| `UnitCombatMovePositive` | 192 | 145 |  |
| `UnitCombatMoveNegative` | 196 | 146 |  |
| `UnitCombatTurnClockwise` | 193 | 147 |  |
| `UnitCombatTurnCounterClockwise` | 194 | 148 |  |
| `LFstandingIdle` | 142 | 149 |  |
| `LFlookingAt` | 143 | 150 |  |
| `LFpointingAndCheering` | 144 | 151 |  |
| `LFworkHammerUp` | 145 | 152 |  |
| `LFworkHammerGround` | 146 | 153 |  |
| `LFworkBroom` | 147 | 154 |  |
| `LFworkPickaxe` | 148 | 155 |  |
| `LFworkShovel` | 149 | 156 |  |
| `LFworkFarmGround` | 150 | 157 |  |
| `LFworkFarmUp` | 151 | 158 |  |
| `CitylifeIncidentResolverGesticulate` | 152 | 159 |  |
| `CitylifeLookAtDanger` | 153 | 160 |  |
| `LFtalkSooth` | 155 | 161 |  |
| `LFtalkWisper` | 156 | 162 |  |
| `LFstandDrunk` | 157 | 163 |  |
| `LFlyingCasual` | 158 | 164 |  |
| `LFpayMoney` | 159 | 165 |  |
| `LFsitDrunk` | 160 | 166 |  |
| `LFsitEat` | 161 | 167 |  |
| `LFdance01` | 162 | 168 |  |
| `LFstandDrunkBottle` | 163 | 169 |  |
| `LFpetCat` | 164 | 170 |  |
| `LFpetDog` | 165 | 171 |  |
| `LFlyingSick01` | 166 | 172 |  |
| `LFlyingSick02` | 167 | 173 |  |
| `LFstandArrested` | 168 | 174 |  |
| `CitylifeResolverResolve` | 174 | 175 |  |
| `CitylifeResolverRepair` | 175 | 176 |  |
| `ClickFeedback` | 176 | 177 |  |
| `LFlaugh` | 177 | 178 |  |
| `LFgreet` | 178 | 179 |  |
| `LFcry` | 247 | 180 |  |
| `UnitLocationMarkerSpawn` | 179 | 181 |  |
| `UnitLocationMarkerIdle` | 180 | 182 |  |
| `CitylifeWoodworkerBucketInteract` | 182 | 183 |  |
| `CitylifeWoodworkerBucketWalk` | 183 | 184 |  |
| `AqueductCisternWaterStart` | 188 | 185 |  |
| `AqueductCisternWaterStop` | 189 | 186 |  |
| `CitylifeCheerParade` | 190 | 187 |  |
| `CityLifeResolverIdle` | 202 | 188 |  |
| `FreeAreaWalkToCollect` | 203 | 189 |  |
| `FreeAreaWalkFromCollect` | 204 | 190 |  |
| `FreeAreaCollecting` | 205 | 191 |  |
| `FreeAreaCollectableIdle` | 206 | 192 |  |
| `FreeAreaCollectableWork` | 207 | 193 |  |
| `ThirdPersonNeutral` | 208 | 194 |  |
| `ThirdPersonNeutralAggressive` | 209 | 195 |  |
| `ThirdPersonAttack` | 210 | 196 |  |
| `ThirdPersonWalking` | 211 | 197 |  |
| `ThirdPersonWalkingAggressive` | 212 | 198 |  |
| `ThirdPersonRunning` | 213 | 199 |  |
| `ThirdPersonRunningAggressive` | 214 | 200 |  |
| `ThirdPersonJumping` | 215 | 201 |  |
| `ThirdPersonShieldBlock` | 216 | 202 |  |
| `ThirdPersonDeath` | 217 | 203 |  |
| `ThirdPersonRangedAttack` | 218 | 204 |  |
| `ThirdPersonDancing` | 219 | 205 |  |
| `ThirdPersonPetting` | 220 | 206 |  |
| `ThirdPersonAnimalLaying` | 221 | 207 |  |
| `ThirdPersonAnimalGettingPet` | 222 | 208 |  |
| `ThirdPersonSwimWalk` | 243 | 209 |  |
| `ThirdPersonSwimRun` | 244 | 210 |  |
| `RacerTurnLeft` | 223 | 211 |  |
| `RacerBoost` | 224 | 212 |  |
| `RacerCheerJog` | 225 | 213 |  |
| `RacerCheerRun` | 226 | 214 |  |
| `RacerCheerTurnLeft` | 227 | 215 |  |
| `RacerIdle` | 228 | 216 |  |
| `RacerJog` | 229 | 217 |  |
| `RacerRun` | 230 | 218 |  |
| `RacerFeedbackIdle` | 231 | 219 |  |
| `RacerFeedbackCheering` | 232 | 220 |  |
| `LFkidStand` | 235 | 221 |  |
| `LFkidCheer` | 236 | 222 |  |
| `LFkidTalk` | 237 | 223 |  |
| `LFkidLaugh` | 238 | 224 |  |
| `LFkidPet` | 239 | 225 |  |
| `LFkidSit` | 240 | 226 |  |
| `LFkidCry` | 241 | 227 |  |
| `CitylifeIdlePanic` | 245 | 228 |  |
| `CitylifeHurtGround` | 246 | 229 |  |
| `CaravanWalk` | 248 | 230 |  |
| `CaravanIdle` | 249 | 231 |  |

### SequenceInfo

Group Sequences, dataset id 2376.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `LegacyDefault` | 291 | 0 |  |
| `LegacyIdle` | 0 | 1 |  |
| `LegacyWalk` | 1 | 2 |  |
| `LegacyWork` | 2 | 3 |  |
| `LegacyDeath` | 3 | 4 |  |
| `LegacyTalk` | 4 | 5 |  |
| `LegacyGreet` | 5 | 6 |  |
| `LegacyBow` | 6 | 7 |  |
| `LegacyCheer` | 7 | 8 |  |
| `LegacyLookAt` | 8 | 9 |  |
| `LegacyProtest` | 9 | 10 |  |
| `LegacyLayDown` | 10 | 11 |  |
| `LegacyFishing` | 11 | 12 |  |
| `LegacyDance` | 12 | 13 |  |
| `LegacyFight` | 13 | 14 |  |
| `LegacyDrunkenWalk` | 14 | 15 |  |
| `LegacyRun` | 15 | 16 |  |
| `LegacyPanicRun` | 16 | 17 |  |
| `LegacyRiotSpecial` | 17 | 18 |  |
| `LegacyDonate` | 18 | 19 |  |
| `LegacyBuy` | 19 | 20 |  |
| `LegacyStand` | 20 | 21 |  |
| `LegacyBuild` | 21 | 22 |  |
| `LegacyExtFire` | 22 | 23 |  |
| `LegacyPray` | 23 | 24 |  |
| `LegacyProtestWalk` | 24 | 25 |  |
| `LegacyTakeOff` | 25 | 26 |  |
| `LegacyLand` | 26 | 27 |  |
| `LegacyPortraitNeutralIdle` | 27 | 28 |  |
| `LegacyPortraitNeutralTalk` | 28 | 29 |  |
| `LegacyPortraitFriendlyIdle` | 29 | 30 |  |
| `LegacyPortraitFriendlyTalk` | 30 | 31 |  |
| `LegacyWorkStaged` | 31 | 32 |  |
| `LegacyBoosted` | 32 | 33 |  |
| `LegacySitDown` | 33 | 34 |  |
| `LegacyExplode` | 34 | 35 |  |
| `LegacyIdleLoaded` | 35 | 36 |  |
| `LegacyWalkingLoaded` | 36 | 37 |  |
| `LegacyHitWood` | 37 | 38 |  |
| `LegacyHitBrick` | 38 | 39 |  |
| `LegacyHitSteel` | 39 | 40 |  |
| `LegacyHitConcrete` | 40 | 41 |  |
| `LegacyMissWater` | 41 | 42 |  |
| `LegacyMissLand` | 42 | 43 |  |
| `LegacyHit` | 43 | 44 |  |
| `LegacyPortraitAngryIdle` | 44 | 45 |  |
| `LegacyPortraitAngryTalk` | 45 | 46 |  |
| `LegacyPortraitNeutralTalkIdle` | 46 | 47 |  |
| `LegacyPortraitFriendlyTalkIdle` | 47 | 48 |  |
| `LegacyPortraitAngryTalkIdle` | 48 | 49 |  |
| `Attack` | 102 | 50 |  |
| `AttackRanged` | 103 | 51 |  |
| `Back` | 104 | 52 |  |
| `Dance` | 105 | 53 |  |
| `Die` | 106 | 54 |  |
| `Front` | 107 | 55 |  |
| `Ground` | 108 | 56 |  |
| `Hit` | 109 | 57 |  |
| `Idle` | 110 | 58 |  |
| `Jog` | 111 | 59 |  |
| `Lay` | 112 | 60 |  |
| `Load` | 113 | 61 |  |
| `Play` | 114 | 62 |  |
| `Run` | 115 | 63 |  |
| `Sit` | 116 | 64 |  |
| `Swim` | 117 | 65 |  |
| `Talk` | 118 | 66 |  |
| `TalkIdle` | 119 | 67 |  |
| `TurnLeft` | 120 | 68 |  |
| `TurnRight` | 121 | 69 |  |
| `Up` | 122 | 70 |  |
| `Walk` | 123 | 71 |  |
| `Animal` | 124 | 72 |  |
| `Build` | 125 | 73 |  |
| `Farm` | 126 | 74 |  |
| `Fish` | 127 | 75 |  |
| `Hammer` | 128 | 76 |  |
| `Shovel` | 129 | 77 |  |
| `Negative` | 130 | 78 |  |
| `Neutral` | 131 | 79 |  |
| `Panic` | 132 | 80 |  |
| `Positive` | 133 | 81 |  |
| `Romance` | 134 | 82 |  |
| `Active` | 135 | 83 |  |
| `Empty` | 136 | 84 |  |
| `Land` | 137 | 85 |  |
| `Passive` | 138 | 86 |  |
| `TakeOff` | 139 | 87 |  |
| `Interact` | 292 | 88 |  |
| `Pray` | 293 | 89 |  |
| `Cook` | 294 | 90 |  |
| `Bucket` | 295 | 91 |  |
| `Harvest` | 296 | 92 |  |
| `Inspect` | 297 | 93 |  |
| `Stomp` | 298 | 94 |  |
| `Broom` | 299 | 95 |  |
| `Axe` | 300 | 96 |  |
| `Paint` | 301 | 97 |  |
| `Torch` | 302 | 98 |  |
| `Open` | 303 | 99 |  |
| `Close` | 304 | 100 |  |
| `Sick` | 305 | 101 |  |
| `Heal` | 306 | 102 |  |
| `Stunned` | 307 | 103 |  |
| `Music` | 308 | 104 |  |
| `Captured` | 309 | 105 |  |
| `Serving` | 310 | 106 |  |
| `Transition` | 311 | 107 |  |
| `Saw` | 312 | 108 |  |

### SequenceMarker

Group Sequences, dataset id 2615.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FireProjectile` | 2 | 0 | Will spawn projectile one frame in the future of this time in the sequence at the position of the dummy "projectile_torch" and/or "projectile_ranged". Note: place dummy at the position of the sequence one frame from now |


## Dummies

### DummyMetaTagContextType

Group Dummies, dataset id 2635.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `VolcanoEffectDummyGUID` | 1 | 0 |  |


## Monuments

### MonumentBuildingType

Group Monuments, dataset id 2671.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Colosseum` | 0 | 0 |  |
| `Hippodrome` | 1 | 1 |  |

### MonumentEventDifficulty

Group Monuments, dataset id 2672.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Easy` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Hard` | 2 | 2 |  |

### MonumentEventType

Group Monuments, dataset id 2667.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Colosseum` | 0 | 0 |  |
| `HippodromeRace` | 1 | 1 |  |


## ToolOne

### ValueOperation

Group ToolOne, dataset id 295.

value operations available in ToolOne(only used by ToolOne, this dataset will not         be exported)

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Reset` | 0 |  |  |
| `ClearVector` | 1 |  |  |
| `AddVectorItem` | 2 |  |  |
| `RemoveVectorItem` | 3 |  |  |
| `OpenFile` | 4 |  |  |
| `MoveUp` | 5 |  |  |
| `MoveDown` | 6 |  |  |


## Matches

### Matchflag

Group Matches, dataset id 297.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AndNextMatch` | 0 | 0 |  |
| `OrNextMatch` | 1 | 1 |  |
| `AndNotNextMatch` | 2 | 2 |  |
| `OrNotNextMatch` | 3 | 3 |  |
| `OwnedByPlayer` | 4 | 4 |  |
| `CheckProperty` | 5 | 5 |  |
| `CheckNotProperty` | 6 | 6 |  |
| `CheckGUID` | 7 | 7 |  |
| `CheckNotGUID` | 8 | 8 |  |
| `CheckObjectType` | 9 | 9 |  |
| `NotSelf` | 10 | 10 |  |
| `SingleSelection` | 11 | 11 |  |
| `Never` | 12 | 12 |  |
| `Destructable` | 13 | 13 |  |
| `Movable` | 14 | 14 |  |
| `Buildable` | 15 | 15 |  |
| `Upgradable` | 16 | 16 |  |
| `OwnedByEnemy` | 17 | 17 |  |
| `CollectableOnSelection` | 18 | 18 |  |
| `IsCollectable` | 19 | 19 |  |
| `IsCollectableBySelection` | 22 | 20 |  |
| `EnoughStorageToCollect` | 54 | 21 |  |
| `NotSelfIgnoreMultiselection` | 23 | 22 |  |
| `Damaged` | 27 | 23 |  |
| `NotActionBlocked` | 28 | 24 |  |
| `Guardable` | 29 | 25 |  |
| `Attackable` | 30 | 26 |  |
| `IsInfectedByTypeFire` | 32 | 27 |  |
| `IsInfectedByTypeDisease` | 33 | 28 |  |
| `IsInfectedByTypeUnrest` | 34 | 29 |  |
| `IsInfectedByTypeInferno` | 42 | 30 |  |
| `IsInfectedByTypeRebellion` | 43 | 31 |  |
| `IsInfectedByTypePlague` | 44 | 32 |  |
| `IsInfectedByCategoryFire` | 45 | 33 |  |
| `IsInfectedByCategoryIllness` | 46 | 34 |  |
| `IsInfectedByCategoryRiot` | 47 | 35 |  |
| `OwnedByPirate` | 36 | 36 |  |
| `IsOnPlayerArea` | 37 | 37 | this differs from OwnedByPlayer as there are buildings (e.g. slots) which are             placed on the player area but are not owned by the player. |
| `Downgradable` | 38 | 38 |  |
| `Skinable` | 41 | 39 |  |
| `IsValidEmbarkSelection` | 49 | 40 |  |
| `IsValidEmbarkTarget` | 52 | 41 |  |
| `IsValidEmbarkTargetDisabled` | 56 | 42 |  |
| `CanCollect` | 51 | 43 |  |
| `Commandable` | 53 | 44 | For units, returns whether the unit accepts any commands right now. |

### MatchType

Group Matches, dataset id 298.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SelectionMatch1` | 0 | 0 |  |
| `SelectionMatch2` | 1 | 1 |  |
| `SelectionMatch3` | 2 | 2 |  |
| `TargetMatch1` | 3 | 3 |  |
| `TargetMatch2` | 4 | 4 |  |
| `TargetMatch3` | 5 | 5 |  |
| `DisableMatch1` | 6 | 6 |  |
| `DisableMatch2` | 7 | 7 |  |
| `DisableMatch3` | 8 | 8 |  |

### PositionCheck

Group Matches, dataset id 299.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Never` | 0 | 0 |  |
| `Always` | 1 | 1 |  |
| `Land` | 2 | 2 |  |
| `Water` | 3 | 3 |  |
| `ClaimableArea` | 4 | 4 |  |
| `DeletableMeshgraphOrPolygon` | 5 | 5 |  |
| `CloneableMeshgraphOrPolygon` | 6 | 6 |  |
| `Polygon` | 22 | 7 |  |
| `CustomizableMeshgraph` | 21 | 8 |  |
| `AlliedTerritory` | 7 | 9 | All territory owned by the player or allies, excluding water |
| `NeutralTerritory` | 8 | 10 | All territory owned by parties the player is neither allied with nor in war             with, excluding water |
| `FriendlyTerritory` | 10 | 11 | All territory ownedy by parties the player is not in war with, excluding             water |
| `EnemyTerritory` | 9 | 12 | All territory ownedy by parties the player is in war with, excluding water |
| `EnemyOrNeutralTerritory` | 11 | 13 |  |
| `AlliedOrNeutralTerritory` | 12 | 14 |  |
| `LandNonPeaceful` | 18 | 15 |  |
| `WaterAndHarbour` | 13 | 16 |  |


## GUI

### BenchmarkData

Group GUI, dataset id 2562.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Date` | 38 | 0 |  |
| `CPU` | 0 | 1 |  |
| `Cores` | 1 | 2 |  |
| `RAM` | 2 | 3 |  |
| `GraphicsCard` | 3 | 4 |  |
| `Driver` | 4 | 5 |  |
| `VRAM` | 5 | 6 |  |
| `OSVersion` | 20 | 7 |  |
| `Preset` | 6 | 8 |  |
| `Upscaling` | 39 | 9 |  |
| `DLSSQuality` | 40 | 10 |  |
| `DLSSModel` | 41 | 11 |  |
| `XeSSQuality` | 42 | 12 |  |
| `FSRQuality` | 43 | 13 |  |
| `Antialiasing` | 54 | 14 |  |
| `TextureQuality` | 45 | 15 |  |
| `LightingQuality` | 46 | 16 |  |
| `ShadowQuality` | 47 | 17 |  |
| `WaterQuality` | 48 | 18 |  |
| `ObjectQuality` | 49 | 19 |  |
| `ViewDistance` | 50 | 20 |  |
| `TerrainQuality` | 51 | 21 |  |
| `Raytracing` | 52 | 22 |  |
| `Crowds` | 53 | 23 |  |
| `Resolution` | 7 | 24 |  |
| `WindowMode` | 8 | 25 |  |
| `RenderScore` | 9 | 26 |  |
| `CPUScore` | 10 | 27 |  |
| `IOScore` | 11 | 28 |  |
| `FinalScore` | 12 | 29 |  |
| `AverageFPS` | 13 | 30 |  |
| `Top5FPS` | 14 | 31 |  |
| `Low5FPS` | 15 | 32 |  |
| `GPUBound` | 16 | 33 |  |
| `AverageLogicFPS` | 17 | 34 |  |
| `Top5LogicFPS` | 18 | 35 |  |
| `Low5LogicFPS` | 19 | 36 |  |
| `DLSSRayReconstruction` | 55 | 37 |  |
| `Reflex` | 56 | 38 |  |
| `XELL` | 57 | 39 |  |
| `AntiLag` | 58 | 40 |  |
| `FrameGen` | 59 | 41 |  |
| `DLSSFrameGen` | 60 | 42 |  |
| `XESSFrameGen` | 61 | 43 |  |
| `FSRFrameGen` | 62 | 44 |  |

### BuildGridDisplay

Group GUI, dataset id 2621.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `On` | 0 | 0 |  |
| `Only90` | 1 | 1 |  |
| `Off` | 2 | 2 |  |

### BuildModeDragCategory

Group GUI, dataset id 2156.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `Streets` | 2 | 1 |  |
| `Fields` | 1 | 2 |  |
| `GraphSreet` | 3 | 3 |  |

### BuildModeDragTypes

Group GUI, dataset id 2124.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `TwoStep` | 1 | 0 | Multiple Objects will be placed in two steps. The first button press starts             the drag process, the second button press finishes it. |
| `DragOnly` | 2 | 1 | Multiple Objects can only be placed via dragging. A single button press             without dragging will place a single object. |
| `Hybrid` | 3 | 2 | A combination of the TwoStep and the DragOnly type. A single object can only             be placed using two button presses. |

### BuildModeGridCategory

Group GUI, dataset id 1887.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FreeAreaProductivity` | 0 | 0 |  |
| `Default` | 4 | 1 |  |
| `Module_Radius` | 1 | 2 |  |
| `ModuleOwner_Radius` | 2 | 3 |  |
| `MeshGraph_Canal` | 6 | 4 |  |
| `MeshGraph_NoCanal` | 10 | 5 |  |
| `SelectedBuilding` | 8 | 6 |  |

### BuildModeGridTileCategory

Group GUI, dataset id 1888.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Blocked_Invisible` | 1 | 0 |  |
| `Default` | 0 | 1 |  |
| `Irrigated_Land` | 4 | 2 |  |
| `IrrigationMissing` | 2 | 3 |  |
| `FreeAreaUsed` | 22 | 4 | e.g overlap with marsh free area |
| `FreeAreaUsedForest` | 3 | 5 | overlap with forest free area |
| `FreeAreaUsedMeadow` | 18 | 6 | overlap with meadow free area |
| `FreeAreaUsed_Irrigated` | 7 | 7 |  |
| `FreeAreaUsed_IrrigationMissing` | 8 | 8 |  |
| `Trees` | 13 | 9 |  |
| `TreesNotUsable` | 20 | 10 |  |
| `Meadow` | 19 | 11 |  |
| `Blocked_Visible` | 17 | 12 |  |
| `IrrigatedLandPrediction` | 23 | 13 |  |
| `IrrigatedLandFuture` | 25 | 14 |  |

### ColorBlindMode

Group GUI, dataset id 2442.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Deuteranopia` | 1 | 1 |  |
| `Protanopia` | 2 | 2 |  |
| `Tritanopia` | 3 | 3 |  |
| `HighContrast` | 4 | 4 |  |

### ConstructionMenuBuildSetting

Group GUI, dataset id 2603.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NonBlueprint` | 0 | 0 |  |
| `RectangularModuleMode` | 1 | 1 |  |
| `MeshGraphPath` | 7 | 2 |  |
| `DiagonalBuild` | 2 | 3 |  |
| `RegionalUpgrade` | 3 | 4 |  |
| `CopyModifier` | 4 | 5 |  |
| `DemolishModifier` | 5 | 6 |  |
| `UpgradeModifier` | 6 | 7 |  |
| `CreateStamp` | 8 | 8 |  |
| `UseFarmField` | 9 | 9 |  |

### ConstructionMenuMode

Group GUI, dataset id 2468.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Buildings` | 0 | 0 |  |
| `Ships` | 2 | 1 |  |
| `Units` | 3 | 2 |  |
| `Favorites` | 5 | 3 |  |
| `Lodes` | 4 | 4 |  |
| `Ornaments` | 1 | 5 |  |

### ConstructionMenuOrnamentsMode

Group GUI, dataset id 2115.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `OrnamentsCategory` | 1 | 0 |  |
| `OrnamentsSource` | 0 | 1 |  |

### ConstructionMode

Group GUI, dataset id 302.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `Tree` | 5 | 1 |  |
| `Street` | 7 | 2 |  |
| `Aqueduct` | 9 | 3 |  |
| `Wall` | 10 | 4 |  |
| `Canal` | 11 | 5 |  |
| `Polygon` | 12 | 6 |  |
| `Hedge` | 13 | 7 |  |
| `Sewer` | 14 | 8 |  |

### ContextualCommands

Group GUI, dataset id 2059.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Pause` | 2 | 0 |  |
| `Resume` | 3 | 1 |  |
| `BuildModule` | 4 | 2 |  |
| `UpgradeBlueprintMain` | 7 | 3 |  |
| `UpgradeBlueprintAll` | 8 | 4 |  |
| `ShowShipTransferUI` | 9 | 5 |  |
| `UnloadAllGoods` | 10 | 6 |  |
| `ShowActiveTradeUI` | 11 | 7 |  |
| `UpgradeRuin` | 12 | 8 |  |
| `Upgrade` | 13 | 9 |  |
| `BuildTradingPost` | 16 | 10 |  |
| `CoopPing` | 17 | 11 |  |
| `Rotate` | 23 | 12 |  |
| `ChangeVariation` | 24 | 13 |  |
| `BuildCanal` | 25 | 14 |  |
| `BuildAqueduct` | 26 | 15 |  |
| `ToggleFavorite` | 28 | 16 |  |
| `AddNote` | 29 | 17 |  |
| `ShowNote` | 30 | 18 |  |

### CosmeticContentType

Group GUI, dataset id 2714.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Overview` | 0 | 0 |  |
| `Ornaments` | 1 | 1 |  |
| `Patterns` | 2 | 2 |  |
| `Skins` | 3 | 3 |  |
| `Profile` | 4 | 4 |  |
| `Music` | 5 | 5 |  |

### DestructionType

Group GUI, dataset id 304.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `StreetsAndBridges` | 0 | 0 |  |
| `Production` | 1 | 1 |  |
| `Residents` | 2 | 2 |  |
| `Public` | 3 | 3 |  |
| `Logistic` | 4 | 4 |  |
| `Other` | 5 | 5 |  |

### DiplomacyCharacterEffect

Group GUI, dataset id 2606.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Alliance` | 0 | 0 |  |
| `Item` | 1 | 1 |  |

### DiplomacySlotType

Group GUI, dataset id 2616.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Rival` | 0 | 0 |  |
| `Pirate` | 1 | 1 |  |
| `Emperor` | 2 | 2 |  |
| `EmperorPowerStruggle` | 3 | 3 |  |
| `Player` | 4 | 4 |  |
| `Undiscovered` | 5 | 5 |  |
| `EmptyPirate` | 6 | 6 |  |
| `EmptyRival` | 7 | 7 |  |

### DragType

Group GUI, dataset id 305.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ItemSocket` | 1 | 0 |  |
| `CargoProductStack` | 2 | 1 |  |
| `CargoItemStack` | 3 | 2 |  |
| `StorageProductStack` | 4 | 3 |  |
| `StorageItemStack` | 5 | 4 |  |
| `SharedTransferItem` | 8 | 5 |  |
| `ActiveTradeBuyStack` | 13 | 6 |  |

### EconomyStatsCategory

Group GUI, dataset id 1848.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Production` | 1 | 0 |  |
| `Governance` | 6 | 1 |  |
| `Effects` | 8 | 2 |  |
| `Warehouse` | 9 | 3 |  |
| `Item` | 10 | 4 |  |

### EconomyStatsItemCategory

Group GUI, dataset id 2712.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ItemLocation` | 0 | 0 |  |
| `ItemSource` | 1 | 1 |  |

### EconomyStatsProductionCategory

Group GUI, dataset id 2465.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ProductionOverTime` | 0 | 0 |  |
| `BuildingList` | 1 | 1 |  |

### EconomyStatsStorageCategory

Group GUI, dataset id 2706.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `TradeRoutes` | 0 | 0 |  |
| `PassiveTrade` | 1 | 1 |  |
| `StockOverTime` | 2 | 2 |  |

### FeatureButton

Group GUI, dataset id 2638.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `QuestTracker` | 0 | 0 |  |
| `Notifications` | 1 | 1 |  |
| `TechTree` | 2 | 2 |  |
| `Religion` | 3 | 3 |  |
| `Prestige` | 4 | 4 |  |
| `TradeRoute` | 5 | 5 |  |
| `Diplomacy` | 6 | 6 |  |

### GamepadActionContext

Group GUI, dataset id 1969.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Global` | 8 | 0 |  |
| `Session` | 0 | 1 |  |
| `WorldMap` | 4 | 2 |  |
| `SelectedObject` | 1 | 3 |  |
| `Focus` | 3 | 4 |  |
| `Postcard` | 10 | 5 |  |
| `BuildMode` | 2 | 6 |  |
| `PaMSy` | 9 | 7 |  |
| `Popup` | 18 | 8 |  |
| `Video` | 12 | 9 |  |
| `GameOver` | 13 | 10 |  |
| `Infocorner` | 19 | 11 |  |
| `DayNight` | 20 | 12 |  |

### GamepadAdaptiveTriggerEffect

Group GUI, dataset id 2218.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ResidentCameraRun` | 0 | 0 |  |
| `ResidentCameraSpawnWater` | 13 | 1 |  |
| `ResidentCameraRunOffStreet` | 14 | 2 |  |
| `OpenConstructionMenu` | 24 | 3 |  |
| `OpenNavigationMenu` | 25 | 4 |  |

### GamepadAdaptiveTriggerEffectType

Group GUI, dataset id 2233.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `WeaponMode` | 0 | 0 |  |
| `FeedbackMode` | 1 | 1 |  |
| `SlopeFeedbackMode` | 2 | 2 |  |
| `VibrationMode` | 3 | 3 |  |

### GamepadButtonEventType

Group GUI, dataset id 1964.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Press` | 0 | 0 |  |
| `Release` | 1 | 1 | Either ShortRelease or LongRelease fired |
| `ShortRelease` | 6 | 2 |  |
| `Hold` | 2 | 3 |  |
| `DoubleTap` | 3 | 4 |  |

### GamepadButtonRemappingType

Group GUI, dataset id 2149.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ButtonTypes` | 0 | 0 |  |
| `ButtonActions` | 1 | 1 |  |

### GamepadButtonType

Group GUI, dataset id 1961.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `A` | 0 | 0 |  |
| `B` | 1 | 1 |  |
| `X` | 2 | 2 |  |
| `Y` | 3 | 3 |  |
| `DpadUp` | 15 | 4 |  |
| `DpadDown` | 16 | 5 |  |
| `DpadLeft` | 17 | 6 |  |
| `DpadRight` | 18 | 7 |  |
| `LB` | 4 | 8 |  |
| `RB` | 5 | 9 |  |
| `LT` | 6 | 10 |  |
| `RT` | 7 | 11 |  |
| `LSB` | 8 | 12 |  |
| `RSB` | 9 | 13 |  |
| `View` | 19 | 14 |  |
| `Menu` | 20 | 15 |  |
| `AnyButton` | 21 | 16 |  |

### GamepadDisplayMovement

Group GUI, dataset id 2157.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `LeftAnyDirection` | 7 | 1 |  |
| `LeftHorizontalDirection` | 1 | 2 |  |
| `LeftVerticalDirection` | 2 | 3 |  |
| `LeftStickLeft` | 8 | 4 |  |
| `LeftStickRight` | 9 | 5 |  |
| `RightAnyDirection` | 3 | 6 |  |
| `RightHorizontalDirection` | 4 | 7 |  |
| `RightVerticalDirection` | 5 | 8 |  |
| `RightStickLeft` | 10 | 9 |  |
| `RightStickRight` | 11 | 10 |  |
| `DpadAnyDirection` | 12 | 11 |  |
| `DpadHorizontalDirection` | 13 | 12 |  |
| `DpadVerticalDirection` | 14 | 13 |  |
| `Share` | 16 | 14 |  |

### GamepadSelectionOrder

Group GUI, dataset id 2022.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Size` | 0 | 0 |  |
| `Distance` | 1 | 1 |  |
| `SizeAndDistance` | 2 | 2 |  |
| `GridDistanceClockwise` | 5 | 3 |  |

### GamepadVibrationEffect

Group GUI, dataset id 2217.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `BuildObject` | 0 | 0 |  |
| `BuildObjectBlueprint` | 1 | 1 |  |
| `UpgradeObject` | 2 | 2 |  |
| `BuildToolMoveStart` | 3 | 3 |  |
| `BuildToolMoveEnd` | 4 | 4 |  |
| `BuildToolCopyObject` | 5 | 5 |  |
| `BuildToolDemolishObject` | 6 | 6 |  |
| `EnterWorldMap` | 7 | 7 |  |
| `ShipCommandMove` | 8 | 8 |  |
| `ShipCommandEscort` | 9 | 9 |  |
| `ShipCommandPickUp` | 10 | 10 |  |
| `ShipCommandAttack` | 11 | 11 |  |
| `ShipCommandUseItem` | 12 | 12 |  |
| `CombatProjectileLaunch` | 23 | 13 |  |
| `CombatProjectileImpact` | 24 | 14 |  |
| `IncidentExplosion` | 27 | 15 |  |

### GamesetupNavigationPages

Group GUI, dataset id 2436.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ProfileCustomization` | 0 | 0 |  |
| `DifficultySetup` | 1 | 1 |  |
| `DlcActivation` | 7 | 2 |  |
| `GovernorsSetup` | 2 | 3 |  |
| `Overview` | 6 | 4 |  |

### GranaryOverflowUIStates

Group GUI, dataset id 2683.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SlightOverflow` | 0 | 0 |  |
| `Overflow` | 1 | 1 |  |
| `CriticalOverflow` | 2 | 2 |  |

### GUIColors

Group GUI, dataset id 308.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `OrangeHighlight` | 0 | 0 |  |
| `Red` | 1 | 1 |  |
| `Green` | 2 | 2 |  |
| `GreenLight1` | 3 | 3 |  |
| `GreenLight2` | 4 | 4 |  |
| `GreyBase` | 5 | 5 |  |
| `GreyLight1` | 6 | 6 |  |
| `GreyLight2` | 7 | 7 |  |
| `GreyLight3` | 8 | 8 |  |
| `GreyLight4` | 9 | 9 |  |
| `GreyLight5` | 10 | 10 |  |
| `GreyDark1` | 11 | 11 |  |
| `GreyDark2` | 12 | 12 |  |
| `GreyDark3` | 13 | 13 |  |
| `TorquoiseComplementaryOverlay` | 14 | 14 |  |
| `TorquoiseComplementaryLight1` | 15 | 15 |  |
| `TorquoiseComplementaryLight3` | 16 | 16 |  |
| `TorquoiseComplementaryLight4` | 17 | 17 |  |
| `TorquoiseComplementaryLight5` | 18 | 18 |  |
| `TorquoiseComplementaryLight6` | 19 | 19 |  |
| `TorquoiseComplementaryDark1` | 20 | 20 |  |
| `TorquoiseComplementaryDark2` | 21 | 21 |  |
| `RedDark1` | 22 | 22 |  |
| `MagentaTint` | 23 | 23 |  |
| `OrangeHighlightLight1` | 24 | 24 |  |
| `OrangeHighlightDark1` | 25 | 25 |  |
| `OrangeHighlightDark2` | 26 | 26 |  |
| `TorquoiseGreen` | 27 | 27 |  |
| `Violet` | 28 | 28 |  |
| `Yellow` | 29 | 29 |  |
| `BlueLight` | 30 | 30 |  |
| `White` | 31 | 31 |  |
| `None` | 32 | 32 |  |
| `TorquoiseIbarra` | 33 | 33 |  |
| `BlueLeiSheng` | 34 | 34 |  |
| `CorporationColorPlayer` | 35 | 35 |  |
| `CorporationColorIbarra` | 36 | 36 |  |
| `CorporationColorCassian` | 37 | 37 |  |
| `CorporationColorUsoyev` | 38 | 38 |  |
| `CorporationColorLeiSheng` | 39 | 39 |  |
| `CorporationColorSaayman` | 40 | 40 |  |

### GUIState

Group GUI, dataset id 309.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ObjectMenuTrader` | 63 | 0 |  |
| `ObjectmenuResidence` | 22 | 1 |  |
| `ObjectmenuProduction` | 23 | 2 |  |
| `ObjectmenuForeign` | 34 | 3 |  |
| `ObjectMenuKontor` | 36 | 4 |  |
| `ObjectMenuLighthouse` | 85 | 5 |  |
| `ObjectmenuMonument` | 37 | 6 |  |
| `ObjectmenuMonumentEvent` | 25 | 7 |  |
| `Monument` | 24 | 8 |  |
| `Statistics` | 57 | 9 |  |
| `Research` | 46 | 10 |  |
| `Diplomacy` | 6 | 11 |  |
| `NarrativeSequence` | 74 | 12 |  |
| `ActiveTrade` | 15 | 13 |  |
| `PressDemoOutro` | 79 | 14 |  |
| `Achievements` | 81 | 15 | test |
| `NoMenu` | 84 | 16 | Used for pamsys where we do not have any specific menu |
| `QuestTracker` | 86 | 17 |  |
| `HippodromeEvent` | 87 | 18 |  |

### HighscoreType

Group GUI, dataset id 1929.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `GlobalCostsScore` | 0 | 0 |  |
| `GlobalProductionScore` | 1 | 1 |  |
| `GlobalStorageScore` | 2 | 2 |  |
| `TradeShipScore` | 4 | 3 |  |
| `MilitaryShipScore` | 3 | 4 |  |
| `AirshipScore` | 5 | 5 |  |
| `CompletedSetsScore` | 6 | 6 |  |
| `SocketedItemsScore` | 7 | 7 |  |
| `DiscoveredItemsScore` | 8 | 8 |  |

### HighscoreUICardType

Group GUI, dataset id 2142.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Population` | 0 | 0 |  |
| `SessionBalance` | 1 | 1 |  |
| `GlobalCost` | 2 | 2 |  |
| `Production` | 3 | 3 |  |
| `TopProduction` | 4 | 4 |  |
| `Storage` | 5 | 5 |  |
| `TopStorage` | 6 | 6 |  |
| `TradeShips` | 7 | 7 |  |
| `MilitaryShips` | 14 | 8 |  |
| `AirShips` | 8 | 9 |  |
| `CompletedSets` | 9 | 10 |  |
| `SocketedItems` | 10 | 11 |  |
| `DiscoveredItems` | 11 | 12 |  |

### HighscoreUISubCategory

Group GUI, dataset id 1928.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `GlobalCostsCategory` | 0 | 0 |  |
| `GlobalProductionCategory` | 1 | 1 |  |
| `GlobalStorageCategory` | 2 | 2 |  |
| `FleetCategory` | 3 | 3 |  |
| `ItemCategory` | 4 | 4 |  |

### HudMode

Group GUI, dataset id 2539.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Stretched` | 0 | 0 |  |
| `Centered` | 1 | 1 |  |

### InputAllowDevices

Group GUI, dataset id 2654.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `All` | 0 | 0 |  |
| `GamepadOnly` | 1 | 1 |  |
| `MouseKeyboardOnly` | 2 | 2 |  |

### ItemCollectionCategory

Group GUI, dataset id 2695.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Unowned` | 1 | 0 |  |
| `Owned` | 0 | 1 |  |

### ItemSocketItemUsage

Group GUI, dataset id 2701.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `HippodromeRace` | 0 | 0 |  |
| `HippodromeTestRace` | 1 | 1 |  |

### KeyboardKeyType

Group GUI, dataset id 2092.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Back` | 1 | 1 |  |
| `Tab` | 2 | 2 |  |
| `Return` | 3 | 3 |  |
| `Shift` | 4 | 4 |  |
| `Control` | 5 | 5 |  |
| `Alt` | 6 | 6 |  |
| `Pause` | 7 | 7 |  |
| `CapsLock` | 8 | 8 |  |
| `Escape` | 9 | 9 |  |
| `Space` | 10 | 10 |  |
| `PageUp` | 11 | 11 |  |
| `PageDown` | 12 | 12 |  |
| `End` | 13 | 13 |  |
| `Home` | 14 | 14 |  |
| `Left` | 15 | 15 |  |
| `Up` | 16 | 16 |  |
| `Right` | 17 | 17 |  |
| `Down` | 18 | 18 |  |
| `Print` | 19 | 19 |  |
| `Insert` | 20 | 20 |  |
| `Delete` | 21 | 21 |  |
| `Digit0` | 22 | 22 |  |
| `Digit1` | 23 | 23 |  |
| `Digit2` | 24 | 24 |  |
| `Digit3` | 25 | 25 |  |
| `Digit4` | 26 | 26 |  |
| `Digit5` | 27 | 27 |  |
| `Digit6` | 28 | 28 |  |
| `Digit7` | 29 | 29 |  |
| `Digit8` | 30 | 30 |  |
| `Digit9` | 31 | 31 |  |
| `A` | 32 | 32 |  |
| `B` | 33 | 33 |  |
| `C` | 34 | 34 |  |
| `D` | 35 | 35 |  |
| `E` | 36 | 36 |  |
| `F` | 37 | 37 |  |
| `G` | 38 | 38 |  |
| `H` | 39 | 39 |  |
| `I` | 40 | 40 |  |
| `J` | 41 | 41 |  |
| `K` | 42 | 42 |  |
| `L` | 43 | 43 |  |
| `M` | 44 | 44 |  |
| `N` | 45 | 45 |  |
| `O` | 46 | 46 |  |
| `P` | 47 | 47 |  |
| `Q` | 48 | 48 |  |
| `R` | 49 | 49 |  |
| `S` | 50 | 50 |  |
| `T` | 51 | 51 |  |
| `U` | 52 | 52 |  |
| `V` | 53 | 53 |  |
| `W` | 54 | 54 |  |
| `X` | 55 | 55 |  |
| `Y` | 56 | 56 |  |
| `Z` | 57 | 57 |  |
| `LGui` | 58 | 58 |  |
| `RGui` | 59 | 59 |  |
| `Apps` | 60 | 60 |  |
| `Numpad0` | 61 | 61 |  |
| `Numpad1` | 62 | 62 |  |
| `Numpad2` | 63 | 63 |  |
| `Numpad3` | 64 | 64 |  |
| `Numpad4` | 65 | 65 |  |
| `Numpad5` | 66 | 66 |  |
| `Numpad6` | 67 | 67 |  |
| `Numpad7` | 68 | 68 |  |
| `Numpad8` | 69 | 69 |  |
| `Numpad9` | 70 | 70 |  |
| `NumpadMultiply` | 71 | 71 |  |
| `NumpadAdd` | 72 | 72 |  |
| `NumpadSubtract` | 73 | 73 |  |
| `NumpadDecimal` | 74 | 74 |  |
| `NumpadDivide` | 75 | 75 |  |
| `F1` | 76 | 76 |  |
| `F2` | 77 | 77 |  |
| `F3` | 78 | 78 |  |
| `F4` | 79 | 79 |  |
| `F5` | 80 | 80 |  |
| `F6` | 81 | 81 |  |
| `F7` | 82 | 82 |  |
| `F8` | 83 | 83 |  |
| `F9` | 84 | 84 |  |
| `F10` | 85 | 85 |  |
| `F11` | 86 | 86 |  |
| `F12` | 87 | 87 |  |
| `NumLock` | 88 | 88 |  |
| `ScrollLock` | 89 | 89 |  |
| `Plus` | 91 | 90 |  |
| `Comma` | 92 | 91 |  |
| `Minus` | 93 | 92 |  |
| `Decimal` | 94 | 93 |  |
| `Grave` | 98 | 94 |  |
| `Oem1_UE` | 90 | 95 | ';:' for US, 'Ü' for DE |
| `Oem2_NumberSign` | 95 | 96 | '/?' for US, '#' for DE |
| `Oem3_OE` | 96 | 97 | '`~' for US, 'Ö' for DE |
| `Oem4_SS` | 97 | 98 | '[{' for US, ß for DE |
| `Oem6_Akut` | 99 | 99 | ']}' for US, ´ for DE |
| `Oem7_AE` | 100 | 100 | ''"' for US, Ä for DE |
| `Oem102_SmallerSign` | 101 | 101 | "<>" or "\\|" on RT 102-key kbd. |

### KeyboardLayout

Group GUI, dataset id 2091.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `QWERTY` | 0 | 0 |  |
| `QWERTZ` | 1 | 1 |  |
| `AZERTY` | 2 | 2 |  |

### KeyEventType

Group GUI, dataset id 1860.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `OnUp` | 0 | 0 |  |
| `OnDown` | 1 | 1 |  |

### LighthouseForbiddenType

Group GUI, dataset id 2495.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Generic` | 1 | 0 |  |
| `War` | 0 | 1 |  |
| `Ruin` | 2 | 2 |  |

### LoadingUiHintInputDevice

Group GUI, dataset id 2162.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AllInputDevices` | 0 | 0 |  |
| `OnlyMouseAndKeyboard` | 1 | 1 |  |
| `OnlyGamepad` | 2 | 2 |  |

### MetaAccountNavigationPages

Group GUI, dataset id 2530.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Statistics` | 1 | 0 |  |
| `HallOfFame` | 0 | 1 |  |
| `Achievements` | 2 | 2 |  |

### MinimapButtonTypes

Group GUI, dataset id 2660.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `DayNight` | 0 | 0 |  |
| `CoopPing` | 2 | 1 |  |
| `QuickNavigation` | 3 | 2 |  |
| `SwitchSession` | 4 | 3 |  |
| `MountainSlot` | 5 | 4 |  |
| `RiverSlot` | 6 | 5 |  |
| `Fertilities` | 7 | 6 |  |
| `LimitedLodes` | 8 | 7 |  |
| `NotesTool` | 9 | 8 |  |

### MinimapFilters

Group GUI, dataset id 311.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Kontors` | 1 | 0 |  |
| `Villas` | 12 | 1 |  |
| `Quest` | 2 | 2 |  |
| `Ships` | 4 | 3 |  |
| `Units` | 17 | 4 |  |
| `LightHouses` | 16 | 5 |  |
| `WindDirection` | 5 | 6 |  |
| `IslandState` | 6 | 7 |  |

### MouseButtonType

Group GUI, dataset id 2486.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Left` | 0 | 0 |  |
| `Middle` | 1 | 1 |  |
| `Right` | 2 | 2 |  |
| `X1` | 3 | 3 |  |
| `X2` | 4 | 4 |  |

### OnScreenUiType

Group GUI, dataset id 2691.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `UnitBanner` | 0 | 0 |  |
| `Flyout` | 3 | 1 |  |
| `Notes` | 1 | 2 |  |
| `QuestValidationWindow` | 4 | 3 |  |
| `TakeoverBanner` | 5 | 4 |  |

### OptionsPage

Group GUI, dataset id 2395.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Display` | 0 | 0 |  |
| `Graphics` | 1 | 1 |  |
| `Audio` | 2 | 2 |  |
| `ControlsMK` | 3 | 3 |  |
| `ControlsGamepad` | 4 | 4 |  |
| `Gameplay` | 5 | 5 |  |
| `Interface` | 6 | 6 |  |
| `Language` | 7 | 7 |  |

### PauseMenuButton

Group GUI, dataset id 2411.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `PostcardView` | 0 | 0 |  |
| `TimeOfDay` | 1 | 1 |  |
| `ResumeGame` | 2 | 2 |  |
| `Options` | 3 | 3 |  |
| `Save` | 4 | 4 |  |
| `Load` | 5 | 5 |  |
| `GameSetup` | 6 | 6 |  |
| `Store` | 7 | 7 |  |
| `UbisoftConnect` | 8 | 8 |  |
| `Exit` | 9 | 9 |  |
| `PhotoMode` | 11 | 10 |  |
| `Surrender` | 13 | 11 |  |
| `Quit` | 14 | 12 |  |

### PortraitMenuType

Group GUI, dataset id 1781.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `VideoLeft` | 0 | 0 |  |
| `VideoRight` | 1 | 1 |  |
| `NarrativeSequenceLeft` | 38 | 2 |  |
| `NarrativeSequenceRight` | 39 | 3 |  |
| `Residence` | 2 | 4 |  |
| `Production` | 20 | 5 |  |
| `Trader` | 21 | 6 |  |
| `Foreign` | 28 | 7 |  |
| `Lighthouse` | 42 | 8 |  |
| `CharacterNotification` | 3 | 9 |  |
| `DiplomacySelected` | 4 | 10 |  |
| `DiplomacyComparison` | 5 | 11 |  |
| `DiplomacyPowerStruggleLeft` | 50 | 12 |  |
| `DiplomacyPowerStruggleRight` | 51 | 13 |  |
| `PowerStruggleRight` | 49 | 14 |  |
| `PowerStruggleLeft` | 48 | 15 |  |
| `Reputation` | 46 | 16 |  |
| `QuestBook` | 7 | 17 |  |
| `Monument` | 32 | 18 |  |
| `WarDeclaration` | 37 | 19 |  |
| `MilitaryTakeover` | 41 | 20 |  |
| `SettleIsland` | 40 | 21 |  |
| `ExplainerPopup` | 43 | 22 |  |
| `MainTitle` | 47 | 23 |  |
| `GameSetup` | 44 | 24 |  |
| `GameSetupOverviewPlayer` | 53 | 25 |  |
| `GameSetupOverviewRivals` | 54 | 26 |  |
| `CampaignCharacterSelection` | 45 | 27 |  |
| `HallOfFameReward` | 52 | 28 |  |

### ProductionRawResourceType

Group GUI, dataset id 2463.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `River` | 0 | 0 |  |
| `Mountain` | 1 | 1 |  |
| `Coastal` | 2 | 2 |  |
| `Forest` | 3 | 3 |  |
| `Marsh` | 4 | 4 |  |
| `Meadow` | 5 | 5 |  |
| `Embankment` | 6 | 6 |  |

### RecipeListType

Group GUI, dataset id 1924.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 5 | 0 |  |
| `Diner` | 0 | 1 |  |
| `Cafe` | 1 | 2 |  |
| `Bar` | 2 | 3 |  |
| `Factory` | 3 | 4 |  |
| `Forest` | 4 | 5 |  |
| `AssemblyLine` | 6 | 6 |  |
| `LuxuryDiner` | 7 | 7 |  |
| `DepartmentStore` | 8 | 8 |  |
| `FurnitureStore` | 9 | 9 |  |
| `Pharmacy` | 10 | 10 |  |
| `Manufacture` | 11 | 11 |  |
| `Farm` | 12 | 12 |  |
| `AlternativeProduction` | 13 | 13 |  |
| `DropGood` | 14 | 14 |  |
| `PostOffice` | 15 | 15 |  |

### RomanizationStage

Group GUI, dataset id 2498.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FirstChoice` | 0 | 0 | The first time the player has to make the romanization choice in that reason. |
| `SecondUpgrade` | 1 | 1 | When the player has gone through the first choice they made and wen to the highest tier of that choice. The popup is triggered, when you use the generic upgrade tool. |

### SelectionUI

Group GUI, dataset id 310.

The type of menu that should be associated with an asset

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Generic` | 0 | 0 |  |
| `Kontor` | 14 | 1 |  |
| `Warehouse` | 8 | 2 |  |
| `Slot` | 46 | 3 |  |
| `SlotGhost` | 12 | 4 |  |
| `Residence` | 1 | 5 |  |
| `Production` | 2 | 6 |  |
| `PublicService` | 5 | 7 |  |
| `Monument` | 3 | 8 |  |
| `MonumentEvent` | 25 | 9 |  |
| `ShipUnit` | 11 | 10 | Shows VehicleMenu (not for own vehicles) |
| `Recruitment` | 15 | 11 |  |
| `LandUnit` | 19 | 12 |  |
| `Blueprint` | 21 | 13 |  |
| `Drainage` | 31 | 14 |  |
| `Aqueduct` | 45 | 15 |  |
| `Lighthouse` | 48 | 16 |  |
| `CityInstitution` | 49 | 17 |  |
| `Religion` | 50 | 18 |  |
| `TradePier` | 51 | 19 |  |
| `Villa` | 53 | 20 |  |
| `Guesthouse` | 59 | 21 |  |
| `Defensive` | 56 | 22 |  |
| `Ruin` | 58 | 23 |  |
| `Note` | 60 | 24 |  |
| `MusicHall` | 61 | 25 |  |
| `Depot` | 62 | 26 |  |

### ShipListCategories

Group GUI, dataset id 1751.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `All` | 0 | 0 |  |
| `Idle` | 2 | 1 |  |
| `Transit` | 6 | 2 |  |
| `TradeRoute` | 3 | 3 |  |
| `Escorting` | 5 | 4 |  |

### ShopSceneTabs

Group GUI, dataset id 2460.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Highlight` | 0 | 0 |  |
| `DLC` | 1 | 1 |  |
| `CDLC` | 2 | 2 |  |

### ShortcutContext

Group GUI, dataset id 319.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 13 | 0 |  |
| `Menu` | 0 | 1 |  |
| `Session` | 1 | 2 |  |
| `WorldMap` | 10 | 3 |  |
| `VideoCameraSequence` | 2 | 4 |  |
| `TextInput` | 3 | 5 |  |
| `PostcardView` | 4 | 6 |  |
| `Pause` | 5 | 7 |  |
| `Pausemenu` | 11 | 8 |  |
| `Popup` | 7 | 9 |  |
| `Chat` | 12 | 10 |  |

### StampPopupFolderType

Group GUI, dataset id 2707.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MoveToRoot` | 0 | 0 |  |
| `AddNewFolder` | 1 | 1 |  |
| `MoveToFolder` | 2 | 2 |  |

### StaticHelpType

Group GUI, dataset id 1919.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 16 | 0 |  |
| `Default` | 5 | 1 |  |
| `HowToBuild_ConstructionMenu` | 63 | 2 |  |
| `HowToBuild_Ornaments` | 64 | 3 |  |
| `HowToBuild_ConstructionMaterial` | 65 | 4 |  |
| `HowToBuild_Streets` | 66 | 5 |  |
| `HowToBuild_StreetRange` | 67 | 6 |  |
| `HowToBuild_BlueprintMode` | 69 | 7 |  |
| `HowToBuild_ConstructingBlueprints` | 71 | 8 |  |
| `HowToBuild_Tools` | 73 | 9 |  |
| `HowToBuild_ContextualCommands` | 75 | 10 |  |
| `HowToBuild_Ruins` | 76 | 11 |  |
| `TradingPosts_IslandStorage` | 78 | 12 |  |
| `TradingPosts_StorageCapacity` | 79 | 13 |  |
| `TradingPosts_LoadingRamps` | 80 | 14 |  |
| `TradingPosts_Piers` | 81 | 15 |  |
| `MetaResources_Coins` | 82 | 16 |  |
| `MetaResources_GameOver` | 83 | 17 |  |
| `Residents_BasicNeeds` | 87 | 18 |  |
| `Residents_UpgradingResidences` | 88 | 19 |  |
| `Residents_LuxuryNeeds` | 89 | 20 |  |
| `Residents_Happiness` | 90 | 21 |  |
| `Residents_UnlockingNeeds` | 91 | 22 |  |
| `Residents_PausingNeeds` | 92 | 23 |  |
| `Residents_Workforce` | 94 | 24 |  |
| `Residents_WorkforceShortage` | 95 | 25 |  |
| `Residents_CommuterPiers` | 96 | 26 |  |
| `Production_InputOutput` | 99 | 27 |  |
| `Production_Productivity` | 100 | 28 |  |
| `Production_BonusProductivity` | 101 | 29 |  |
| `Production_ProcessingTime` | 103 | 30 |  |
| `Production_TransportCarts` | 104 | 31 |  |
| `Production_TransportCartsCapacity` | 105 | 32 |  |
| `Production_DistributionOfGoods` | 106 | 33 |  |
| `Production_AnimalFarms` | 107 | 34 |  |
| `Production_CropFarms` | 108 | 35 |  |
| `Production_ForestryBuildings` | 109 | 36 |  |
| `Production_CoastalBuildings` | 110 | 37 |  |
| `Production_SlotBuildings` | 111 | 38 |  |
| `Production_WorkingConditions` | 113 | 39 |  |
| `PublicServices_PublicServices` | 115 | 40 |  |
| `Incidents_Incidents` | 116 | 41 |  |
| `Incidents_CityInstitutions` | 118 | 42 |  |
| `Islands_FertilitiesDeposits` | 119 | 43 |  |
| `Islands_SettlingIslands` | 121 | 44 |  |
| `Islands_Minimap` | 122 | 45 |  |
| `Islands_RegionMap` | 124 | 46 |  |
| `Islands_Worldmap` | 125 | 47 |  |
| `Islands_IslandShares` | 127 | 48 |  |
| `Islands_HostileTakeover` | 131 | 49 |  |
| `Ships_ShipTypes` | 133 | 50 |  |
| `Ships_ShipTasks` | 134 | 51 |  |
| `Ships_ShipMenu` | 136 | 52 |  |
| `Ships_TransferringGoods` | 138 | 53 |  |
| `Ships_NavalCombat` | 140 | 54 |  |
| `Ships_Stances` | 141 | 55 |  |
| `Ships_HarbourDefenses` | 142 | 56 |  |
| `Ships_ShipItems` | 143 | 57 |  |
| `Ships_IslandWar` | 144 | 58 |  |
| `Ships_MilitaryTakeover` | 146 | 59 |  |
| `Ships_Shipyards` | 148 | 60 |  |
| `Items_ItemTypes` | 151 | 61 |  |
| `Items_ItemSources` | 152 | 62 |  |
| `Trading_ActiveTrade` | 160 | 63 |  |
| `Trading_PassiveTrade` | 161 | 64 |  |
| `Trading_TradeRoutes` | 163 | 65 |  |
| `Trading_TradeRoutesExample` | 165 | 66 |  |
| `Trading_Advanced` | 167 | 67 |  |
| `Trading_Trousbleshooting` | 168 | 68 |  |
| `Trading_OilRoutes` | 169 | 69 |  |
| `Diplomacy_Reputation` | 170 | 70 |  |
| `Diplomacy_Actions` | 171 | 71 |  |
| `Diplomacy_Treaties` | 172 | 72 |  |
| `Diplomacy_Comparison` | 173 | 73 |  |
| `Rivals_Rivals` | 174 | 74 |  |
| `Rivals_Traders` | 175 | 75 |  |
| `Rivals_Pirates` | 176 | 76 |  |
| `Electricity_Electricity` | 177 | 77 |  |
| `Newspaper_Newspaper` | 178 | 78 |  |
| `Newspaper_Propaganda` | 179 | 79 |  |
| `Quests_Quests` | 181 | 80 |  |
| `Quests_Questtracker` | 182 | 81 |  |
| `WorldsFair_WorldsFair` | 187 | 82 |  |
| `Statistics_Production` | 188 | 83 |  |
| `Statistics_Storage` | 189 | 84 |  |
| `Statistics_Finance` | 190 | 85 |  |
| `Statistics_Population` | 191 | 86 |  |
| `Statistics_Items` | 192 | 87 |  |
| `Misc_Archive` | 194 | 88 |  |

### StatisticBuildingState

Group GUI, dataset id 1857.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Ruin` | 1 | 0 |  |
| `Pause` | 2 | 1 |  |

### StatisticGraphTexture

Group GUI, dataset id 1854.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Line` | 0 | 0 |  |
| `Dots` | 1 | 1 |  |
| `RectBigger` | 2 | 2 |  |
| `RectLarge` | 3 | 3 |  |
| `RectSmall` | 4 | 4 |  |

### StatisticScreenGovernanceCategory

Group GUI, dataset id 2461.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Ornaments` | 0 | 0 |  |
| `CityInstitutions` | 1 | 1 |  |
| `HarborBuildings` | 2 | 2 |  |
| `Infrastructure` | 3 | 3 |  |
| `ProductionBuildings` | 4 | 4 |  |
| `PublicServices` | 5 | 5 |  |
| `MilitaryBuildings` | 6 | 6 |  |
| `Effects` | 7 | 7 |  |

### StatisticScreenGovernanceSubCategory

Group GUI, dataset id 2457.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Maintenance` | 0 | 0 |  |
| `Effects` | 1 | 1 |  |
| `BaseAttributes` | 2 | 2 |  |

### StreetOverlayGradientType

Group GUI, dataset id 1868.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Blueprint` | 2 | 0 |  |
| `Paused` | 3 | 1 |  |
| `Regular` | 0 | 2 |  |
| `Selection` | 1 | 3 |  |

### SubtitlesColorOption

Group GUI, dataset id 2435.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoColors` | 0 | 0 |  |
| `SpeakerColored` | 1 | 1 |  |
| `SpeakerAndTextColored` | 2 | 2 |  |

### TextPopupLayout

Group GUI, dataset id 1698.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Letter` | 0 | 0 |  |
| `DiaryPage1` | 1 | 1 |  |
| `DiaryPage2` | 2 | 2 |  |
| `DiaryPage3` | 3 | 3 |  |
| `LetterThreat` | 4 | 4 |  |
| `LetterQuest` | 5 | 5 |  |
| `NadaskyJournal1` | 9 | 6 |  |
| `NadaskyJournal2` | 10 | 7 |  |
| `NadaskyJournal3` | 11 | 8 |  |
| `RichardsonLog` | 12 | 9 |  |
| `VascoContract` | 13 | 10 |  |
| `JohnsNotes1` | 14 | 11 |  |
| `JohnsNotes2` | 15 | 12 |  |
| `JohnsNotes3` | 16 | 13 |  |
| `JohnsNotes4` | 17 | 14 |  |
| `JohnsNotes5` | 18 | 15 |  |
| `JohnsNotes6` | 19 | 16 |  |
| `WidlifeWolfSketch` | 21 | 17 |  |
| `WidlifeMooseSketch` | 22 | 18 |  |
| `WidlifeBearSketch` | 23 | 19 |  |
| `JohnsLogbook` | 24 | 20 |  |
| `MilitaryLogs` | 28 | 21 |  |
| `EnbesanHistory1` | 29 | 22 |  |
| `EnbesanHistory2` | 30 | 23 |  |
| `EnbesanHistory3` | 31 | 24 |  |
| `EnbesanHistory4` | 32 | 25 |  |
| `EnbesanHistory5` | 33 | 26 |  |
| `EnbesanHistory6` | 43 | 27 |  |
| `EnbesanHistory7` | 44 | 28 |  |
| `EnbesanHistory8` | 46 | 29 |  |
| `EnbesanHistory9` | 47 | 30 |  |
| `KiryasJournal1` | 34 | 31 |  |
| `KiryasJournal2` | 35 | 32 |  |
| `KiryasJournal3` | 36 | 33 |  |
| `BeekeeperList` | 38 | 34 |  |
| `CartographyArch` | 39 | 35 |  |
| `CartographyGraveyard` | 40 | 36 |  |
| `CartographyPrideRock` | 41 | 37 |  |
| `CartographyWaterfall` | 42 | 38 |  |
| `TextBook` | 48 | 39 |  |
| `QueensLetter` | 51 | 40 |  |
| `RomanceLetter` | 52 | 41 |  |
| `ParaventPoster` | 53 | 42 |  |
| `TowerOfBabel` | 54 | 43 |  |
| `CollosusFeet` | 55 | 44 |  |
| `TarotCard` | 56 | 45 |  |
| `RansomNote` | 57 | 46 |  |
| `GoneSister1` | 58 | 47 |  |
| `GoneSister2` | 59 | 48 |  |
| `GoneSister3` | 60 | 49 |  |
| `GoneSister4` | 61 | 50 |  |
| `LeadingToTheBrother` | 62 | 51 |  |
| `PalomaEnding01` | 63 | 52 |  |
| `PalomaEnding02` | 64 | 53 |  |
| `PalomaEnding03` | 65 | 54 |  |
| `Postcard01` | 66 | 55 |  |
| `Postcard02` | 67 | 56 |  |
| `Postcard03` | 68 | 57 |  |
| `Postcard04` | 69 | 58 |  |

### TitleButton

Group GUI, dataset id 2522.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NewGame` | 0 | 0 |  |
| `LoadGame` | 1 | 1 |  |
| `Options` | 2 | 2 |  |
| `Credits` | 3 | 3 |  |
| `UbisoftConnect` | 4 | 4 |  |
| `QuitGame` | 5 | 5 |  |
| `Shop` | 6 | 6 |  |
| `Benchmark` | 7 | 7 |  |
| `HallOfFame` | 8 | 8 |  |

### TradeRouteErrorDisplayType

Group GUI, dataset id 2158.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoError` | 0 | 0 |  |
| `Hint` | 1 | 1 |  |
| `Warning` | 2 | 2 |  |
| `Error` | 3 | 3 |  |

### TradeRouteIslandAction

Group GUI, dataset id 2586.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `RemoveStation` | 0 | 0 |  |
| `MoveStation` | 1 | 1 |  |
| `OpenTradingOptions` | 2 | 2 |  |

### TradeRouteOverviewAction

Group GUI, dataset id 1913.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `RenameGroup` | 0 | 0 |  |
| `CreateGroup` | 1 | 1 |  |
| `DeleteGroup` | 2 | 2 |  |
| `DeleteTradeRoute` | 3 | 3 |  |
| `RemoveFromGroup` | 4 | 4 |  |
| `MoveToGroup` | 5 | 5 |  |
| `NoGroup` | 6 | 6 |  |
| `RenameRoute` | 8 | 7 |  |
| `DuplicateRoute` | 9 | 8 |  |
| `ShowRouteStatistics` | 10 | 9 |  |

### TradeRouteShipAction

Group GUI, dataset id 2585.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `StartShip` | 0 | 0 |  |
| `PauseShip` | 1 | 1 |  |
| `DiscardCargo` | 2 | 2 |  |
| `JumpTo` | 3 | 3 |  |
| `RemoveShip` | 4 | 4 |  |

### TutorialCondition

Group GUI, dataset id 1734.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Click` | 0 | 0 |  |
| `Hover` | 1 | 1 |  |
| `Selected` | 2 | 2 |  |
| `HintClosed` | 4 | 3 |  |
| `AutoCompleteTimer` | 5 | 4 |  |
| `Visibility` | 7 | 5 |  |
| `UIStateVisible` | 8 | 6 |  |

### TutorialConditionUIState

Group GUI, dataset id 2099.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `RadialSelection` | 8 | 0 |  |
| `RadialConstruction` | 0 | 1 |  |
| `RadialOrnament` | 1 | 2 |  |
| `RadialLodes` | 2 | 3 |  |
| `RadialShipList` | 3 | 4 |  |
| `RadialUnitList` | 4 | 5 |  |

### TutorialUiHintAnchor

Group GUI, dataset id 1737.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Top` | 0 | 0 |  |
| `Left` | 1 | 1 |  |
| `Right` | 4 | 2 |  |
| `Bottom` | 3 | 3 |  |
| `TopRight` | 5 | 4 |  |
| `BottomRight` | 6 | 5 |  |
| `BottomLeft` | 7 | 6 |  |
| `TopLeft` | 8 | 7 |  |
| `AutoDetectionInnerCircle` | 9 | 8 |  |
| `AutoDetectionOuterCircle` | 10 | 9 |  |

### TutorialUiHintEndCondition

Group GUI, dataset id 1794.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Selection` | 1 | 1 |  |
| `Time` | 2 | 2 |  |
| `Deselection` | 4 | 3 |  |
| `IsMoving` | 5 | 4 |  |

### TutorialUiHintType

Group GUI, dataset id 1745.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `UIElement` | 1 | 1 |  |
| `Object` | 2 | 2 |  |

### TutorialUiStyle

Group GUI, dataset id 2715.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AutoDetection` | 0 | 0 | HintType = UIElement: Use TutorialStyle, HintType = Object: Use NormalStyle |
| `Normal` | 1 | 1 | Default UI Color (blueish) |
| `Tutorial` | 2 | 2 | Tutorial Style (redish color) |
| `PointOfInterest` | 3 | 3 | Blue color with additional decoration for points of interest |
| `NewFeature` | 4 | 4 |  |

### UICirclePointerType

Group GUI, dataset id 1930.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 9 | 0 |  |
| `North` | 0 | 1 |  |
| `NorthEast` | 1 | 2 |  |
| `East` | 2 | 3 |  |
| `SouthEast` | 3 | 4 |  |
| `South` | 4 | 5 |  |
| `SouthWest` | 5 | 6 |  |
| `West` | 6 | 7 |  |
| `NorthWest` | 7 | 8 |  |

### UiFeatureLink

Group GUI, dataset id 2699.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Diplomacy` | 1 | 0 |  |
| `StatisticsAttribute` | 2 | 1 |  |
| `StatisticsItemCaptain` | 5 | 2 |  |
| `StatisticsItemGeneric` | 10 | 3 |  |
| `StatisticsItemSpecialist` | 6 | 4 |  |
| `StatisticsPassiveTrade` | 7 | 5 |  |
| `StatisticsProduction` | 0 | 6 |  |
| `StatisticsStorage` | 8 | 7 |  |
| `StatisticsTradeRoute` | 4 | 8 |  |
| `Visitors` | 3 | 9 |  |

### UIPreloadCategory

Group GUI, dataset id 2094.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `ObjectMenu` | 1 | 1 |  |
| `Fullscreen` | 2 | 2 |  |

### UiScaling

Group GUI, dataset id 2445.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MonitorSmall` | 0 | 0 |  |
| `MonitorMedium` | 1 | 1 |  |
| `MonitorBig` | 2 | 2 |  |
| `TelevisionSmall` | 3 | 3 |  |
| `TelevisionMedium` | 4 | 4 |  |
| `TelevisionBig` | 5 | 5 |  |

### UnitCommands

Group GUI, dataset id 2420.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ChangeSpeed` | 0 | 0 |  |
| `Contextual` | 7 | 1 |  |
| `CreateTradeRoute` | 8 | 2 |  |
| `Deploy` | 2 | 3 |  |
| `Destroy` | 18 | 4 |  |
| `DisembarkAll` | 10 | 5 |  |
| `Dispand` | 14 | 6 |  |
| `Encamp` | 3 | 7 |  |
| `Escort` | 13 | 8 |  |
| `Halt` | 12 | 9 |  |
| `MoveFormation` | 1 | 10 |  |
| `Patrol` | 6 | 11 |  |
| `RemoveTradeRoute` | 16 | 12 |  |
| `Sell` | 17 | 13 |  |
| `ShowTradeRoute` | 4 | 14 |  |
| `ShowTradeRouteStatistics` | 23 | 15 |  |
| `SwitchProvince` | 5 | 16 |  |
| `ToggleTradeRoute` | 15 | 17 |  |
| `Trade` | 11 | 18 |  |
| `Transfer` | 9 | 19 |  |
| `ToggleBehaviorCompletedNotifications` | 19 | 20 |  |
| `ChangeHome` | 20 | 21 |  |
| `EmbarkAll` | 21 | 22 |  |
| `SwitchStance` | 22 | 23 |  |

### UnitShipGroupCategory

Group GUI, dataset id 2622.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Penteconter` | 0 | 0 |  |
| `Trireme` | 1 | 1 |  |
| `Quinquireme` | 2 | 2 |  |

### UnitTroopGroupCategory

Group GUI, dataset id 2624.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Infantry` | 0 | 0 |  |
| `Cavalry` | 1 | 1 |  |
| `Siege` | 2 | 2 |  |

### UnitUiStates

Group GUI, dataset id 2591.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Idle` | 0 | 0 |  |
| `Move` | 1 | 1 |  |
| `Attacking` | 2 | 2 |  |
| `InCombat` | 3 | 3 |  |
| `AttackAggressive` | 4 | 4 |  |
| `MoveEvasive` | 5 | 5 |  |
| `Embark` | 6 | 6 |  |
| `Disembark` | 7 | 7 |  |
| `Patrol` | 8 | 8 |  |
| `Collect` | 9 | 9 |  |
| `SwitchSession` | 10 | 10 |  |
| `Escort` | 11 | 11 |  |
| `Desert` | 12 | 12 |  |
| `Halt` | 13 | 13 |  |
| `Trading` | 14 | 14 |  |
| `TradingWarning` | 15 | 15 |  |
| `OnShip` | 16 | 16 |  |
| `Encamped` | 17 | 17 |  |
| `Shipwrecked` | 19 | 18 |  |

### VideoEvents

Group GUI, dataset id 2488.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SetSessionRendering` | 0 | 0 |  |
| `ExecuteAction` | 2 | 1 |  |


## Achievements

### AchievementCategory

Group Achievements, dataset id 251.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `General` | 5 | 0 |  |

### AchievementDifficulty

Group Achievements, dataset id 252.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Bronze` | 0 | 0 |  |
| `Silver` | 1 | 1 |  |
| `Gold` | 2 | 2 |  |

### AchievementRewardCategory

Group Achievements, dataset id 253.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `OrnamentalBuildings` | 0 | 0 |  |
| `Portraits` | 1 | 1 |  |
| `Colors` | 2 | 2 |  |
| `CompanyLogos` | 3 | 3 |  |


## Audio

### AudioMarkerType

Group Audio, dataset id 323.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Start` | 0 | 0 |  |
| `Stop` | 1 | 1 |  |
| `End` | 2 | 2 |  |

### AudioQuadrantDirection

Group Audio, dataset id 2347.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FrontRight` | 1 | 0 |  |
| `FrontLeft` | 0 | 1 |  |
| `RearLeft` | 3 | 2 |  |
| `RearRight` | 2 | 3 |  |

### CommandBarkType

Group Audio, dataset id 1776.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Selection` | 0 | 0 |  |
| `SelectionDamaged` | 5 | 1 |  |
| `AttackCommand` | 1 | 2 |  |
| `MoveCommand` | 2 | 3 |  |
| `EscortCommand` | 3 | 4 |  |
| `PatrolCommand` | 4 | 5 |  |
| `DropCommand` | 6 | 6 | Only exists for airships |

### EnvironmentType

Group Audio, dataset id 324.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `CoastRock` | 3 | 1 |  |
| `CoastSand` | 2 | 2 |  |
| `FieldGeneric` | 10 | 3 |  |
| `Forest` | 5 | 4 |  |
| `Lake` | 19 | 5 |  |
| `LakeShore` | 29 | 6 |  |
| `Marsh` | 30 | 7 |  |
| `Meadow` | 4 | 8 |  |
| `Mountain` | 12 | 9 |  |
| `MountainTop` | 6 | 10 |  |
| `ResidenceRomanT1` | 14 | 11 |  |
| `ResidenceRomanT2` | 32 | 12 |  |
| `ResidenceRomanT3` | 33 | 13 |  |
| `ResidenceRomanT4` | 34 | 14 |  |
| `ResidenceCelticT1` | 15 | 15 |  |
| `ResidenceCelticT2` | 35 | 16 |  |
| `ResidenceCelticT3` | 36 | 17 |  |
| `ResidenceCelticRomanizedT2` | 17 | 18 |  |
| `ResidenceCelticRomanizedT3` | 16 | 19 |  |
| `Sea` | 1 | 20 |  |
| `SeaClose` | 31 | 21 |  |
| `BuildingResidence` | 8 | 22 |  |
| `BuildingIndustry` | 9 | 23 |  |
| `Harbor` | 11 | 24 |  |
| `Fog` | 13 | 25 |  |
| `IncidentFire` | 38 | 26 |  |
| `IncidentIllness` | 39 | 27 |  |
| `IncidentRiot` | 40 | 28 |  |
| `RiverCrossing` | 41 | 29 |  |
| `Embankment` | 42 | 30 |  |
| `Desert` | 43 | 31 |  |
| `SeaCalm` | 44 | 32 |  |
| `ResidenceEgyptT1` | 45 | 33 |  |
| `ResidenceEgyptT2` | 46 | 34 |  |
| `ResidenceEgyptT3` | 47 | 35 |  |
| `ResidenceEgyptRomanizedT2` | 48 | 36 |  |
| `ResidenceEgyptRomanizedT3` | 49 | 37 |  |

### GameAudioState

Group Audio, dataset id 325.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `InGame` | 0 | 0 |  |
| `InFullScreenMenu` | 1 | 1 |  |
| `InCredits` | 20 | 2 |  |
| `InBink` | 3 | 3 |  |
| `InCameraSequence` | 4 | 4 |  |
| `InTitle` | 5 | 5 |  |
| `PreGame` | 6 | 6 | Initial state before any other UI (e.g. TitleScreen) overrides it. |
| `InLoading` | 9 | 7 |  |
| `PreTitle` | 12 | 8 | Everything which happens before seeing the title screen the first time             (epilepsy warning etc.) |
| `InPauseMenu` | 21 | 9 |  |
| `InGenPopup` | 23 | 10 |  |
| `InTransition` | 24 | 11 |  |
| `InWorldMap` | 25 | 12 |  |
| `InSplashScreen` | 27 | 13 |  |
| `HallOfFame` | 28 | 14 |  |

### GlobalSoundGameObjects

Group Audio, dataset id 326.

Used by the Soundengine to Register SoundEmitters for Global Sounds like UI or         Music

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `GUISound` | 0 | 0 |  |
| `ConsoleDebug` | 1 | 1 |  |
| `BuildModeConstruct` | 2 | 2 |  |
| `BuildModeDestruct` | 15 | 3 |  |
| `BuildModeWaypoint` | 16 | 4 |  |
| `Music` | 3 | 5 |  |
| `CameraSequences` | 4 | 6 |  |
| `Voice2D` | 5 | 7 |  |
| `Environment` | 6 | 8 |  |
| `AmbientMood` | 7 | 9 |  |
| `Murmur1` | 8 | 10 |  |
| `Murmur2` | 9 | 11 |  |
| `Murmur3` | 10 | 12 |  |
| `Murmur4` | 11 | 13 |  |
| `MultiAction` | 12 | 14 | Stuff like upgrade rect / build rect / demolish rect (?) |
| `UnitWaypoint` | 14 | 15 |  |
| `Volcano` | 17 | 16 |  |
| `CameraShake` | 18 | 17 |  |

### MaterialType

Group Audio, dataset id 1785.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NONE` | 9 | 0 |  |
| `BLDDirt` | 0 | 1 |  |
| `BLDStone` | 1 | 2 |  |
| `BLDBrick` | 4 | 3 |  |
| `BLDConcrete` | 10 | 4 |  |
| `BLDSteel` | 12 | 5 |  |
| `BLDField` | 13 | 6 |  |
| `BLDWood` | 18 | 7 |  |
| `BLDMud` | 19 | 8 |  |
| `BLDGrass` | 20 | 9 |  |
| `BLDSand` | 21 | 10 |  |
| `BLDWater` | 22 | 11 |  |
| `BLDLand` | 23 | 12 |  |
| `BLDCoal` | 24 | 13 |  |
| `BLDSoil` | 25 | 14 |  |
| `BLDGrain` | 26 | 15 |  |
| `BLDStreetDirt` | 27 | 16 |  |
| `BLDStreetStone` | 28 | 17 |  |
| `BLDBridgeWood` | 29 | 18 |  |
| `BLDBridgeStone` | 30 | 19 |  |
| `UNTArmoredBody` | 31 | 20 |  |
| `UNTBody` | 32 | 21 |  |
| `UNTShipWood` | 33 | 22 |  |
| `UNTSiegeEngineWood` | 34 | 23 |  |
| `ENVCoastRock` | 35 | 24 |  |
| `ENVCoastSand` | 36 | 25 |  |
| `ENVFieldGeneric` | 37 | 26 |  |
| `ENVForest` | 38 | 27 |  |
| `ENVLake` | 39 | 28 |  |
| `ENVLakeShore` | 40 | 29 |  |
| `ENVMarsh` | 41 | 30 |  |
| `ENVMeadow` | 42 | 31 |  |
| `ENVMountain` | 43 | 32 |  |
| `ENVMountainTop` | 44 | 33 |  |
| `ENVResidenceRomanT1` | 45 | 34 |  |
| `ENVResidenceRomanT2` | 46 | 35 |  |
| `ENVResidenceRomanT3` | 47 | 36 |  |
| `ENVResidenceRomanT4` | 48 | 37 |  |
| `ENVResidenceCelticT1` | 49 | 38 |  |
| `ENVResidenceCelticT2` | 50 | 39 |  |
| `ENVResidenceCelticT3` | 51 | 40 |  |
| `ENVResidenceRomanCelticT2` | 52 | 41 |  |
| `ENVResidenceRomanCelticT3` | 53 | 42 |  |
| `ENVSea` | 54 | 43 |  |
| `ENVSeaClose` | 55 | 44 |  |
| `ENVBuildingResidence` | 56 | 45 |  |
| `ENVBuildingIndustry` | 57 | 46 |  |
| `ENVHarbor` | 58 | 47 |  |
| `ENVFog` | 59 | 48 |  |
| `ENVRiverCrossing` | 60 | 49 |  |
| `ENVDesert` | 61 | 50 |  |

### MurmurType

Group Audio, dataset id 327.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `IncidentRiot` | 1 | 1 |  |
| `IncidentFire` | 44 | 2 |  |
| `IncidentIllness` | 46 | 3 |  |
| `Workshop` | 10 | 4 |  |
| `Mine` | 11 | 5 |  |
| `Villa` | 146 | 6 |  |
| `Harbor` | 148 | 7 |  |
| `Colosseum_Default` | 150 | 8 |  |
| `Farms` | 155 | 9 |  |
| `MarshBuildings` | 157 | 10 |  |
| `Public_General` | 190 | 11 |  |
| `ResidentialPeasants` | 159 | 12 |  |
| `ResidentialPlebeians` | 160 | 13 |  |
| `ResidentialEquites` | 161 | 14 |  |
| `ResidentialPatricians` | 162 | 15 |  |
| `ResidentialTribesmen` | 163 | 16 |  |
| `ResidentialSmiths` | 164 | 17 |  |
| `ResidentialMystics` | 165 | 18 |  |
| `ResidentialMerchants` | 166 | 19 |  |
| `ResidentialNobles` | 167 | 20 |  |
| `Generic` | 168 | 21 |  |
| `IslandAtWar` | 169 | 22 |  |
| `RivalDorian` | 170 | 23 |  |
| `RivalTarragon` | 171 | 24 |  |
| `RivalZarai` | 172 | 25 |  |
| `RivalLivia` | 173 | 26 |  |
| `RivalAthr` | 174 | 27 |  |
| `RivalConcordia` | 175 | 28 |  |
| `RivalNeferneru` | 176 | 29 |  |
| `TraderManx` | 177 | 30 |  |
| `TraderProcurator` | 178 | 31 |  |
| `TraderDiana` | 179 | 32 |  |
| `TraderValeria` | 180 | 33 |  |
| `PirateVoada` | 181 | 34 |  |
| `PirateKaeso` | 182 | 35 |  |
| `ItemDorian` | 183 | 36 |  |
| `ItemTarragon` | 184 | 37 |  |
| `ItemZarai` | 185 | 38 |  |
| `ItemLivia` | 186 | 39 |  |
| `ItemAthr` | 187 | 40 |  |
| `ItemConcordia` | 188 | 41 |  |
| `ItemNeferneru` | 189 | 42 |  |
| `MilitaryBuildings` | 194 | 43 |  |
| `Ornament_Tree` | 195 | 44 |  |
| `Ornament_FlowerBush` | 196 | 45 |  |
| `Ornament_Pillar` | 197 | 46 |  |
| `Ornament_RomanStatue` | 198 | 47 |  |
| `Ornament_WellFountain` | 199 | 48 |  |
| `Ornament_Brazier` | 200 | 49 |  |
| `Ornament_CelticStatue` | 201 | 50 |  |
| `Ornament_CelticRitual` | 202 | 51 |  |
| `Ornament_Pavillion` | 203 | 52 |  |
| `Ornament_Barge` | 204 | 53 |  |
| `Ornament_Lighthouse` | 205 | 54 |  |
| `Ornament_Wreck` | 206 | 55 |  |
| `Colosseum_Gladiator` | 214 | 56 |  |
| `Colosseum_Naumachia` | 215 | 57 |  |
| `Public_Market` | 216 | 58 |  |
| `Public_Bathhouse` | 217 | 59 |  |
| `Public_Forum` | 218 | 60 |  |
| `Public_Temple` | 219 | 61 |  |
| `Public_Grammaticus` | 220 | 62 |  |
| `Public_Theatre` | 221 | 63 |  |
| `Public_Tavern` | 222 | 64 |  |
| `Public_GamblingHouse` | 223 | 65 |  |
| `Public_Grove` | 224 | 66 |  |
| `Public_Barrow` | 225 | 67 |  |
| `Public_Hall` | 226 | 68 |  |
| `Public_Sports` | 227 | 69 |  |
| `Public_School` | 228 | 70 |  |
| `Public_Fanum` | 229 | 71 |  |
| `Public_Hearth` | 230 | 72 |  |
| `DLC01_TraderCaecilia` | 231 | 73 |  |
| `DLC03_Public_Aqueduct` | 252 | 74 |  |
| `DLC03_Public_Library` | 251 | 75 |  |
| `DLC03_Public_Market` | 254 | 76 |  |
| `DLC03_Public_Sanctuary` | 253 | 77 |  |
| `DLC03_ResidentialThreshers` | 232 | 78 |  |
| `DLC03_ResidentialPotters` | 233 | 79 |  |
| `DLC03_ResidentialPriests` | 234 | 80 |  |
| `DLC03_ResidentialScribes` | 235 | 81 |  |
| `DLC03_ResidentialGymnasiarchs` | 236 | 82 |  |
| `DLC03_RivalDecimus` | 237 | 83 |  |
| `DLC03_ItemDecimus` | 238 | 84 |  |
| `DLC03_TraderHeron` | 239 | 85 |  |
| `DLC03_Public_FireCamp` | 240 | 86 |  |
| `DLC03_Public_Tomb` | 241 | 87 |  |
| `DLC03_Public_Oberservatory` | 242 | 88 |  |
| `DLC03_Public_Apothecary` | 243 | 89 |  |
| `DLC03_Pyramid` | 244 | 90 |  |
| `DLC03_TraderKandis` | 245 | 91 |  |
| `DLC03_TraderValeriaCrocs` | 246 | 92 |  |
| `DLC03_TraderValeriaHippos` | 247 | 93 |  |
| `DLC03_TraderValeriaJackals` | 248 | 94 |  |
| `DLC02_Hippodrome` | 249 | 95 |  |
| `DLC02_Hippodrome_Race` | 250 | 96 |  |

### SelectionOwnershipState

Group Audio, dataset id 2529.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Own` | 0 | 0 |  |
| `Ally` | 1 | 1 |  |
| `Neutral` | 2 | 2 |  |
| `Enemy` | 3 | 3 |  |

### SoundEmitterTypes

Group Audio, dataset id 329.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `OBJActive` | 0 | 0 |  |
| `BLDBuildFail` | 1 | 1 |  |
| `BLDMoveStart` | 2 | 2 |  |
| `BLDBuild` | 3 | 3 |  |
| `BLDUpgrade` | 4 | 4 |  |
| `BLDUpgradeFailed` | 24 | 5 |  |
| `OBJDestroyOrKill` | 6 | 6 |  |
| `UNTMoveStart` | 7 | 7 |  |
| `OBJProjectileLaunch` | 8 | 8 |  |
| `OBJProjectileImpact` | 9 | 9 |  |
| `OBJWeaponActivation` | 10 | 10 | Sound played when Property Attacker changes autoAttackID |
| `OBJWeaponDeactivation` | 11 | 11 | Sound played when Property Attacker changes autoAttackID to OBJECT_ID_INVALID |
| `OBJSelect` | 12 | 12 | Sound played when player selects the object (e.g. a building / ship, etc.) |
| `OBJSpawn` | 13 | 13 |  |
| `BLDMoveSuccess` | 15 | 14 |  |
| `BLDCancel` | 16 | 15 |  |
| `BLDIncidentFire` | 17 | 16 |  |
| `BLDIncidentIllness` | 18 | 17 |  |
| `BLDIncidentRiot` | 19 | 18 |  |
| `OBJRuinedOwned` | 21 | 19 |  |
| `OBJRepaired` | 23 | 20 |  |
| `BLDExplosionOneShot` | 25 | 21 |  |
| `BLDStreetWaypointCancel` | 26 | 22 |  |
| `BLDStreetWaypointAdd` | 27 | 23 |  |
| `BLDDowngrade` | 28 | 24 |  |
| `UNTMoveToWaypoint` | 29 | 25 |  |
| `UNTMoveToAttack` | 30 | 26 |  |
| `UNTMoveToPatrol` | 31 | 27 |  |
| `UNTMoveToCollect` | 32 | 28 |  |
| `OBJRepairing` | 33 | 29 |  |
| `BLDBuildModeRotate` | 34 | 30 |  |
| `BLDCopy` | 35 | 31 |  |
| `UNTAlert` | 36 | 32 |  |
| `UNTStop` | 38 | 33 |  |
| `UNTMoveToEmbark` | 39 | 34 |  |
| `UNTMoveToEscort` | 40 | 35 |  |
| `UNTSHPDrop` | 41 | 36 |  |
| `UNTSHPItemEquip` | 42 | 37 |  |
| `UNTSHPItemUnequip` | 43 | 38 |  |
| `UNTSHPSell` | 44 | 39 |  |
| `UNTLNDMeleeStart` | 46 | 40 |  |
| `UNTLNDCombatEmitterStart` | 47 | 41 |  |
| `UNTLNDDeployCamp` | 48 | 42 |  |
| `UNTLNDIndividualKilled` | 50 | 43 |  |
| `UNTSetStanceAggressive` | 51 | 44 |  |
| `UNTSetStanceEvasice` | 52 | 45 |  |
| `UNTSetStanceNeutral` | 53 | 46 |  |
| `UNTSHPMoveToDisembark` | 54 | 47 |  |
| `UNTLNDChargeStart` | 55 | 48 |  |
| `UNTLNDMoveToEncamp` | 56 | 49 |  |
| `OBJSelfDestroy` | 57 | 50 |  |
| `OBJRuinedByCombat` | 58 | 51 |  |
| `BLDBuildNewUnique` | 59 | 52 |  |
| `OBJConnectedToStreet` | 60 | 53 |  |
| `UNTLNDRangedShooting` | 61 | 54 |  |
| `UNTLNDHorseChargeImpact` | 62 | 55 |  |
| `UNTLNDFLeeing` | 63 | 56 |  |
| `UNTLNDCheering` | 64 | 57 |  |
| `UNTLNDRangedPrepare` | 65 | 58 |  |
| `UNTLNDEncamp` | 66 | 59 |  |
| `OBJDamageStage01` | 67 | 60 |  |
| `OBJDamageStage02` | 68 | 61 |  |
| `UNTLNDBarritusChant` | 69 | 62 |  |
| `OBJRuinedNotOwned` | 70 | 63 |  |
| `BLDIncidentTremor` | 71 | 64 |  |

### SoundEventType

Group Audio, dataset id 330.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `SmallFeedbackSound` | 1 | 1 |  |
| `MiddleFeedbackSound` | 2 | 2 |  |
| `LargeFeedbackSound` | 3 | 3 |  |
| `SmallBuildingSound` | 4 | 4 |  |
| `MiddleBuildingSound` | 5 | 5 |  |
| `LargeBuildingSound` | 6 | 6 |  |
| `SmallHerd` | 7 | 7 |  |
| `MiddleHerd` | 8 | 8 |  |
| `LargeHerd` | 9 | 9 |  |
| `CL_rfx_close` | 10 | 10 |  |
| `CL_rfx_mid` | 11 | 11 |  |
| `CL_rfx_far` | 12 | 12 |  |

### VideoPortraitType

Group Audio, dataset id 1748.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Left` | 0 | 0 |  |
| `Right` | 1 | 1 |  |

### VideoTimeType

Group Audio, dataset id 1749.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Queue` | 0 | 0 |  |
| `Pause` | 1 | 1 |  |
| `TimeCode` | 2 | 2 |  |


## Music

### AudioSessionType

Group Music, dataset id 1826.

Sometimes it's necessary from music side to distinguish sessions even though           they are from the same region. In this case we use this enum.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 1 | 0 | The Session doesn't need a special handling, just use the region               information. |

### IncidentMusicType

Group Music, dataset id 1814.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 4 | 0 |  |
| `Fire` | 0 | 1 |  |
| `Riot` | 1 | 2 |  |
| `Illness` | 2 | 3 |  |
| `Aftermath` | 3 | 4 |  |

### MusicEnding

Group Music, dataset id 320.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Win` | 0 | 0 |  |
| `Loose` | 1 | 1 |  |
| `Neutral` | 2 | 2 |  |

### MusicType

Group Music, dataset id 321.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Standard` | 0 | 0 |  |
| `Incident` | 1 | 1 |  |
| `Military` | 2 | 2 |  |
| `ThirdParty` | 3 | 3 |  |
| `GameWon` | 4 | 4 |  |
| `GameLost` | 5 | 5 |  |
| `CampaignPrologue` | 6 | 6 |  |
| `CampaignEnd` | 7 | 7 |  |
| `MilitaryEmperor` | 9 | 8 |  |


## Counter

### CounterContextEvaluation

Group Counter, dataset id 2620.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Sum` | 0 | 0 | The sum of all values, ignoring the context |
| `HighestContextSum` | 1 | 1 | Values summed up by context, highest sum is used |

### CounterScope

Group Counter, dataset id 333.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Area` | 0 | 0 |  |
| `Session` | 1 | 1 |  |
| `Region` | 2 | 2 |  |
| `Global` | 3 | 3 |  |
| `Account` | 4 | 4 |  |

### CounterValueProgression

Group Counter, dataset id 2285.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Variable` | 0 | 0 | Values of this counter can change in any way |
| `Monotonic` | 1 | 1 | Values of this counter either increase or decrease monotonically |

### CounterValueType

Group Counter, dataset id 334.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Current` | 0 | 0 |  |
| `Min` | 1 | 1 |  |
| `Max` | 2 | 2 |  |

### PlayerCounter

Group Counter, dataset id 335.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ObjectCount` | 0 | 0 | Context: ObjectGUID |
| `TradeProductBought` | 1 | 1 |  |
| `TradeProductSold` | 2 | 2 |  |
| `PopulationByLevel` | 3 | 3 |  |
| `PopulationByGroup` | 4 | 4 |  |
| `PopulationTotal` | 5 | 5 |  |
| `GoodsInStock` | 6 | 6 |  |
| `ObjectDestroyed` | 7 | 7 |  |
| `ObjectLost` | 8 | 8 |  |
| `StreetConnection` | 9 | 9 |  |
| `NoStreetConnection` | 10 | 10 |  |
| `GovernorLevel` | 12 | 11 |  |
| `BuildingsMoved` | 13 | 12 |  |
| `IslandSettled` | 14 | 13 |  |
| `BuildingsDemolished` | 15 | 14 |  |
| `QuestComponentCreated` | 18 | 15 |  |
| `QuestComponentEnded` | 19 | 16 |  |
| `QuestObjectiveComponentSolved` | 20 | 17 |  |
| `QuestObjectiveComponentFailed` | 110 | 18 |  |
| `QuestObjectiveComponentAbortedManually` | 21 | 19 |  |
| `QuestStorylineStarted` | 132 | 20 |  |
| `BankruptCounter` | 22 | 21 |  |
| `PopulationSatisfactionByGood` | 26 | 22 |  |
| `InfectedObjects` | 27 | 23 |  |
| `MoneyBalance` | 30 | 24 |  |
| `CollectablesCollected` | 35 | 25 |  |
| `PassiveTradeBalance` | 36 | 26 |  |
| `ShipsSoldToParticipant` | 39 | 27 |  |
| `ParticipantDefeated` | 51 | 28 | Context: profile GUID |
| `PirateDefeated` | 129 | 29 |  |
| `QuestPoolQuestsSolved` | 53 | 30 |  |
| `IncidentActive` | 61 | 31 |  |
| `NavalStrength` | 71 | 32 |  |
| `RuinCount` | 95 | 33 |  |
| `ItemCrafted` | 96 | 34 |  |
| `MonumentEventsFinished` | 102 | 35 |  |
| `GamepadActionsConsumed` | 103 | 36 |  |
| `TradeMoneyEarned` | 105 | 37 |  |
| `TradeMoneyPayed` | 106 | 38 |  |
| `Lifetime` | 109 | 39 | Returns the time an area has been settled, a session/region has been             discovered, or the lifetime of the corporation |
| `CityStatus` | 108 | 40 |  |
| `ActiveEmperorReputation` | 111 | 41 |  |
| `PatronDevotion` | 112 | 42 |  |
| `PatronIslands` | 113 | 43 |  |
| `ArmyStrength` | 114 | 44 |  |
| `DefenseStrength` | 115 | 45 |  |
| `ContractsCompleted` | 117 | 46 |  |
| `StructuralPoints` | 118 | 47 |  |
| `IrrigatedTilesCount` | 119 | 48 | Counts all fully(!) irrigated/drained tiles. Tiles where only some sub tiles are irrigated/drained do not count. |
| `GoodsPlundered` | 121 | 49 | Returns the amount of goods (in tons) that have been plundered Context: GUID of the profile that has been plundered |
| `CoinsPlundered` | 122 | 50 | Returns the amount of coins that have been plundered Context: GUID of the profile that has been plundered |
| `MoneySpentAt` | 123 | 51 | Tracks the money that was payed at a given trader. Context: GUID of the trader |
| `MoneyEarnedFrom` | 124 | 52 | Tracks the money that was earned by trades with a given trader. Context: GUID of the trader |
| `PreferredGoodBoughtAt` | 125 | 53 | Tracks the amount of trader-preferred goods that were bought at that given trader. Context: GUID of the trader |
| `PreferredGoodSoldTo` | 126 | 54 | Tracks the amount of trader-preferred goods that were sold to that given trader. Context: GUID of the trader |
| `EconomyLevel` | 127 | 55 | Implemented counter that returns the current player economy level No context! |
| `IslandsDiscovered` | 134 | 56 |  |
| `IslandOvertaken` | 130 | 57 | The number of islands overtaken. Context: ParticipantGUID of the defeated player |
| `WallLength` | 131 | 58 | The length of all wall segments. Context: always 0 |
| `AqueductLength` | 139 | 59 | The length of all aqueduct segments. Context: always 0 |
| `HedgeLength` | 140 | 60 | The length of all hedge segments. Context: always 0 |
| `WorkforceDelta` | 135 | 61 | Returns the workforce delta of a given workforce type. Context: GUID of the workforce type |
| `WorkforceTotal` | 136 | 62 | Returns the generated workforce of a given workforce type. Context: GUID of the workforce type |
| `MoneyGifted` | 137 | 63 | The amount of money that was gifted to another participant. Context: Other participant GUID |
| `MoneySpentOnRerolls` | 138 | 64 | The amount of monay that was totally spent on rerolls by the player. Context ist always 0 |
| `TechQueueLength` | 141 | 65 | The number of techs currently in the queue. No context needed |
| `ActiveWonders` | 142 | 66 | The number of active wonders for a patron. Context: GUID of that patron |
| `ReligiousMilestone` | 143 | 67 | The number of religious milestones in an area. Context PatronGUID |
| `SailedDistance` | 144 | 68 | The sum of all distance sailed with all participant ships in world units. No context |
| `TechResearched` | 145 | 69 | The total number completed tech researches. Context is a tech GUID |
| `SkinChanged` | 146 | 70 | Increases whenever the player changes the skin of an object. Context: ObjectGUID |
| `ItemsInStock` | 147 | 71 |  |
| `IncidentResolved` | 148 | 72 | Counts the number of times an incident was resolved. Context: The guid of the incident |
| `GoodsThrownOverboard` | 149 | 73 |  |
| `MoneyGiftReceived` | 150 | 74 |  |
| `TechResearchedByCategory` | 151 | 75 | Number of techs researched by category. Context: CategoryGUID |
| `QuestStorylineStartedCountDecreasedByPoolReset` | 152 | 76 | The amount that the started counter was decreased due to pool resets |
| `SectorProjectContributedGoods` | 155 | 77 | The amount of any goods that were spent for the sector project. Context: The GUID of the sector project building |
| `PayedSettlementRights` | 156 | 78 |  |
| `SewerLength` | 157 | 79 |  |

### TrackedCounterType

Group Counter, dataset id 2090.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `UbiservicesChallenge` | 1 | 0 |  |


## Profiles

### AISquadCommands

Group Profiles, dataset id 341.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Attack` | 0 | 0 |  |
| `Defend` | 1 | 1 |  |
| `Patrol` | 2 | 2 |  |
| `Escort` | 3 | 3 |  |
| `RepairInCombat` | 4 | 4 |  |
| `RepairIdle` | 5 | 5 |  |
| `DefendAlly` | 7 | 6 |  |
| `Transfer` | 9 | 7 |  |
| `SupportLand` | 10 | 8 |  |
| `QuitAndChangeSession` | 11 | 9 |  |

### DifficultyRating

Group Profiles, dataset id 2423.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Aggressiveness` | 0 | 0 |  |
| `MilitaryPower` | 1 | 1 |  |
| `DiplomaticAgency` | 2 | 2 |  |
| `Expansion` | 3 | 3 |  |
| `Progression` | 4 | 4 |  |

### EmperorTraitIntensityModifier

Group Profiles, dataset id 2393.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Low` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `High` | 2 | 2 |  |

### EmperorTraits

Group Profiles, dataset id 2392.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Tyrant` | 0 | 0 |  |
| `Populist` | 1 | 1 |  |
| `Ruthless` | 2 | 2 |  |
| `Pacifist` | 3 | 3 |  |
| `Militarist` | 5 | 4 |  |
| `Benevolent` | 6 | 5 |  |
| `Compromising` | 7 | 6 |  |
| `Excessive` | 8 | 7 |  |
| `Frugal` | 9 | 8 |  |
| `Traditionalist` | 10 | 9 |  |
| `Reformer` | 11 | 10 |  |
| `Pious` | 12 | 11 |  |
| `Lunatic` | 13 | 12 |  |
| `Rebellious` | 14 | 13 |  |
| `Loyalist` | 15 | 14 |  |

### HelpAlliesMode

Group Profiles, dataset id 2454.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoHelp` | 4 | 0 |  |
| `HelpSelfFirst` | 5 | 1 |  |
| `HelpAllyFirst` | 6 | 2 |  |
| `PriotizeAllyRandomly` | 7 | 3 |  |

### MetaParticipantCreateMode

Group Profiles, dataset id 1799.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Dynamically_GameSetupOrMapload` | 2 | 0 |  |
| `AutoCreate_Always` | 0 | 1 |  |
| `AutoCreate_OnlyCampaign` | 1 | 2 |  |

### MilitaryState

Group Profiles, dataset id 1689.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Peace` | 0 | 0 |  |
| `War` | 1 | 1 |  |

### MilitaryStrengthLevel

Group Profiles, dataset id 348.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Inferior` | 0 | 0 |  |
| `Equal` | 1 | 1 |  |
| `Superior` | 2 | 2 |  |

### ProfileType

Group Profiles, dataset id 350.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Human` | 0 | 0 | Played by a Human |
| `SecondParty` | 1 | 1 | 2nd Party. Played by the AI, but comparable to a Human (can built, attack,             settle, etc.) |
| `ThirdParty` | 2 | 2 | 3rd Party. Controlled by the AI, but no Human-Like Bot |
| `VirtualParticipant_NeverOwnsGameObjects` | 3 | 3 | Participant that can not posses any GameObjects, but has a Profile to react             to Players like real Participants |

### SessionParticipantCreateMode

Group Profiles, dataset id 1800.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Dynamically_MaploadOrSessionEnter` | 3 | 0 |  |
| `AutoCreate_Always` | 0 | 1 |  |
| `AutoCreate_OnlyCampaign` | 1 | 2 |  |
| `AutoCreate_WhenInGameSetup` | 2 | 3 |  |

### ThirdPartyIslandPlacement

Group Profiles, dataset id 351.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoIsland` | 0 | 0 |  |
| `Optional` | 1 | 1 |  |
| `OptionalUnique` | 2 | 2 |  |
| `InFirstSession` | 3 | 3 |  |
| `InFirstSessionUnique` | 4 | 4 | Should be in the first session of the region and has to be unique in the             world |
| `InEverySession` | 5 | 5 |  |


## ParticipantMessages

### ParticipantMessageCategory

Group ParticipantMessages, dataset id 336.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Other` | 0 | 0 |  |
| `Test` | 1 | 1 |  |
| `Diplomacy` | 2 | 2 |  |
| `Quest` | 3 | 3 |  |
| `Click` | 4 | 4 |  |

### ParticipantMessageRole

Group ParticipantMessages, dataset id 338.

E.g. for Message >Ship Killed<: "Target" = Human killed my Ship,           "Initiator" = I killed someones ship, "Observer" = VilleJorgensen killed Pirates Ship

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Target` | 0 | 0 | I am the target of the action. Example: >Ship Killed< = Someone               killed MY ship |
| `Initiator` | 1 | 1 | I am the initiator of the action. Example: >Ship Killed< = I killed               someones ship |
| `ObserverToInitiator` | 2 | 2 | I am not directly involved in the action. Example: >Ship Killed< =               VilleJorgensen killed a Pirates ship |
| `ObserverToTarget` | 3 | 3 |  |
| `ObserverToSelf` | 4 | 4 |  |
| `InitiatorToSelf` | 5 | 5 |  |
| `TargetToSelf` | 6 | 6 |  |

### ParticipantMessageTrigger

Group ParticipantMessages, dataset id 339.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ClickOwnResidence` | 116 | 0 |  |
| `ClickOwnProductionBuilding` | 150 | 1 |  |
| `ClickKontorGhost` | 236 | 2 |  |
| `ClickNPCBuilding` | 147 | 3 |  |
| `ClickNPCVilla` | 224 | 4 |  |
| `ClickNPCKontor` | 2 | 5 |  |
| `ClickNPCShip` | 148 | 6 |  |
| `ClickNPCTroop` | 225 | 7 |  |
| `QuestOffered` | 6 | 8 | Initiator: Questgiver - Target: current player |
| `QuestStarted` | 7 | 9 | Initiator: Questgiver - Target: current player |
| `QuestSuccessful` | 8 | 10 | Initiator: Questgiver - Target: current player |
| `QuestFailed` | 9 | 11 | Initiator: Questgiver - Target: current player |
| `QuestProtectObjectSelected` | 11 | 12 | Initiator: Questgiver - Target: current player |
| `QuestReminder` | 13 | 13 | Initiator: Questgiver - Target: current player |
| `QuestGiveGift` | 90 | 14 | Initiator: Questgiver - Target: current player. Callback when when a quests               can start by offering an item to the player |
| `ContractCompleted` | 226 | 15 |  |
| `OpenActiveTradeMenu` | 143 | 16 |  |
| `PiratesResettled` | 161 | 17 |  |
| `PiratesDefeated` | 173 | 18 |  |
| `BailoutTriggered` | 68 | 19 |  |
| `ParticipantDiscovered` | 69 | 20 |  |
| `ParticipantDefeated` | 115 | 21 |  |
| `BuyAssemblyFaction` | 82 | 22 | Buy a Share |
| `AssemblyTakeover` | 153 | 23 |  |
| `MilitaryTakeover` | 83 | 24 | Takeover the island |
| `MenuFirstWelcomeMessage` | 88 | 25 |  |
| `MenuWelcomeMessage` | 86 | 26 |  |
| `MenuIdleMessage` | 87 | 27 |  |
| `FlagshipReplacementOffered` | 103 | 28 |  |
| `NewSession_HumanAfterAI` | 106 | 29 | Initiator Human comes into a Session and 2ndParty Target is already there |
| `NewSession_AIAfterHuman` | 107 | 30 | Initiator 2ndParty comes into a Session and Human Target is already there |
| `MilitaryShipDestroyed` | 113 | 31 |  |
| `MilitaryTroopDestroyed` | 235 | 32 |  |
| `MilitaryBuildingDestroyed` | 114 | 33 |  |
| `ClaimingBuildingAttacked` | 237 | 34 |  |
| `BuildingBuilt` | 142 | 35 |  |
| `ResidenceBuiltFirstTime` | 241 | 36 |  |
| `PauseProductionBuilding` | 145 | 37 |  |
| `ResumeProductionBuilding` | 146 | 38 |  |
| `MonumentEventStarts` | 167 | 39 |  |
| `EmperorReputationZoneChanged` | 231 | 40 |  |
| `DiplomacyReasonFulfilled` | 219 | 41 |  |
| `DiplomacyReasonNoLongerFulfilled` | 223 | 42 |  |
| `DiplomacyReasonUnlocked` | 222 | 43 |  |
| `DiplomacyReasonLadderStepReached` | 282 | 44 |  |
| `DiplomacyReasonLadderStepLost` | 283 | 45 |  |
| `DiplomacyWarWon` | 220 | 46 |  |
| `DiplomacyWarLost` | 221 | 47 |  |
| `DiplomacyDeclareWar` | 227 | 48 |  |
| `DiplomacyOfferTreaty` | 228 | 49 |  |
| `DiplomacyCancelTreaty` | 229 | 50 |  |
| `DiplomacyTreatyAccepted` | 230 | 51 |  |
| `DiplomacyLoanRequestAccepted` | 238 | 52 |  |
| `DiplomacyGiftAccepted` | 239 | 53 |  |
| `DiplomacyThreatWithWar` | 260 | 54 |  |
| `DiplomacyWarWarningThresholdReached` | 266 | 55 |  |
| `DiplomacyPeaceIntervention` | 253 | 56 |  |
| `DiplomacyCeasefireIntervention` | 254 | 57 |  |
| `DiplomacySubjugate` | 258 | 58 |  |
| `DiplomacyPeaceAccepted` | 255 | 59 |  |
| `ShipSoldConfirmation` | 232 | 60 |  |
| `ShipBoughtConfirmation` | 233 | 61 |  |
| `TroopBoughtConfirmation` | 234 | 62 |  |
| `ActiveTradeConfirmed` | 240 | 63 |  |
| `SpecialCantFinishColosseum` | 242 | 64 |  |
| `ConsulRequestAccepted` | 243 | 65 |  |
| `ConsulRequestRejected` | 244 | 66 |  |
| `ConsulStateLost` | 245 | 67 |  |
| `OfferConsul` | 246 | 68 |  |
| `EnterRebellion` | 247 | 69 |  |
| `WinRebellion` | 248 | 70 |  |
| `CapitulateRebellion` | 249 | 71 |  |
| `RebellionWaveEnter` | 250 | 72 |  |
| `EmperorRequestSuccess` | 251 | 73 |  |
| `EmperorRequestFail` | 252 | 74 |  |
| `EmperorRequestDecline` | 259 | 75 |  |
| `GovernorDecisionOpened` | 256 | 76 |  |
| `GovernorDecisionTaken` | 257 | 77 |  |
| `MajorFireStarted` | 261 | 78 |  |
| `MajorRiotStarted` | 262 | 79 |  |
| `MajorIllnessStarted` | 263 | 80 |  |
| `SettlePermissionAccepted` | 264 | 81 |  |
| `SettlePermissionRejected` | 265 | 82 |  |
| `VolcanoClickTemple` | 267 | 83 | not exported in main;cdlc01 |
| `VolcanoPhaseStarted` | 268 | 84 | not exported in main;cdlc01 |
| `VolcanoPhaseEnded` | 269 | 85 | not exported in main;cdlc01 |
| `CustomNarrativeAction` | 270 | 86 |  |
| `ReachedBuildingRank` | 271 | 87 | Is triggered, when a building reaches a specific building rank the first time |
| `HippodromeRaceWon` | 272 | 88 |  |
| `HippodromeRaceLost` | 273 | 89 |  |
| `SectorProjectClicked` | 274 | 90 |  |
| `SectorProjectPhaseStartedSelf` | 275 | 91 |  |
| `SectorProjectPhaseStartedOther` | 279 | 92 |  |
| `SectorProjectPhaseEnded` | 276 | 93 |  |
| `SectorProjectPhaseEndedOther` | 284 | 94 |  |
| `SectorProjectDeliveryThresholdReached` | 277 | 95 |  |
| `SectorProjectDeliveryThresholdReachedOther` | 285 | 96 |  |
| `SectorProjectReward` | 280 | 97 |  |
| `PiratesBroughtBackFromRival` | 281 | 98 |  |


## Item

### ActionID

Group Item, dataset id 296.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NOACTION` | 0 | 0 |  |
| `BUFF_OTHER` | 27 | 1 |  |

### ActionScope

Group Item, dataset id 364.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Self` | 0 | 0 |  |
| `SelfRadius` | 1 | 1 |  |
| `Target` | 2 | 2 |  |
| `TargetRadius` | 3 | 3 |  |

### EffectIndicatorIcon

Group Item, dataset id 2551.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Positive` | 0 | 0 |  |
| `DoublePositive` | 3 | 1 | Shows a \|>> icon instead of a > icon as infolayer |
| `Negative` | 1 | 2 |  |
| `Mixed` | 2 | 3 |  |

### EffectRangeType

Group Item, dataset id 2459.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `None` | 3 | 1 |  |

### ExternalBuffTarget

Group Item, dataset id 1728.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Ally` | 0 | 0 |  |
| `Enemy` | 1 | 1 |  |
| `Self` | 2 | 2 |  |

### ItemAllocation

Group Item, dataset id 365.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Ship` | 9 | 1 |  |
| `Villa` | 57 | 2 |  |

### ItemGender

Group Item, dataset id 2668.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Male` | 0 | 0 |  |
| `Female` | 1 | 1 |  |
| `Other` | 2 | 2 |  |

### ItemKeywordCategory

Group Item, dataset id 2092.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Production` | 0 | 0 |  |
| `Residents` | 1 | 1 |  |
| `Ships` | 2 | 2 |  |
| `PublicServices` | 3 | 3 |  |
| `Emergency` | 4 | 4 |  |
| `Culture` | 5 | 5 |  |
| `Special` | 7 | 6 |  |

### ItemNiche

Group Item, dataset id 2382.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 9 | 0 |  |
| `Finance` | 0 | 1 |  |
| `Religion` | 1 | 2 |  |
| `Research` | 2 | 3 |  |
| `Culture` | 3 | 4 |  |
| `Economy` | 4 | 5 |  |
| `Agriculture` | 5 | 6 |  |
| `Diplomacy` | 6 | 7 |  |
| `Military` | 7 | 8 |  |
| `Nautics` | 8 | 9 |  |

### ItemOrigin

Group Item, dataset id 2489.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Testing` | 0 | 0 |  |
| `BaseRelease` | 1 | 1 |  |
| `PreOrder` | 2 | 2 |  |
| `TwitchDrop` | 3 | 3 |  |
| `DLC01` | 4 | 4 |  |
| `DLC02` | 5 | 5 |  |
| `DLC03` | 6 | 6 |  |

### ItemRacerAttribute

Group Item, dataset id 2664.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Speed` | 0 | 0 |  |
| `Stamina` | 1 | 1 |  |
| `Boost` | 3 | 2 |  |
| `Consistency` | 2 | 3 |  |

### ItemSearchMenu

Group Item, dataset id 2093.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Warehouse` | 0 | 0 |  |
| `Statistic` | 1 | 1 |  |
| `CultureBuilding` | 3 | 2 |  |
| `TradeUnion` | 5 | 3 |  |

### ItemSearchSubCategory

Group Item, dataset id 2094.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `General` | 0 | 0 |  |
| `Type` | 1 | 1 |  |
| `Effect` | 2 | 2 |  |
| `Groups` | 3 | 3 |  |

### ItemSource

Group Item, dataset id 1878.

Dataset describing different sources of items

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Quest` | 0 | 0 |  |
| `Trader` | 2 | 1 |  |
| `MilitaryDrops` | 6 | 2 |  |
| `HallOfFame` | 12 | 3 |  |
| `Tech` | 13 | 4 |  |
| `Festival` | 14 | 5 |  |
| `Visitor` | 15 | 6 |  |
| `Unknown` | 16 | 7 |  |
| `RivalSubjugation` | 17 | 8 |  |
| `Contracts` | 18 | 9 |  |

### ItemSourceDropType

Group Item, dataset id 1882.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ShipDrop` | 0 | 0 |  |
| `MainIslandTakeover` | 1 | 1 |  |
| `SecondaryIslandTakeover` | 2 | 2 |  |

### ItemStorageStatus

Group Item, dataset id 2717.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Unknown` | 0 | 0 |  |
| `Equipped` | 1 | 1 |  |
| `InStorage` | 2 | 2 |  |

### ItemType

Group Item, dataset id 366.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NonSocketable` | 0 | 0 |  |
| `Specialist` | 2 | 1 |  |
| `Captains` | 4 | 2 |  |
| `None` | 3 | 3 |  |

### NotSockableReason

Group Item, dataset id 1812.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `WrongAllocation` | 0 | 0 |  |
| `Duplicate` | 1 | 1 |  |
| `Exclusive` | 2 | 2 |  |
| `NoSpaceLeft` | 3 | 3 |  |

### Rarity

Group Item, dataset id 367.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Narrative` | 6 | 0 |  |
| `Common` | 0 | 1 |  |
| `Uncommon` | 1 | 2 |  |
| `Rare` | 2 | 3 |  |
| `Epic` | 3 | 4 |  |
| `Legendary` | 4 | 5 |  |
| `Mythic` | 9 | 6 |  |
| `Quest` | 5 | 7 |  |
| `Unique` | 8 | 8 |  |

### ReapplyVersion

Group Item, dataset id 1899.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `DebugAlways` | 0 | 0 |  |
| `LandOfLions` | 1 | 1 |  |
| `CDLC3` | 2 | 2 |  |
| `TouristSeason` | 3 | 3 |  |
| `HighLife` | 4 | 4 |  |
| `EmpireOfTheSkies` | 5 | 5 |  |

### Scope

Group Item, dataset id 368.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Local` | 0 | 0 |  |
| `ModuleOwner` | 1 | 1 |  |
| `StreetDistance` | 6 | 2 |  |
| `Radius` | 2 | 3 |  |
| `ObjectsInArea` | 4 | 4 | Affects all objects (of participant) on the island |
| `Area` | 10 | 5 |  |
| `ObjectsInSession` | 5 | 6 | Affects all objects (of participant) in the session |
| `Session` | 11 | 7 |  |
| `ObjectsInMeta` | 9 | 8 | Affects all objects (of participant) anywhere |
| `Meta` | 12 | 9 |  |
| `AreasInMeta` | 13 | 10 | Affects all islands (of participant) anywhere |
| `AreasInSession` | 14 | 11 | Affects all islands (of participant) in the current province |

### SocketExclusiveGroup

Group Item, dataset id 369.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Specialist` | 1 | 1 |  |
| `Captain` | 5 | 2 |  |


## Feedback

### FeedbackMemoryLimits

Group Feedback, dataset id 2102.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoLimit` | 0 | 0 |  |
| `Tourists` | 1 | 1 |  |
| `Productions` | 2 | 2 |  |
| `ProductionsNonScaling` | 7 | 3 | ProductionFeedback which does not automatically scale with the graphics settings (e.g. fishery / hunter etc. ) which tell a story for singular buildings with a specific expected feedback count.  The problem is that the system doesn't support mixing autoScaling spawnGroups with non autoScaling ones. The differentiation is rather technical you can check the method AutomaticallyScaleTargetUnitCountWithQualitySettings in the SpawnGroup. |
| `Inhabitants` | 3 | 4 |  |
| `Vehicles` | 4 | 5 |  |
| `Farmfields` | 5 | 6 |  |
| `Event` | 6 | 7 | Use this category for Feedback related to an event which starts and stops, the idea is to keep capacity available for these occurences otherwise the static feedback already blocks the capacity |

### RacerDriverVariation

Group Feedback, dataset id 2670.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Random` | 0 | 0 |  |
| `Variation1` | 1 | 1 |  |
| `Variation2` | 2 | 2 |  |
| `Overwrite` | 3 | 3 |  |

### RacerHorseVariation

Group Feedback, dataset id 2669.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Random` | 0 | 0 |  |
| `GreyHorses` | 1 | 1 |  |
| `BlackHorses` | 2 | 2 |  |
| `BrownHorses` | 3 | 3 |  |
| `OrangeHorses` | 4 | 4 |  |


## Traffic

### FarmVehicleFeedbackType

Group Traffic, dataset id 2077.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Tractor` | 0 | 0 |  |
| `Harvester` | 2 | 1 |  |
| `Fertilizer` | 1 | 2 |  |

### FeedbackBalancingOverwrite

Group Traffic, dataset id 1810.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default_NoOverwrite` | 0 | 0 |  |
| `Trader_Heron` | 2 | 1 |  |
| `Trader_Heron_SectorProject` | 3 | 2 |  |

### FeedbackBehaviour

Group Traffic, dataset id 352.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ResidencePerson` | 0 | 0 |  |
| `ResidenceVehicle` | 1 | 1 |  |
| `Police` | 2 | 2 |  |
| `Speaker` | 3 | 3 | A person with the speaker behaviour either stays on the Asset which spawned               the person or goes to a near square and starts talking. People walking by may stop and               listen. |
| `HarborWorker` | 5 | 4 |  |
| `FarmWorker` | 25 | 5 |  |
| `FishingBoat` | 24 | 6 |  |
| `NightCrowd` | 28 | 7 |  |
| `Hunter` | 29 | 8 |  |
| `Prey` | 30 | 9 |  |
| `INTERNAL_DangerAvoid` | 7 | 10 |  |
| `INTERNAL_Listener` | 8 | 11 |  |
| `INTERNAL_Walk` | 9 | 12 |  |
| `INTERNAL_ForceField` | 10 | 13 |  |
| `INTERNAL_Interact` | 11 | 14 |  |
| `INTERNAL_TransportationStreet` | 12 | 15 |  |
| `INTERNAL_CultureVisitor` | 13 | 16 |  |
| `INTERNAL_Idle` | 14 | 17 |  |
| `INTERNAL_IncidentResolver` | 16 | 18 |  |
| `INTERNAL_Test` | 17 | 19 |  |
| `INTERNAL_DummyInteraction` | 20 | 20 |  |
| `INTERNAL_GroupMember` | 23 | 21 |  |
| `INTERNAL_ParadeTrain` | 27 | 22 |  |
| `INTERNAL_Woodcutter` | 31 | 23 |  |
| `INTERNAL_HarbourWater` | 34 | 24 |  |
| `INTERNAL_CanalWater` | 37 | 25 |  |
| `INTERNAL_VisitingCreature` | 40 | 26 |  |
| `INTERNALIncidentResolverTrafficFeedback` | 42 | 27 |  |
| `INTERNAL_FreeAreaCollectable` | 43 | 28 |  |
| `INTERNAL_FreeAreaCollector` | 44 | 29 |  |
| `INTERNAL_Staged` | 45 | 30 |  |
| `INTERNAL_Panic` | 46 | 31 |  |

### FeedbackBuildingGroupRole

Group Traffic, dataset id 353.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Residence1` | 0 | 0 |  |
| `Residence2` | 1 | 1 |  |
| `Residence3` | 2 | 2 |  |
| `Residence4` | 3 | 3 |  |
| `Other` | 6 | 4 |  |
| `Cultural` | 8 | 5 |  |
| `Production1` | 9 | 6 |  |
| `Production2` | 10 | 7 |  |
| `Production3` | 11 | 8 |  |
| `Production4` | 12 | 9 |  |
| `ProvidesForAllResidenceTiers` | 14 | 10 |  |
| `Religion` | 21 | 11 |  |

### FeedbackClassFlag

Group Traffic, dataset id 354.

In contrast to @FeedbackReaction class flags very special and therefore false           for most units

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `InhabitsTier1Building` | 0 | 0 |  |
| `InhabitsTier2Building` | 1 | 1 |  |
| `InhabitsTier3Building` | 2 | 2 |  |
| `InhabitsTier4Building` | 3 | 3 |  |
| `FightsRiot` | 5 | 4 |  |
| `FightsPolice` | 6 | 5 |  |
| `IsChild` | 7 | 6 |  |
| `Tourist` | 9 | 7 |  |
| `HarbourWorker` | 10 | 8 |  |
| `IsAnimal` | 11 | 9 |  |
| `JoinsNightCrowd` | 13 | 10 |  |

### FeedbackDangerReationType

Group Traffic, dataset id 1759.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `RUN_AWAY` | 0 | 0 |  |
| `WALK_AWAY` | 1 | 1 |  |
| `IGNORE` | 2 | 2 |  |

### FeedbackReaction

Group Traffic, dataset id 355.

In contrast to @FeedbackClassFlags allowed reactions are common and therefore           true for most units

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Listen` | 0 | 0 |  |
| `Greet` | 1 | 1 |  |
| `Talk` | 2 | 2 |  |
| `Protest` | 3 | 3 |  |
| `Cheer` | 4 | 4 |  |
| `MobJoining` | 5 | 5 |  |
| `DangerAvoiding` | 6 | 6 |  |
| `DummyTalk` | 7 | 7 |  |
| `DummyTrade` | 8 | 8 |  |
| `DummyVanish` | 9 | 9 |  |
| `DummyLayDown` | 10 | 10 |  |
| `DummyFish` | 11 | 11 |  |
| `DummyPray` | 12 | 12 |  |
| `DummyCelebrate` | 13 | 13 |  |
| `DummyReact` | 15 | 14 |  |
| `DummySit` | 16 | 15 |  |
| `DummyWorkHammerWall` | 18 | 16 |  |
| `DummyWorkHammerFloor` | 19 | 17 |  |
| `DummyWorkShovel` | 20 | 18 |  |
| `DummyWorkThink` | 21 | 19 |  |
| `DummyWorkHands` | 22 | 20 |  |
| `DummyIdle_Vehicle` | 24 | 21 |  |
| `DummyDrink_Vehicle` | 25 | 22 |  |
| `Pet` | 26 | 23 |  |
| `BePetted` | 27 | 24 |  |

### FeedbackResidentCamInteraction

Group Traffic, dataset id 1880.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MountAsMotorized` | 0 | 0 |  |
| `MountAsCoach` | 1 | 1 |  |
| `MountAsAnimal` | 3 | 2 |  |
| `MountAsBoat` | 5 | 3 |  |
| `Default` | 4 | 4 |  |

### FeedbackSpecialLayer

Group Traffic, dataset id 1875.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Fishery` | 2 | 0 |  |
| `FarmFields` | 3 | 1 |  |
| `Lumberjack` | 4 | 2 |  |
| `Hunter` | 5 | 3 |  |
| `CleanCanal` | 9 | 4 |  |
| `FreeArea` | 10 | 5 |  |
| `BonusArea` | 11 | 6 | Preplaced in Editor, e.g. for third party feedback |

### FeedbackTrailerStyle

Group Traffic, dataset id 1729.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Parade_Military_Standard` | 1 | 0 |  |
| `Parade_Military_Standard_Small` | 34 | 1 |  |
| `Parade_Military_Legionaries_Commander` | 2 | 2 |  |
| `Parade_Military_Legionaries_Group` | 17 | 3 |  |
| `Parade_Military_Auxilia_Commander` | 18 | 4 |  |
| `Parade_Military_Auxilia_Group` | 19 | 5 |  |
| `Parade_Military_Riders` | 3 | 6 |  |
| `Parade_Military_Flags` | 4 | 7 |  |
| `Parade_Musicians_Legionaries_Drummers` | 5 | 8 |  |
| `Parade_Musicians_Residents_Drummers` | 27 | 9 |  |
| `Parade_Wagons_Cohort` | 13 | 10 |  |
| `Parade_Resolver_Vigiles` | 14 | 11 |  |
| `Parade_Resolver_Medici` | 15 | 12 |  |
| `Parade_Resolver_Cohort` | 16 | 13 |  |
| `Parade_Religion_Ceres_Priests` | 20 | 14 |  |
| `Parade_Religion_Mars_Priests` | 21 | 15 |  |
| `Parade_Religion_Minerva_Priests` | 22 | 16 |  |
| `Parade_Religion_Neptun_Priests` | 23 | 17 |  |
| `Parade_Religion_Vulcan_Priests` | 24 | 18 |  |
| `Parade_Religion_Cernunnos_Priest` | 47 | 19 |  |
| `Parade_Religion_Epona_Priest` | 48 | 20 |  |
| `Parade_Religion_Mercury_Priest` | 49 | 21 |  |
| `Parade_Religion_Ceres_Nuns` | 28 | 22 |  |
| `Parade_Religion_Cernunnos_Nuns` | 29 | 23 |  |
| `Parade_Religion_Eponas_Nuns` | 30 | 24 |  |
| `Parade_Religion_Mars_Nuns` | 31 | 25 |  |
| `Parade_Religion_Minerva_Nuns` | 32 | 26 |  |
| `Parade_Religion_Mercury_Nuns` | 33 | 27 |  |
| `Parade_Religion_Neptun_Nuns` | 50 | 28 |  |
| `Parade_Residents_Riders` | 25 | 29 |  |
| `Parade_Residents_Women` | 26 | 30 |  |
| `Parade_Wagons_Vigiles` | 36 | 31 |  |
| `Parade_Wagons_Medici` | 37 | 32 |  |
| `Parade_Confetti_Spawn_Unit` | 38 | 33 |  |
| `Parade_Religion_Wagon_Ceres` | 39 | 34 |  |
| `Parade_Religion_Wagon_Mars` | 40 | 35 |  |
| `Parade_Religion_Wagon_Minerva` | 41 | 36 |  |
| `Parade_Religion_Wagon_Neptun` | 42 | 37 |  |
| `Parade_Religion_Wagon_Vulcan` | 43 | 38 |  |
| `Parade_Religion_Wagon_Cernunnos` | 44 | 39 |  |
| `Parade_Religion_Wagon_Epona` | 45 | 40 |  |
| `Parade_Religion_Wagon_Mercury` | 46 | 41 |  |
| `Parade_Religion_Ceres_Flags` | 51 | 42 |  |
| `Parade_Religion_Mars_Flags` | 52 | 43 |  |
| `Parade_Religion_Minerva_Flags` | 53 | 44 |  |
| `Parade_Religion_Neptun_Flags` | 54 | 45 |  |
| `Parade_Religion_Vulcan_Flags` | 55 | 46 |  |
| `Parade_Religion_Cernunnos_Flags` | 56 | 47 |  |
| `Parade_Religion_Epona_Flags` | 57 | 48 |  |
| `Parade_Religion_Mercury_Flags` | 58 | 49 |  |
| `Parade_Religion_Ceres_Riders` | 59 | 50 |  |
| `Parade_Religion_Mars_Riders` | 60 | 51 |  |
| `Parade_Religion_Minerva_Riders` | 61 | 52 |  |
| `Parade_Religion_Neptun_Riders` | 62 | 53 |  |
| `Parade_Religion_Vulcan_Riders` | 63 | 54 |  |
| `Parade_Religion_Cernunnos_Riders` | 64 | 55 |  |
| `Parade_Religion_Epona_Riders` | 65 | 56 |  |
| `Parade_Religion_Mercury_Riders` | 66 | 57 |  |
| `Parade_Military_Solo_Riders` | 67 | 58 |  |
| `Parade_Wagon_Happiness` | 68 | 59 |  |
| `Parade_Wagon_Belief` | 69 | 60 |  |
| `Parade_Wagon_Knowledge` | 70 | 61 |  |
| `Parade_Wagon_Victory` | 71 | 62 |  |
| `Parade_Wagon_Prestige` | 76 | 63 |  |
| `Parade_Wagon_Coliseum_01` | 78 | 64 |  |
| `Parade_Wagon_Coliseum_02` | 79 | 65 |  |
| `Parade_Gladiator_Group_01` | 80 | 66 |  |
| `Parade_Gladiator_Group_02` | 81 | 67 |  |
| `Parade_Gladiator_Group_03` | 82 | 68 |  |
| `Parade_Gladiator_Riders_01` | 83 | 69 |  |
| `Parade_Gladiator_Riders_02` | 84 | 70 |  |
| `Parade_Knowledge_Group_01` | 85 | 71 |  |
| `Parade_Knowledge_Group_02` | 86 | 72 |  |
| `Parade_Prestige_Group_01` | 87 | 73 |  |
| `Parade_Prestige_Group_02` | 88 | 74 |  |
| `Parade_Prestige_Riders_01` | 89 | 75 |  |
| `Parade_Residents_Flag` | 90 | 76 |  |
| `Parade_Religion_Vulcan_Nuns` | 91 | 77 |  |
| `Parade_Quadriga_01` | 92 | 78 |  |
| `Parade_Quadriga_02` | 93 | 79 |  |
| `Parade_Quadriga_03` | 94 | 80 |  |
| `Parade_Religion_Isis_Priests` | 95 | 81 |  |
| `Parade_Religion_Sobek_Priests` | 96 | 82 |  |
| `Parade_Religion_Thoth_Priests` | 97 | 83 |  |
| `Parade_Religion_Isis_Nuns` | 98 | 84 |  |
| `Parade_Religion_Sobek_Nuns` | 99 | 85 |  |
| `Parade_Religion_Thoth_Nuns` | 100 | 86 |  |
| `Parade_Religion_Wagon_Isis` | 101 | 87 |  |
| `Parade_Religion_Wagon_Sobek_01` | 102 | 88 |  |
| `Parade_Religion_Wagon_Sobek_02` | 103 | 89 |  |
| `Parade_Religion_Wagon_Thoth` | 104 | 90 |  |
| `Parade_Religion_Isis_Flags` | 105 | 91 |  |
| `Parade_Religion_Sobek_Flags` | 106 | 92 |  |
| `Parade_Religion_Thoth_Flags` | 107 | 93 |  |
| `Parade_Religion_Isis_Riders` | 108 | 94 |  |
| `Parade_Religion_Sobek_Riders` | 109 | 95 |  |
| `Parade_Religion_Thoth_Riders` | 110 | 96 |  |
| `Parade_Religion_Isis_Bull` | 120 | 97 |  |
| `Parade_Religion_Sobek_Bull` | 119 | 98 |  |
| `Parade_Religion_Thoth_Bull` | 121 | 99 |  |
| `Parade_Prestige_Group_03_EG` | 111 | 100 |  |
| `Parade_Prestige_Group_04_EG` | 116 | 101 |  |
| `Parade_Military_Archers_Group_EG` | 112 | 102 |  |
| `Parade_Military_Archers_Commander_EG` | 113 | 103 |  |
| `Parade_Military_Archers_Flag_EG` | 117 | 104 |  |
| `Parade_Military_Camel_Group_EG` | 114 | 105 |  |
| `Parade_Military_Camel_Commander_EG` | 115 | 106 |  |
| `Parade_Musicians_Residents_Drummers_EG` | 118 | 107 |  |
| `Parade_Ship_Ceremonies` | 122 | 108 |  |

### FeedbackTransporterType

Group Traffic, dataset id 356.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FactoryTransporter` | 0 | 0 |  |
| `WarehouseTransporter` | 1 | 1 |  |
| `ResidenceTransporter` | 2 | 2 |  |
| `SpecialStreet` | 9 | 3 |  |

### FeedbackUnitCategories

Group Traffic, dataset id 1861.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AllUnits` | 0 | 0 |  |
| `OnlyAdults` | 1 | 1 |  |
| `OnlyChildren` | 2 | 2 |  |

### FeedbackUnitSpeedSource

Group Traffic, dataset id 357.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `TakeFromCFG` | 0 | 0 | Speed is taken from sequence Speed in .cfg file |
| `TakeFromAsset` | 1 | 1 | Speed is set to a value specified in asset |
| `Managed` | 2 | 2 | Speed is managed internally (e.g. by spawn group) |

### FeedbackUnitType

Group Traffic, dataset id 358.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Person` | 0 | 0 |  |
| `Vehicle` | 1 | 1 |  |
| `Ship` | 4 | 2 |  |
| `ParadeTrain` | 5 | 3 |  |
| `ShipBig` | 6 | 4 |  |
| `Canal` | 9 | 5 |  |
| `VisitingCreature` | 10 | 6 |  |
| `BigVehicle` | 11 | 7 |  |

### FeedbackWoodWorkerType

Group Traffic, dataset id 2541.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Woodcutter` | 0 | 0 |  |
| `ResinWorker` | 1 | 1 |  |
| `CoalWorker` | 2 | 2 |  |

### Moods

Group Traffic, dataset id 363.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Bad` | 0 | 0 |  |
| `Neutral` | 1 | 1 |  |
| `Good` | 2 | 2 |  |


## Clipping

### FeedbackSizeCategory

Group Clipping, dataset id 359.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SmallAnimal` | 4 | 0 |  |
| `Person` | 0 | 1 |  |
| `Vehicle` | 1 | 2 |  |
| `HugeVehicle` | 2 | 3 |  |


## Animals

### AnimalSizeCategory

Group Animals, dataset id 2634.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Small` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Large` | 2 | 2 |  |

### DynamicAutoSpawning

Group Animals, dataset id 360.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Coast` | 1 | 1 |  |
| `City` | 2 | 2 |  |

### FishWaterLayer

Group Animals, dataset id 362.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Coast` | 0 | 0 |  |
| `DeepWater` | 1 | 1 |  |

### HerdBlockingMode

Group Animals, dataset id 1722.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Passable` | 0 | 0 |  |
| `PassableWhenSparse` | 2 | 1 |  |
| `NeverPassable` | 1 | 2 |  |

### HerdSpawningType

Group Animals, dataset id 2306.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Meadow` | 0 | 0 |  |
| `Marsh` | 1 | 1 |  |
| `Embankment` | 2 | 2 |  |

### LandingSpotTypes

Group Animals, dataset id 2304.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Objects` | 0 | 0 |  |
| `LandLayer` | 1 | 1 |  |
| `Marsh` | 2 | 2 |  |
| `Embankment` | 3 | 3 |  |


## Incident

### DummyFallbackPriority

Group Incident, dataset id 1750.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `DUMMY_ONLY` | 0 | 0 | Uses dummies. If there are none, no effect is shown |
| `FALLBACK_ONLY` | 1 | 1 | Ignore any dummy and create fallback |
| `DUMMY_AND_FALLBACK` | 3 | 2 | use any dummies if there are and also use fallback |
| `DUMMY_OR_FALLBACK` | 4 | 3 | use dummies. If there are none, use fallback |


## Memory

### FeedbackMemoryCategory

Group Memory, dataset id 2103.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Session` | 0 | 0 |  |
| `Area` | 1 | 1 |  |
| `SpawnGroup` | 2 | 2 |  |
| `SpawnGroupInstance` | 3 | 3 |  |


## Quest

### CampaignSpecialActions

Group Quest, dataset id 2544.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `KillLucius` | 0 | 0 |  |
| `CreateCampaignBackupSavegame` | 4 | 1 |  |
| `EpilogueFestival` | 5 | 2 |  |
| `Act2IslandUnblocked` | 6 | 3 |  |
| `VoadaAmbushStart` | 7 | 4 |  |
| `VoadaAmbushEnd` | 8 | 5 |  |
| `Act3LatiumSettlingUnblocked` | 9 | 6 |  |

### ContractObjectiveType

Group Quest, dataset id 2322.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Delivery` | 0 | 0 |  |
| `Destroy` | 1 | 1 |  |
| `PickUp` | 2 | 2 |  |
| `SellShip` | 3 | 3 |  |
| `Escort` | 4 | 4 |  |

### DecimateObjectiveUnitType

Group Quest, dataset id 2605.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NavalUnits` | 0 | 0 |  |
| `LandUnits` | 1 | 1 |  |

### DecisionChallengeType

Group Quest, dataset id 2331.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `GlobalBeliefAttribute` | 0 | 0 |  |
| `GlobalKnowledgeAttribute` | 1 | 1 |  |
| `GlobalPrestigeAttribute` | 2 | 2 |  |
| `AreaFireSafetyAttribute` | 3 | 3 |  |
| `AreaHealthAttribute` | 4 | 4 |  |
| `AreaHappinessAttribute` | 5 | 5 |  |
| `AreaMoneyAttribute` | 6 | 6 |  |
| `AreaPopulationAttribute` | 7 | 7 |  |
| `AreaBeliefAttribute` | 8 | 8 |  |
| `AreaKnowledgeAttribute` | 9 | 9 |  |
| `AreaPrestigeAttribute` | 10 | 10 |  |
| `Variable` | 13 | 11 |  |

### DecisionOptionCategory

Group Quest, dataset id 2351.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 1 | 0 |  |
| `Military` | 0 | 1 |  |
| `TotalWar` | 2 | 2 |  |
| `Feud` | 3 | 3 |  |
| `Peace` | 4 | 4 |  |
| `Annihilation` | 5 | 5 |  |
| `Rebellion` | 6 | 6 |  |
| `Important` | 7 | 7 |  |

### DecisionScreenAudioNotification

Group Quest, dataset id 2509.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `DefaultPamsy` | 0 | 0 |  |
| `CustomPamsy` | 1 | 1 |  |
| `CustomNotification` | 2 | 2 |  |
| `None` | 3 | 3 |  |

### DecisionUIType

Group Quest, dataset id 2350.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Fullscreen` | 0 | 0 |  |
| `Popup` | 1 | 1 |  |

### GameTimeType

Group Quest, dataset id 2690.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `CorporationTime` | 0 | 0 |  |
| `ActiveSavegamePlaytime` | 1 | 1 |  |

### NarrativeSequenceBackground

Group Quest, dataset id 2485.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Image` | 0 | 0 |  |
| `RotatingCamera` | 1 | 1 |  |
| `MovingCamera` | 3 | 2 |  |
| `CameraSequence` | 2 | 3 |  |

### ObjectiveState

Group Quest, dataset id 2315.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Active` | 0 | 0 |  |
| `Reachable` | 1 | 1 |  |
| `Reached` | 2 | 2 |  |
| `TimedOut` | 3 | 3 |  |
| `Failed` | 4 | 4 |  |
| `Aborted` | 5 | 5 |  |

### PirateRaidState

Group Quest, dataset id 2493.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Ongoing` | 0 | 0 |  |
| `Successful` | 1 | 1 |  |
| `Averted` | 2 | 2 |  |

### QuestAllowedInRangeObjects

Group Quest, dataset id 2689.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Land` | 1 | 0 |  |
| `Naval` | 0 | 1 |  |

### QuestCampaignChapter

Group Quest, dataset id 1715.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Act_1_Chapter_1` | 0 | 0 |  |
| `Act_1_Chapter_2` | 8 | 1 |  |
| `Act_1_Chapter_3` | 9 | 2 |  |
| `Act_2_Chapter_4` | 1 | 3 |  |
| `Act_2_Chapter_5` | 10 | 4 |  |
| `Act_2_Chapter_6` | 11 | 5 |  |
| `Act_3_Chapter_7` | 2 | 6 |  |
| `Act_3_Chapter_8` | 12 | 7 |  |
| `Act_3_Chapter_9` | 13 | 8 |  |
| `CampaignCompleted` | 7 | 9 |  |

### QuestComponentInputCombination

Group Quest, dataset id 2318.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `And` | 0 | 0 |  |
| `Or` | 1 | 1 |  |

### QuestComponentState

Group Quest, dataset id 2353.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Active` | 0 | 0 |  |
| `Completed` | 1 | 1 |  |
| `Aborted` | 2 | 2 |  |

### QuestComponentType

Group Quest, dataset id 2274.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Storyline` | 0 | 0 |  |
| `Questline` | 1 | 1 |  |
| `Objective` | 2 | 2 |  |
| `Function` | 3 | 3 |  |
| `Sequence` | 4 | 4 |  |
| `Starter` | 5 | 5 |  |
| `Decision` | 6 | 6 |  |
| `ComplexCombination` | 7 | 7 |  |
| `StateChecker` | 8 | 8 |  |
| `DecisionRoot` | 9 | 9 |  |

### QuestDeliveryObjectLayer

Group Quest, dataset id 2098.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Water` | 0 | 0 |  |
| `Air` | 1 | 1 |  |

### QuestDestroyTargetUnitBehaviour

Group Quest, dataset id 1768.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `StandStill` | 2 | 0 |  |
| `Patrol` | 0 | 1 |  |
| `LeaveMap` | 1 | 2 |  |
| `Aggressive` | 4 | 3 |  |
| `Riot` | 5 | 4 |  |
| `Occupy` | 6 | 5 |  |

### QuestEntryCategory

Group Quest, dataset id 2355.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Quests` | 0 | 0 |  |
| `Contracts` | 1 | 1 |  |
| `Tutorials` | 2 | 2 |  |
| `Rumors` | 3 | 3 |  |
| `Achievements` | 4 | 4 |  |
| `Archive` | 5 | 5 |  |
| `Campaign` | 6 | 6 |  |
| `Challenges` | 7 | 7 |  |

### QuestEntryLifetime

Group Quest, dataset id 2626.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `RemoveOnStorylineEnd` | 0 | 0 |  |
| `ArchiveOnStorylineEnd` | 1 | 1 |  |
| `DoNothingOnStorylineEnd` | 2 | 2 |  |

### QuestEntryType

Group Quest, dataset id 2451.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Campaign` | 1 | 0 |  |
| `Default` | 0 | 1 |  |

### QuestEscortMoveTarget

Group Quest, dataset id 379.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MapBorder` | 1 | 0 |  |
| `PlayerKontor` | 3 | 1 |  |
| `TargetObject` | 4 | 2 |  |
| `PrebuiltObject` | 5 | 3 |  |

### QuestInteractionWindowType

Group Quest, dataset id 2434.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Delivery` | 0 | 0 |  |
| `Escort` | 1 | 1 |  |
| `Starter` | 2 | 2 |  |
| `StarterWithoutDecline` | 5 | 3 |  |
| `GoTo` | 3 | 4 |  |
| `Follow` | 4 | 5 |  |
| `MysticVisitor` | 6 | 6 |  |
| `MysticVisitorWithDecision` | 7 | 7 |  |

### QuestJumpToButtonVisibility

Group Quest, dataset id 1713.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Show` | 0 | 0 |  |
| `ShowOnlyFakePings` | 2 | 1 |  |
| `Hide` | 1 | 2 |  |

### QuestObjectDespawn

Group Quest, dataset id 380.

DO NOT CHANGE ORDER, REMOVE/RENAME ENTRIES OR INSERT ENTRIES IN THE MIDDLE

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `LeaveMap` | 0 | 0 |  |
| `Despawn` | 1 | 1 |  |
| `StayOnMap` | 2 | 2 |  |
| `MoveToKontorAndDespawn` | 3 | 3 |  |

### QuestObjectiveEndState

Group Quest, dataset id 2354.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Success` | 0 | 0 |  |
| `Failed` | 1 | 1 |  |
| `TimedOut` | 2 | 2 |  |

### QuestObjectiveTextDisplay

Group Quest, dataset id 2462.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Automatic` | 0 | 0 |  |
| `FullText` | 1 | 1 |  |
| `SplitText` | 2 | 2 |  |

### QuestPicturePuzzleMobSequence

Group Quest, dataset id 1813.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Protest` | 0 | 0 |  |
| `Walk` | 1 | 1 |  |
| `Run` | 2 | 2 |  |

### QuestPicturePuzzleObjectBehaviour

Group Quest, dataset id 1705.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Static` | 0 | 0 |  |
| `Mob` | 1 | 1 |  |

### QuestScope

Group Quest, dataset id 2427.

Used to define access level and lifetime of tags and variables in the quest         system

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Storyline` | 0 | 0 |  |
| `Global` | 1 | 1 |  |

### QuestSpawnTiming

Group Quest, dataset id 1788.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `OnQuestActivated` | 0 | 0 |  |
| `OnQuestTriggered` | 1 | 1 |  |

### QuestState

Group Quest, dataset id 382.

All quest states have to be in order, from beginning of the quest to the end

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Triggered` | 0 | 0 | quest was called out but is not doing anything yet |
| `Active` | 2 | 1 | quest is active and running. the quest is visible in the quest tracker. |
| `Reachable` | 3 | 2 | quest goals reached but the rewards have to be collected in the assignment             center |
| `Reached` | 4 | 3 | quest successfully solved |
| `Failed` | 5 | 4 | quest failed |
| `AbortedAutomatically` | 6 | 5 | quest aborted automatically |
| `AbortedManually` | 7 | 6 | quest aborted by the user |

### QuestSystemType

Group Quest, dataset id 2280.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Quests` | 0 | 0 |  |
| `GovernorDecisions` | 1 | 1 |  |
| `Contracts` | 2 | 2 |  |

### SpecialLogicQuestComponentType

Group Quest, dataset id 2316.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Success` | 0 | 0 |  |
| `Failure` | 1 | 1 |  |
| `Loop` | 2 | 2 |  |
| `Exit` | 3 | 3 |  |
| `DenyAndExit` | 4 | 4 |  |

### ThirdPersonCharacterMode

Group Quest, dataset id 2649.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Person` | 0 | 0 |  |
| `Animal` | 1 | 1 |  |
| `Prop` | 2 | 2 |  |

### TutorialLevel

Group Quest, dataset id 2469.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NewToAnno` | 0 | 0 |  |
| `NewToLimestone` | 1 | 1 |  |
| `NoTutorial` | 2 | 2 |  |

### TutorialStandaloneFeature

Group Quest, dataset id 2650.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `DLC01` | 0 | 0 |  |
| `DLC02` | 1 | 1 |  |
| `DLC03` | 3 | 2 |  |


## ConditionsAndActions

### ActionMoveSearchType

Group ConditionsAndActions, dataset id 1894.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MidPoint` | 0 | 0 |  |
| `Closest` | 1 | 1 |  |

### ActionType

Group ConditionsAndActions, dataset id 384.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `RegisterTrigger` | 0 | 0 |  |
| `ResetTrigger` | 1 | 1 |  |
| `SpawnObjects` | 2 | 2 |  |
| `UnlockAsset` | 9 | 3 |  |
| `WinGame` | 10 | 4 |  |
| `LoseGame` | 11 | 5 |  |
| `ForceTradeOffer` | 12 | 6 |  |
| `UnForceTradeOffer` | 13 | 7 |  |
| `TimerAddTime` | 14 | 8 |  |
| `TimerPause` | 15 | 9 |  |
| `ExecuteScript` | 16 | 10 |  |
| `SetObjectVisibility` | 17 | 11 |  |
| `PlayMovie` | 18 | 12 |  |
| `PlaySound` | 19 | 13 |  |
| `ChangeParticipant` | 21 | 14 |  |
| `Bankrupt` | 22 | 15 |  |
| `PlayCameraSequence` | 23 | 16 |  |
| `DeleteObjects` | 27 | 17 |  |
| `LockAsset` | 28 | 18 |  |
| `TriggerVoicePlayback` | 29 | 19 |  |
| `StartObjectSequence` | 30 | 20 |  |
| `AddGoodsToItemContainer` | 31 | 21 |  |
| `Link` | 34 | 22 |  |
| `SetObjectVariation` | 36 | 23 |  |
| `MoveObject` | 37 | 24 |  |
| `SetObjectGUID` | 39 | 25 |  |
| `SetObjectPosition` | 40 | 26 |  |
| `StartIncident` | 43 | 27 |  |
| `DelayedActions` | 44 | 28 |  |
| `TriggerPopup` | 45 | 29 |  |
| `Notification` | 46 | 30 |  |
| `ExecuteDiplomacyAction` | 51 | 31 |  |
| `EnterSession` | 53 | 32 |  |
| `MenuVisibility` | 54 | 33 |  |
| `DiscoverIsland` | 55 | 34 |  |
| `TriggerMinimapPing` | 56 | 35 |  |
| `LoadSession` | 57 | 36 |  |
| `UnloadSession` | 58 | 37 |  |
| `SetObjectHitpoints` | 60 | 38 |  |
| `ChangeIncident` | 62 | 39 |  |
| `ReplaceItem` | 63 | 40 |  |
| `SetCamera` | 64 | 41 |  |
| `BindItemToQuest` | 65 | 42 |  |
| `ShowTutorialHighlight` | 66 | 43 |  |
| `SetIslandName` | 67 | 44 |  |
| `DeleteItem` | 68 | 45 |  |
| `DeleteStreets` | 70 | 46 |  |
| `ChangeSoundState` | 72 | 47 |  |
| `SpeechBubble` | 74 | 48 |  |
| `EnableTicks` | 75 | 49 |  |
| `ModifyVariable` | 76 | 50 |  |
| `ExecuteActionByChance` | 77 | 51 |  |
| `SetQuestPoolEnablement` | 78 | 52 |  |
| `StartTreasureMapQuest` | 79 | 53 |  |
| `DiscoverParticipant` | 80 | 54 |  |
| `UnlockIrrigationTypeForIsland` | 81 | 55 |  |
| `Effect` | 82 | 56 |  |
| `ApplyMemorization` | 84 | 57 |  |
| `FinishMemorization` | 86 | 58 |  |
| `MoveRiverLevel` | 87 | 59 |  |
| `SetAudioState` | 85 | 60 |  |
| `SetObjectVisualDamage` | 88 | 61 |  |
| `ForceDiplomacyRelation` | 90 | 62 |  |
| `StopObjectMovement` | 91 | 63 |  |
| `ChangeSkin` | 93 | 64 |  |
| `PauseBuilding` | 94 | 65 |  |
| `RemoveTrees` | 96 | 66 |  |
| `SetSelection` | 99 | 67 |  |
| `SetWeather` | 100 | 68 |  |
| `ResetBasin` | 101 | 69 |  |
| `SendUbisoftEvent` | 103 | 70 |  |
| `OverwriteSeason` | 104 | 71 |  |
| `SetNewSeasonPool` | 105 | 72 |  |
| `MoveCameraSequence` | 106 | 73 |  |
| `EmperorTributeResponse` | 107 | 74 |  |
| `StartEmperorTributEvent` | 108 | 75 |  |
| `StopSequenceComponent` | 109 | 76 |  |
| `SetObjectSelectability` | 112 | 77 |  |
| `TriggerTextPopup` | 41 | 78 |  |
| `SetObjectOrientation` | 114 | 79 |  |
| `StartStoryline` | 115 | 80 |  |
| `ChangeIslandVegetation` | 116 | 81 |  |
| `UpdateAmbientArea` | 117 | 82 |  |
| `EndQuestObjective` | 118 | 83 |  |
| `StartQuestFromPool` | 119 | 84 |  |
| `UpdateQuestEntry` | 120 | 85 |  |
| `ChangeReputation` | 121 | 86 |  |
| `ChangeReputationSpecialState` | 122 | 87 |  |
| `TagLocation` | 123 | 88 |  |
| `TagObject` | 124 | 89 |  |
| `ChangeIslandOwner` | 126 | 90 |  |
| `StartNarrativeSequence` | 127 | 91 |  |
| `ChangeCampaignChapter` | 128 | 92 |  |
| `AddCampaignPowerStruggleReason` | 130 | 93 |  |
| `SetObjectName` | 129 | 94 |  |
| `TriggerExplainerPopup` | 132 | 95 |  |
| `SetVariable` | 133 | 96 |  |
| `SetObjectStance` | 134 | 97 |  |
| `DiscoverPosition` | 135 | 98 |  |
| `TriggerParticipantMessage` | 136 | 99 |  |
| `CampaignSpecialActions` | 137 | 100 |  |
| `Misc` | 138 | 101 |  |
| `EndFestival` | 139 | 102 |  |
| `AddItemToMetaStorage` | 140 | 103 |  |
| `EndSpeechBubble` | 141 | 104 |  |
| `SetTutorialLevel` | 142 | 105 |  |
| `VolcanoTriggerPhase` | 143 | 106 | not exported in main;cdlc01 |
| `VolcanoUpdateScheduler` | 144 | 107 | not exported in main;cdlc01 |
| `VolcanoSpawnRockfall` | 145 | 108 | not exported in main;cdlc01 |
| `StartFestival` | 146 | 109 |  |
| `StartCameraShake` | 147 | 110 |  |
| `EnableSeasonCycle` | 148 | 111 |  |
| `ExecuteActionConditional` | 149 | 112 |  |
| `StartSectorProject` | 150 | 113 |  |
| `AdjustSectorProjectContribution` | 151 | 114 |  |
| `PlaceRaceBet` | 152 | 115 |  |
| `ChangeBuildingRank` | 153 | 116 |  |
| `IncreaseItemRacerAttributeLevel` | 154 | 117 |  |
| `StartOverflow` | 156 | 118 |  |
| `LinkObjectLifetimeToStoryline` | 157 | 119 |  |

### CameraMovementAction

Group ConditionsAndActions, dataset id 2093.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `PanNormal` | 0 | 0 |  |
| `PanFastMode` | 1 | 1 |  |
| `RotationYaw` | 3 | 2 |  |
| `Zoom` | 4 | 3 |  |
| `RotationPitch` | 6 | 4 |  |

### ConditionComparisonMode

Group ConditionsAndActions, dataset id 2505.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `CompareWithParticipant` | 0 | 0 |  |
| `CompareWithRank` | 1 | 1 |  |

### ConditionNeedCategoryFulfillmentCalculation

Group ConditionsAndActions, dataset id 2452.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AveragePerCategory` | 0 | 0 | The average need category fulfillment will be checked |
| `MaxPerCategory` | 1 | 1 | The highest need category fulfillment will be checked |

### ConditionOverflowCheck

Group ConditionsAndActions, dataset id 2719.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `GoodsOverflow` | 0 | 0 |  |
| `OverflowEffect` | 1 | 1 |  |

### ConditionResult

Group ConditionsAndActions, dataset id 385.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Success` | 0 | 0 |  |
| `Failed` | 1 | 1 |  |
| `NotYetEvaluated` | 2 | 2 |  |

### ConditionType

Group ConditionsAndActions, dataset id 386.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AlwaysTrue` | 0 | 0 |  |
| `PlayerCounter` | 1 | 1 |  |
| `Event` | 2 | 2 |  |
| `MoveVehicle` | 3 | 3 |  |
| `ActiveSession` | 4 | 4 |  |
| `Timer` | 6 | 5 |  |
| `ObjectSelected` | 10 | 6 |  |
| `QuestDelivery` | 11 | 7 |  |
| `StaticResult` | 12 | 8 |  |
| `CorporationDifficulty` | 15 | 9 |  |
| `QuestStarterObject` | 16 | 10 |  |
| `AlwaysFalse` | 18 | 11 |  |
| `HappyEvent` | 19 | 12 |  |
| `Unlocked` | 20 | 13 |  |
| `QuestEscort` | 21 | 14 |  |
| `QuestSelectObject` | 23 | 15 |  |
| `GoodsInRange` | 24 | 16 |  |
| `QuestItemUsed` | 26 | 17 |  |
| `ItemUsed` | 27 | 18 |  |
| `ItemActionCompleted` | 53 | 19 |  |
| `QuestPickup` | 28 | 20 |  |
| `QuestDestroy` | 30 | 21 |  |
| `QuestPoolQuestRunning` | 33 | 22 |  |
| `QuestStatusQuo` | 34 | 23 |  |
| `QuestPicturePuzzle` | 36 | 24 |  |
| `DEPRECATED_UnlockList` | 37 | 25 |  |
| `ObjectPosition` | 39 | 26 |  |
| `IsCampaign` | 40 | 27 |  |
| `PhotographObject` | 45 | 28 |  |
| `QuestUseItemInArea` | 52 | 29 |  |
| `DiplomacyState` | 47 | 30 |  |
| `InStorage` | 55 | 31 | Checks whether a certain targets holds a certain good or item in its             storage/cargo/etc |
| `QuestFollowShip` | 57 | 32 |  |
| `QuestFakeObjective` | 61 | 33 |  |
| `ObjHPCheck` | 63 | 34 |  |
| `FactoryProductivity` | 64 | 35 |  |
| `QuestTutorial` | 68 | 36 |  |
| `TutorialInteraction` | 67 | 37 |  |
| `ModuleCount` | 70 | 38 |  |
| `IsDiscovered` | 73 | 39 |  |
| `QuestSellObjectToParticipant` | 74 | 40 |  |
| `BuildingsInBlueprintmode` | 75 | 41 |  |
| `TextPopupPagesViewed` | 76 | 42 |  |
| `MonumentEventsActive` | 79 | 43 |  |
| `DiplomacyStateChanged` | 83 | 44 |  |
| `TradeRouteCount` | 86 | 45 |  |
| `QuestGoTo` | 85 | 46 |  |
| `GameEnded` | 87 | 47 |  |
| `IsParticipantInGame` | 93 | 48 |  |
| `IsMultiplayer` | 98 | 49 |  |
| `IsDLCActive` | 100 | 50 |  |
| `IsBuffed` | 106 | 51 |  |
| `Productivity` | 110 | 52 |  |
| `IrrigationCapacityExceeded` | 118 | 53 |  |
| `IsCraftingInProgress` | 122 | 54 |  |
| `TextPopupClosed` | 123 | 55 |  |
| `IslandsWithFertility` | 130 | 56 |  |
| `MonumentProgress` | 140 | 57 |  |
| `ResidentsInBuilding` | 141 | 58 |  |
| `IsPaused` | 142 | 59 |  |
| `TimePassed` | 145 | 60 |  |
| `ProductCapacityReached` | 146 | 61 |  |
| `IrrigatedModules` | 151 | 62 |  |
| `Season` | 152 | 63 |  |
| `IsGamepadMode` | 154 | 64 |  |
| `CameraMovement` | 157 | 65 |  |
| `GamePadAction` | 158 | 66 |  |
| `QuestGamePadAction` | 159 | 67 |  |
| `QuestCameraMovement` | 160 | 68 |  |
| `NeedAttributeCounter` | 163 | 69 |  |
| `CompareVariable` | 164 | 70 |  |
| `CityStatus` | 165 | 71 |  |
| `TechResearched` | 166 | 72 |  |
| `TimeSinceIncident` | 169 | 73 |  |
| `InfectableObjects` | 170 | 74 |  |
| `AreaOwnedByHuman` | 172 | 75 |  |
| `ActiveIncidentCount` | 173 | 76 |  |
| `QuestDiplomacy` | 174 | 77 |  |
| `NeedCategoryFulfillment` | 175 | 78 |  |
| `DominantPatron` | 176 | 79 |  |
| `ContractsFulfilled` | 178 | 80 |  |
| `QuestNeedCategoryFulfillment` | 179 | 81 |  |
| `EmperorRelation` | 180 | 82 |  |
| `Religion` | 181 | 83 |  |
| `QuestConditionObjective` | 182 | 84 |  |
| `RoadQuality` | 183 | 85 |  |
| `IsMaleProtagonist` | 184 | 86 |  |
| `DiplomacyActionResolved` | 185 | 87 |  |
| `IslandName` | 186 | 88 |  |
| `MilitaryAIScared` | 187 | 89 |  |
| `LocationDiscovered` | 196 | 90 |  |
| `ActiveEmperor` | 188 | 91 |  |
| `QuestEvacuate` | 189 | 92 |  |
| `PirateRaid` | 190 | 93 |  |
| `QuestTroopPickup` | 191 | 94 |  |
| `IsMoving` | 192 | 95 |  |
| `NeedFulfillment` | 193 | 96 |  |
| `ObjectCount` | 194 | 97 |  |
| `MapRevealed` | 197 | 98 |  |
| `ModulesCoverage` | 200 | 99 |  |
| `QuestStarterRequest` | 195 | 100 |  |
| `Romanization` | 201 | 101 |  |
| `NotificationTriggered` | 203 | 102 |  |
| `SelectionGroup` | 204 | 103 |  |
| `ActiveTrade` | 205 | 104 |  |
| `InfocornersRead` | 206 | 105 |  |
| `WarState` | 207 | 106 |  |
| `NeedTrend` | 208 | 107 |  |
| `IrrigationPercentage` | 209 | 108 |  |
| `Maintenance` | 210 | 109 |  |
| `QuestDecimate` | 211 | 110 |  |
| `OwnedInHallOfFame` | 213 | 111 |  |
| `UnderInvasion` | 214 | 112 |  |
| `IsProducible` | 215 | 113 |  |
| `VolcanoPhaseActive` | 216 | 114 | not exported in main;cdlc01 |
| `FestivalCanStart` | 218 | 115 |  |
| `FestivalActive` | 219 | 116 |  |
| `GoodProduction` | 220 | 117 |  |
| `LimitedLodeGood` | 221 | 118 |  |
| `DoesQuestComponentExist` | 222 | 119 |  |
| `HasDeliveredToSectorProject` | 223 | 120 |  |
| `RacerCount` | 224 | 121 |  |
| `SectorProjectPhaseActive` | 225 | 122 |  |
| `ItemRacerAttribute` | 226 | 123 |  |
| `IsRaceActive` | 227 | 124 |  |
| `RebellionJoinState` | 228 | 125 |  |
| `BuildingRank` | 229 | 126 |  |
| `RaceOutcome` | 230 | 127 |  |
| `HasOverflow` | 231 | 128 |  |
| `Skin` | 232 | 129 |  |
| `MilitaryAIHasTarget` | 233 | 130 |  |

### GoodsInRangeType

Group ConditionsAndActions, dataset id 1773.

The type of check that should be used to check if enough goods are available

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `TargetObject` | 0 | 0 | The check has to be done via goods/items on a ship |
| `Area` | 1 | 1 | The check has to be done through an area's kontor. The goods are then removed from the related kontor when available |
| `Meta` | 2 | 2 | The check is done on a meta level and meta products are subtracted when the goods are available (e.g. Money delivery) |

### ItemUsedCalculationType

Group ConditionsAndActions, dataset id 2515.

Defines the type how items are counted for the item used condition

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AllItems` | 0 | 0 | Every item counts regardless of the location |
| `InSameArea` | 1 | 1 | Only items in the same area are counted |
| `InSameObject` | 2 | 2 | Only items in the same object are counted |

### MiscActions

Group ConditionsAndActions, dataset id 2549.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `CapitulateRebellion` | 0 | 0 |  |
| `AllowRivalSettlePermission` | 1 | 1 |  |
| `DenyRivalSettlePermission` | 2 | 2 |  |
| `TriggerNotificationFirstObsidian` | 3 | 3 |  |

### PlayerCounterScopeSelection

Group ConditionsAndActions, dataset id 2588.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `HighestValue` | 0 | 0 |  |
| `LowestValue` | 1 | 1 |  |

### RaceTrackState

Group ConditionsAndActions, dataset id 2697.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Idle` | 0 | 0 |  |
| `EventRacePreperation` | 1 | 1 |  |
| `EventRace` | 2 | 2 |  |
| `PractiseRace` | 3 | 3 |  |
| `AnyRace` | 4 | 4 |  |

### SpawnBorderDistance

Group ConditionsAndActions, dataset id 388.

Defines the min and max distances for different spawning areas according to the         map borders. Values are percentages according to the current map's width.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Near` | 0 | 0 | Defines the min and max distance for spawn area calculated from the map             borders (playable area). Values are percentages according to the current map's width (if             the map's width != map's length, then the longest value is taken as reference) |
| `Mid` | 1 | 1 | Defines the min and max distance for spawn area calculated from the map             borders (playable area). Values are percentages according to the current map's width (if             the map's width != map's length, then the longest value is taken as reference) |
| `Far` | 2 | 2 | Defines the min and max distance for spawn area calculated from the map             borders (playable area). Values are percentages according to the current map's width (if             the map's width != map's length, then the longest value is taken as reference) |

### SpawnIslandDistance

Group ConditionsAndActions, dataset id 389.

Defines the min and max distances for different spawning areas according to the         distance to an island. Values are given in tiles.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Near` | 0 | 0 | Defines the min and max distance for spawn area to any island. Values are             absolute values in map tiles. |
| `Mid` | 1 | 1 | Defines the min and max distance for spawn area to any island. Values are             absolute values in map tiles. |
| `Far` | 2 | 2 | Defines the min and max distance for spawn area to any island. Values are             absolute values in map tiles. |

### SpecialAssetVariableSetter

Group ConditionsAndActions, dataset id 2684.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `LastRacerItemOfRaceTrackBuilding` | 0 | 0 |  |
| `EnemySponsorOfRaceTrackBuilding` | 1 | 1 |  |
| `SectorProjectWinner` | 2 | 2 | The participant that completed the final stage of a sector project first. Returns 0 if no one reached that state, yet |

### SpecialTextVariableSetter

Group ConditionsAndActions, dataset id 2685.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ChallengeBetTextOfRaceTrackBuilding` | 0 | 0 |  |

### SpecialVariableSetter

Group ConditionsAndActions, dataset id 2542.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `BailoutMoneyAmount` | 0 | 0 |  |
| `StoryLineOwnerParticipant` | 1 | 1 |  |

### SubConditionCompletionOrder

Group ConditionsAndActions, dataset id 390.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Parallel` | 0 | 0 |  |
| `Linear` | 1 | 1 |  |
| `MutuallyExclusive` | 2 | 2 |  |

### Tristate

Group ConditionsAndActions, dataset id 1938.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `DontCare` | 0 | 0 |  |
| `True` | 1 | 1 |  |
| `False` | 2 | 2 |  |

### VariableType

Group ConditionsAndActions, dataset id 2679.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Int` | 0 | 0 |  |
| `Float` | 1 | 1 |  |
| `Bool` | 2 | 2 |  |
| `String` | 3 | 3 |  |
| `Text` | 4 | 4 |  |
| `Time` | 5 | 5 |  |
| `Asset` | 6 | 6 |  |

### WaterLocation

Group ConditionsAndActions, dataset id 2320.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NorthEast` | 0 | 0 |  |
| `NorthWest` | 1 | 1 |  |
| `SouthEast` | 2 | 2 |  |
| `SouthWest` | 3 | 3 |  |
| `Center` | 4 | 4 |  |


## GameSetup

### BannerType

Group GameSetup, dataset id 2583.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `LogoColor` | 0 | 0 |  |
| `Shape` | 1 | 1 |  |
| `Pattern` | 2 | 2 |  |
| `BackgroundPattern` | 3 | 3 |  |
| `Stripe` | 4 | 4 |  |

### Channel

Group GameSetup, dataset id 1849.

Channels are used for chat and voicechat filtering

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Coop` | 5 | 0 |  |
| `Team` | 1 | 1 |  |
| `All` | 0 | 2 |  |
| `Whisper` | 3 | 3 |  |

### GameType

Group GameSetup, dataset id 1709.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Campaign` | 1 | 0 |  |
| `Sandbox` | 0 | 1 |  |
| `Scenario` | 2 | 2 |  |

### HappyDayEvent

Group GameSetup, dataset id 1862.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ChristmanSeason` | 0 | 0 |  |
| `HolyNight` | 1 | 1 |  |
| `NewYears` | 2 | 2 |  |
| `Easter` | 3 | 3 |  |
| `StPatricksDay` | 4 | 4 |  |
| `EarthDay` | 5 | 5 |  |
| `Halloween` | 6 | 6 |  |
| `NewYearsEve` | 7 | 7 |  |
| `Christmas` | 8 | 8 |  |

### MPCoopPeer

Group GameSetup, dataset id 1847.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Peer1` | 0 | 0 |  |
| `Peer2` | 1 | 1 |  |
| `Peer3` | 2 | 2 |  |
| `Peer4` | 3 | 3 |  |

### MPGameMode

Group GameSetup, dataset id 2358.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Singleplayer` | 0 | 0 | Only one player |
| `Coop` | 1 | 1 | Multiplayer game where all human players are part of the same participant |
| `CompetitiveMultiplayer` | 2 | 2 | Multiplayer game with multiply human players not part of the same participant |

### MPSlot

Group GameSetup, dataset id 1846.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Slot1` | 0 | 0 |  |
| `Slot2` | 1 | 1 |  |
| `Slot3` | 2 | 2 |  |
| `Slot4` | 3 | 3 |  |

### Peer

Group GameSetup, dataset id 449.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Slot1` | 0 | 0 |  |
| `Slot2` | 1 | 1 |  |
| `Slot3` | 2 | 2 |  |
| `Slot4` | 3 | 3 |  |
| `Slot5` | 172 | 4 |  |
| `Slot6` | 173 | 5 |  |
| `Slot7` | 174 | 6 |  |
| `Slot8` | 175 | 7 |  |
| `Slot9` | 176 | 8 |  |
| `Slot10` | 177 | 9 |  |
| `Slot11` | 178 | 10 |  |
| `Slot12` | 179 | 11 |  |
| `Slot13` | 180 | 12 |  |
| `Slot14` | 181 | 13 |  |
| `Slot15` | 182 | 14 |  |
| `Slot16` | 183 | 15 |  |

### PersistentCoopCanCreateState

Group GameSetup, dataset id 2608.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `PersistentCoopPossible` | 0 | 0 |  |
| `PersistentCoopAsOwner` | 1 | 1 |  |
| `BlockedThroughVersus` | 2 | 2 |  |
| `BlockedThroughSinglePlayer` | 3 | 3 |  |
| `BlockedThroughOwnerOfOther` | 4 | 4 |  |
| `PersistentCoopAsMember` | 5 | 5 |  |
| `BackendUnavailable` | 6 | 6 |  |


## Difficulty

### CorporationDifficulty

Group Difficulty, dataset id 392.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `VeryEasy` | 20 | 0 |  |
| `Easy` | 0 | 1 |  |
| `Medium` | 1 | 2 |  |
| `Hard` | 2 | 3 |  |
| `VeryHard` | 21 | 4 |  |

### DCConstructionCostRefund

Group Difficulty, dataset id 393.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Full` | 0 | 0 |  |
| `Half` | 1 | 1 |  |
| `None` | 2 | 2 |  |
| `PayCredits` | 3 | 3 |  |

### DCContinentalIslandAllowRivalSettling

Group Difficulty, dataset id 2633.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `No` | 0 | 0 |  |
| `Yes` | 1 | 1 |  |

### DCContinentalIslandSettlementCosts

Group Difficulty, dataset id 2631.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Normal` | 0 | 0 |  |
| `Free` | 1 | 1 |  |

### DCContinentalIslandStart

Group Difficulty, dataset id 2632.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Regular` | 0 | 0 |  |
| `ContinentalLatium` | 1 | 1 |  |

### DCContractCooldown

Group Difficulty, dataset id 403.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Often` | 0 | 0 |  |
| `Normal` | 1 | 1 |  |
| `Rare` | 2 | 2 |  |

### DCCustomVictoryConditionType

Group Difficulty, dataset id 2013.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ReachAnytime` | 0 | 0 |  |
| `ReachAtEnd` | 1 | 1 |  |
| `ReachNever` | 2 | 2 |  |

### DCDistributionWorkforce

Group Difficulty, dataset id 395.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Plenty` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Spare` | 2 | 2 |  |

### DCDLC3MainStory

Group Difficulty, dataset id 2710.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `On` | 0 | 0 |  |
| `Off` | 1 | 1 |  |

### DCEnableGameSeedInRacerAttributeCalculations

Group Difficulty, dataset id 2675.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `On` | 0 | 0 |  |
| `Off` | 1 | 1 |  |

### DCFertilities

Group Difficulty, dataset id 2470.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `High` | 2 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Low` | 0 | 2 |  |

### DCGoodsOverflow

Group Difficulty, dataset id 2724.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Easy` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Hard` | 2 | 2 |  |

### DCGoodsRemoval

Group Difficulty, dataset id 2726.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Off` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Hard` | 2 | 2 |  |

### DCHippodromeBetting

Group Difficulty, dataset id 2692.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `On` | 0 | 0 |  |
| `Off` | 1 | 1 |  |

### DCInactiveCosts

Group Difficulty, dataset id 396.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Off` | 0 | 0 |  |
| `Half` | 2 | 1 |  |
| `On` | 1 | 2 |  |

### DCIncidentPrevention

Group Difficulty, dataset id 2612.

Incident prevention means no incidents if attribut treshold is over x

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Easy` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `NoPrevention` | 2 | 2 |  |

### DCIncidents

Group Difficulty, dataset id 397.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Easy` | 1 | 0 |  |
| `Medium` | 2 | 1 |  |
| `Hard` | 3 | 2 |  |

### DCIncludeShipsForAnnihilation

Group Difficulty, dataset id 2398.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `On` | 1 | 0 |  |
| `Off` | 0 | 1 |  |

### DCLossCondition

Group Difficulty, dataset id 399.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `BailoutWithSlowLiquidation` | 0 | 0 |  |
| `BailoutWithFastLiquidation` | 1 | 1 |  |
| `Bankrupt` | 2 | 2 |  |

### DCMaintenance

Group Difficulty, dataset id 2611.

Defines a factor for all maintenance costs of non military objects

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Low` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `High` | 2 | 2 |  |

### DCMetaInventoryAccess

Group Difficulty, dataset id 2466.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Allow` | 0 | 0 |  |
| `Deny` | 1 | 1 |  |

### DCMoneyBailout

Group Difficulty, dataset id 2397.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Always` | 2 | 0 |  |
| `Once` | 1 | 1 |  |
| `Off` | 0 | 2 |  |

### DCNeedConsumption

Group Difficulty, dataset id 2506.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Low` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `High` | 2 | 2 |  |
| `VeryHigh` | 3 | 3 |  |

### DCNegativeCityStatusAttributes

Group Difficulty, dataset id 2613.

How much negative attributes are generated by city status

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `VeryEasy` | 3 | 0 |  |
| `Easy` | 0 | 1 |  |
| `Medium` | 1 | 2 |  |
| `Hard` | 2 | 3 |  |

### DCOverSupplyBonus

Group Difficulty, dataset id 2716.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Inactive` | 3 | 0 |  |
| `On` | 2 | 1 |  |
| `Off` | 1 | 2 |  |

### DCPiratesDormancy

Group Difficulty, dataset id 2447.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Dormant` | 0 | 0 |  |
| `Active` | 1 | 1 |  |
| `Defeated` | 2 | 2 |  |

### DCPiratesPatrols

Group Difficulty, dataset id 2450.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Short` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Far` | 2 | 2 |  |

### DCPiratesRaids

Group Difficulty, dataset id 2448.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Easy` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Hard` | 2 | 2 |  |

### DCPiratesWarFleetSize

Group Difficulty, dataset id 2449.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Easy` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Hard` | 2 | 2 |  |

### DCPiratesWarThreats

Group Difficulty, dataset id 2548.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Easy` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Hard` | 2 | 2 |  |

### DCRacerHighlight

Group Difficulty, dataset id 2693.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Color1` | 1 | 1 |  |
| `Color2` | 2 | 2 |  |
| `Color3` | 3 | 3 |  |
| `Color4` | 4 | 4 |  |
| `Color5` | 5 | 5 |  |
| `Color6` | 6 | 6 |  |

### DCRawMaterials

Group Difficulty, dataset id 2471.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `High` | 2 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Low` | 0 | 2 |  |

### DCRelocateBuildings

Group Difficulty, dataset id 409.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `On` | 0 | 0 |  |
| `PayCredits` | 2 | 1 |  |
| `Off` | 1 | 2 |  |

### DCResearchSpeed

Group Difficulty, dataset id 2617.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `VeryFast` | 5 | 0 |  |
| `Fast` | 6 | 1 |  |
| `Medium` | 7 | 2 |  |
| `Slow` | 8 | 3 |  |
| `VerySlow` | 9 | 4 |  |

### DCRevealedMap

Group Difficulty, dataset id 1682.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `On` | 0 | 0 |  |
| `Off` | 1 | 1 |  |

### DCSettlementCost

Group Difficulty, dataset id 2502.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Low` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `High` | 2 | 2 |  |

### DCShowHippodromeRacerStats

Group Difficulty, dataset id 2676.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `On` | 0 | 0 |  |
| `Off` | 1 | 1 |  |

### DCStartCredits

Group Difficulty, dataset id 411.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Plenty` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Spare` | 2 | 2 |  |

### DCStartForestSize

Group Difficulty, dataset id 2472.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Large` | 2 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Small` | 0 | 2 |  |

### DCStartGoods

Group Difficulty, dataset id 2413.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Plenty` | 0 | 0 |  |
| `Standard` | 1 | 1 |  |
| `Little` | 2 | 2 |  |

### DCStartSessionIslandSize

Group Difficulty, dataset id 2473.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Large` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Small` | 2 | 2 |  |

### DCStartShips

Group Difficulty, dataset id 1666.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `WarFleet` | 3 | 0 |  |
| `TradeFleet` | 2 | 1 |  |
| `Escort` | 4 | 2 |  |
| `OneShip` | 1 | 3 |  |
| `None` | 0 | 4 |  |

### DCStartWithKontor

Group Difficulty, dataset id 1688.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Standard` | 1 | 0 |  |
| `Off` | 0 | 1 |  |

### DCTaxes

Group Difficulty, dataset id 410.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Spare` | 2 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Plenty` | 0 | 2 |  |

### DCTraderPassiveTradeBudget

Group Difficulty, dataset id 2662.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `VeryHigh` | 0 | 0 |  |
| `Normal` | 1 | 1 |  |

### DCTraderPassiveTradeStock

Group Difficulty, dataset id 2661.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AllGoods` | 0 | 0 |  |
| `Normal` | 1 | 1 |  |

### DCTraderRefillRate

Group Difficulty, dataset id 415.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Plenty` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Sparse` | 2 | 2 |  |

### DCTraderTradePrices

Group Difficulty, dataset id 2663.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Low` | 0 | 0 |  |
| `Normal` | 1 | 1 |  |

### DCVictoryConditionAllOrOne

Group Difficulty, dataset id 1767.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Off` | 2 | 0 |  |
| `One` | 0 | 1 |  |
| `All` | 1 | 2 |  |

### DCVictoryConditionDiplomacy

Group Difficulty, dataset id 1774.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Off` | 1 | 0 |  |
| `On` | 2 | 1 |  |

### DCVictoryConditionIncome

Group Difficulty, dataset id 1764.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Easy` | 1 | 1 |  |
| `Medium` | 2 | 2 |  |
| `Hard` | 3 | 3 |  |

### DCVictoryConditionInvestors

Group Difficulty, dataset id 1761.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Easy` | 1 | 1 |  |
| `Medium` | 2 | 2 |  |
| `Hard` | 3 | 3 |  |

### DCVictoryConditionMonuments

Group Difficulty, dataset id 1760.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Easy` | 1 | 1 |  |
| `Medium` | 2 | 2 |  |
| `Hard` | 3 | 3 |  |

### DCVictoryConditionPopulation

Group Difficulty, dataset id 1762.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Easy` | 1 | 1 |  |
| `Medium` | 2 | 2 |  |
| `Hard` | 3 | 3 |  |

### DCVictoryConditionWealth

Group Difficulty, dataset id 1763.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Easy` | 1 | 1 |  |
| `Medium` | 2 | 2 |  |
| `Hard` | 3 | 3 |  |

### DCVolcanoEruptionActive

Group Difficulty, dataset id 2641.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `On` | 0 | 0 |  |
| `Off` | 1 | 1 |  |

### DCVolcanoIncidents

Group Difficulty, dataset id 2644.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Easy` | 0 | 0 |  |
| `Hard` | 1 | 1 |  |

### DCVolcanoObsidianDeposits

Group Difficulty, dataset id 2643.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Plenty` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Sparse` | 2 | 2 |  |

### DCVolcanoObsidianDrops

Group Difficulty, dataset id 2642.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Plenty` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Off` | 2 | 2 |  |

### DCVolcanoSchedulerEruptionLength

Group Difficulty, dataset id 2646.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Short` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Long` | 2 | 2 |  |

### DCVolcanoSchedulerIntervalDuration

Group Difficulty, dataset id 2645.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Long` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Inferno` | 2 | 2 |  |

### DifficultyCategory

Group Difficulty, dataset id 416.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ConstructionCostRefund` | 3 | 0 |  |
| `RelocateBuildings` | 9 | 1 |  |
| `InactiveCosts` | 16 | 2 | Should factories have maintenance costs, even if they are inactive? |
| `Taxes` | 1 | 3 |  |
| `NegativeCityStatusAttributes` | 64 | 4 |  |
| `SettlementCost` | 60 | 5 |  |
| `Incidents` | 21 | 6 |  |
| `IncidentPrevention` | 63 | 7 |  |
| `NeedConsumption` | 61 | 8 |  |
| `Maintenance` | 62 | 9 |  |
| `TraderRefillRate` | 10 | 10 |  |
| `ContractCooldown` | 5 | 11 |  |
| `MoneyBailout` | 50 | 12 |  |
| `MetaInventoryAccess` | 59 | 13 |  |
| `IncludeShipsForAnnihilation` | 51 | 14 |  |
| `StartShips` | 22 | 15 |  |
| `StartWithKontor` | 31 | 16 |  |
| `StartCredits` | 2 | 17 |  |
| `StartGoods` | 53 | 18 |  |
| `DistributionWorkforce` | 4 | 19 |  |
| `RevealedMap` | 25 | 20 |  |
| `MapType` | 42 | 21 |  |
| `StartSessionIslandSize` | 28 | 22 |  |
| `StartSessionIslandDifficulty` | 27 | 23 |  |
| `Fertility` | 29 | 24 |  |
| `StartForestSize` | 54 | 25 |  |
| `RawMaterial` | 55 | 26 |  |
| `LossCondition` | 0 | 27 |  |
| `VictoryConditionMonuments` | 33 | 28 |  |
| `VictoryConditionInvestors` | 34 | 29 |  |
| `VictoryConditionPopulation` | 35 | 30 |  |
| `VictoryConditionWealth` | 36 | 31 |  |
| `VictoryConditionIncome` | 37 | 32 |  |
| `VictoryConditionAllOrOne` | 38 | 33 |  |
| `VictoryConditionDiplomacy` | 41 | 34 |  |
| `ResearchSpeed` | 65 | 35 |  |
| `TraderPassiveTradeStock` | 76 | 36 |  |
| `TraderPassiveTradeBudget` | 77 | 37 |  |
| `TraderTradePrices` | 78 | 38 |  |
| `ContinentalIslandSettlementCosts` | 66 | 39 |  |
| `ContinentalIslandStart` | 67 | 40 |  |
| `ContinentalIslandAllowRivalSettling` | 68 | 41 |  |
| `VolcanoEruptionActive` | 69 | 42 | not exported in main;cdlc01 |
| `VolcanoObsidianDrops` | 70 | 43 | not exported in main;cdlc01 |
| `VolcanoObsidianDeposits` | 71 | 44 | not exported in main;cdlc01 |
| `VolcanoIncidents` | 72 | 45 | not exported in main;cdlc01 |
| `VolcanoSchedulerIntervalLength` | 73 | 46 | not exported in main;cdlc01 |
| `VolcanoSchedulerEruptionLength` | 74 | 47 | not exported in main;cdlc01 |
| `EnableGameSeedInRacerAttributeCalculations` | 79 | 48 | Used in DLC 02 - Hippodrome |
| `ShowHippodromeRacerStats` | 80 | 49 | Used in DLC 02 - Hippodrome |
| `HippodromeBetting` | 81 | 50 |  |
| `DLC3MainStory` | 83 | 51 |  |
| `OverSupplyBonus` | 84 | 52 |  |
| `GoodsOverflow` | 85 | 53 |  |
| `GoodsRemoval` | 86 | 54 |  |


## Objects

### BuildingBlockType

Group Objects, dataset id 1738.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `DontCare` | 0 | 0 |  |
| `Corner` | 1 | 1 |  |
| `Mid` | 2 | 2 |  |
| `TCrossing` | 3 | 3 |  |
| `Crossing` | 4 | 4 |  |
| `End` | 5 | 5 |  |
| `Single` | 6 | 6 |  |

### ConnectorType

Group Objects, dataset id 2313.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Street` | 0 | 0 |  |
| `Aqueduct` | 1 | 1 |  |
| `Canal` | 2 | 2 |  |
| `SewerOverground` | 4 | 3 |  |
| `SewerUnderground` | 5 | 4 |  |

### FarmType

Group Objects, dataset id 1886.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoFarm` | 0 | 0 |  |
| `PlantFarm` | 1 | 1 |  |
| `AnimalFarm` | 2 | 2 |  |

### MultiSelectionType

Group Objects, dataset id 2540.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `NavalUnits` | 1 | 1 |  |
| `LandUnits` | 2 | 2 |  |

### ObjectPositionType

Group Objects, dataset id 423.

Type of object positioning.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Static` | 0 | 0 | Object is placed once and stays there (e.g. a building) |
| `Dynamic` | 1 | 1 | Object moves around (e.g. a ship) |
| `Unmanaged` | 2 | 2 |  |

### ObjectType

Group Objects, dataset id 424.

The type of any ingame object. The order of the types defines which object pool         is queried first for any request (e.g. GetObject(), DeleteObject(), ...)

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `GameObject` | 0 | 0 | default gameobject, saved into savegame, only loaded from map when loading             first time |
| `FeedbackObject` | 1 | 1 | never serialized or exported by editor |
| `NaturePreset` | 2 | 2 | editor exports every nature object into this one |
| `Nature` | 3 | 3 | nature objects created by player |
| `EditorObject` | 4 | 4 | always serialized from map, never stored to savegames |
| `EditorOnlyObject` | 7 | 5 |  |
| `NotSerialized` | 5 | 6 | Objects that are not serialized by GameObjectManager. Assumption: Not             relevant for game logic |
| `Prop` | 6 | 7 | only a visual doodad, never saved |

### RestrictionCategories

Group Objects, dataset id 2513.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 3 | 0 |  |
| `Villa` | 0 | 1 |  |
| `GuestHouse` | 1 | 2 |  |
| `Tower` | 2 | 3 |  |

### RomanizationType

Group Objects, dataset id 2271.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Roman` | 0 | 0 |  |
| `Regional` | 1 | 1 |  |
| `None` | 2 | 2 |  |

### SkinCategoryType

Group Objects, dataset id 2281.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 1 | 0 |  |
| `Marsh` | 0 | 1 |  |

### SkinDefaultType

Group Objects, dataset id 2659.

Different Types of Skinnable Objects have different Default-Skin Balancing

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Building` | 0 | 0 |  |
| `MeshGraph` | 1 | 1 |  |
| `Unit` | 2 | 2 |  |

### TrailerType

Group Objects, dataset id 426.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Coach` | 0 | 0 |  |
| `TrainStatic` | 1 | 1 |  |
| `TrainDynamic` | 2 | 2 |  |

### UniqueScope

Group Objects, dataset id 1866.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Area` | 1 | 1 |  |
| `Session` | 2 | 2 |  |
| `Game` | 3 | 3 |  |

### UniqueType

Group Objects, dataset id 427.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Monument01` | 2 | 1 |  |
| `Headquarter` | 7 | 2 |  |
| `Shrine` | 65 | 3 |  |
| `Guesthouse` | 66 | 4 |  |
| `Depot` | 67 | 5 |  |
| `VillaMilitiaAuxilia` | 68 | 6 |  |
| `VillaMilitiaArcher` | 69 | 7 |  |
| `VillaMilitiaCavalry` | 70 | 8 |  |
| `Monument02` | 71 | 9 |  |
| `Ornament01` | 72 | 10 |  |

### UpgradeMode

Group Objects, dataset id 2148.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Change` | 0 | 0 |  |
| `Replace` | 1 | 1 |  |

### VariationControl

Group Objects, dataset id 2394.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Static` | 0 | 0 |  |
| `ByPlayer` | 1 | 1 |  |
| `Religion` | 2 | 2 |  |
| `MonumentEvent` | 3 | 3 |  |
| `AqueductConsumer` | 4 | 4 |  |
| `Marsh` | 5 | 5 |  |
| `Slot` | 6 | 6 |  |


## Walking

### PathPlannerLayer

Group Walking, dataset id 418.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Military` | 0 | 0 |  |
| `Street` | 1 | 1 |  |
| `Water` | 2 | 2 |  |
| `Air` | 3 | 3 |  |
| `Feedback` | 4 | 4 |  |
| `Animal` | 8 | 5 |  |
| `FeedbackWater` | 10 | 6 |  |
| `MilitaryEnemy` | 11 | 7 |  |
| `StaticBlocker` | 14 | 8 |  |
| `MilitarySteering` | 12 | 9 |  |
| `MilitaryEnemySteering` | 13 | 10 |  |

### PathPlannerTopology

Group Walking, dataset id 1700.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `QuadTree` | 0 | 0 |  |
| `Grid` | 1 | 1 |  |
| `SparseGrid` | 2 | 2 |  |
| `Special` | 3 | 3 |  |

### UnitUniqueType

Group Walking, dataset id 1816.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Flagship` | 1 | 1 |  |
| `Scout` | 4 | 2 |  |


## Military

### DangerLayer

Group Military, dataset id 2089.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ImmobileUnits` | 0 | 0 |  |
| `AllUnits` | 1 | 1 |  |

### TakeoverCosts

Group Military, dataset id 2531.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Nothing` | 3 | 0 |  |
| `Money` | 4 | 1 |  |
| `Reputation` | 5 | 2 |  |

### TakeOverTransformation

Group Military, dataset id 1775.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ChangeOwner` | 3 | 0 |  |
| `TakeAndRaze` | 1 | 1 |  |
| `Raze` | 0 | 2 |  |
| `Vassalize` | 2 | 3 |  |


## Collectables

### CollectableType

Group Collectables, dataset id 1851.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `WaterCollectable` | 0 | 0 |  |
| `LandCollectable` | 1 | 1 |  |


## Aqueducts

### AqueductNodeAssetType

Group Aqueducts, dataset id 2510.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Tower` | 0 | 0 |  |
| `WallCrossing` | 1 | 1 |  |
| `Curve90` | 2 | 2 |  |
| `TowerOpening` | 3 | 3 |  |
| `ConnectorSource` | 4 | 4 |  |
| `ConnectorSourceEgypt` | 7 | 5 |  |
| `ConnectorDistributor` | 5 | 6 |  |
| `ConnectorDistributorDiagonal` | 6 | 7 |  |


## MeshGraph

### MeshGraphAdditionalConfigType

Group MeshGraph, dataset id 2312.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Gate` | 0 | 0 |  |

### MeshGraphBridgeArchType

Group MeshGraph, dataset id 2552.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Straight` | 0 | 0 |  |
| `AngularUp` | 1 | 1 |  |
| `RoundUp` | 2 | 2 |  |

### MeshGraphBuildProblem

Group MeshGraph, dataset id 2370.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Assert` | 0 | 0 |  |
| `BlockedByBuildabilityGrid` | 1 | 1 |  |
| `NoNewEdgeAdded` | 2 | 2 |  |
| `SameStartAndEndTile` | 3 | 3 |  |
| `EdgeHasSameNodes` | 4 | 4 |  |
| `SplittingEdgeNotAllowed` | 5 | 5 |  |
| `CompletelyOverlappingHigherPriorityEdge` | 6 | 6 |  |
| `EdgeOverlapsExistingEdge` | 7 | 7 |  |
| `InvalidIntersection` | 8 | 8 |  |
| `BlockedByNeighborCrossing` | 9 | 9 |  |
| `BlockedByOwnCrossingAtCrossing` | 10 | 10 |  |
| `BlockedByParallelBridge` | 12 | 11 |  |
| `BlockedByParallelNeighbor` | 13 | 12 |  |
| `BlockedByNearbyNeighbor` | 14 | 13 |  |
| `BlockedByAlreadyConnectedNode` | 15 | 14 |  |
| `InvalidBridgeStart` | 16 | 15 |  |
| `InvalidBridgeEnd` | 17 | 16 |  |
| `HasAcuteAngle` | 18 | 17 |  |
| `InvalidConnectedAqueductID` | 19 | 18 |  |
| `BlockedByBuildingRadiusOverlap` | 20 | 19 |  |
| `NodeDoesNotAllowCrossing` | 21 | 20 |  |
| `CrossingIsParallel` | 22 | 21 |  |
| `CrossingIsForbidden` | 23 | 22 |  |
| `CrossingIsForbiddenAtNode` | 24 | 23 |  |
| `NoOrthogonalCrossing` | 25 | 24 |  |
| `NoValidHeight` | 26 | 25 |  |
| `CouldNotReplaceAllLockedStyles` | 27 | 26 |  |
| `BlockedByPillar` | 28 | 27 |  |
| `BlockedByWater` | 29 | 28 |  |
| `BlockedByMarsh` | 30 | 29 |  |
| `BlockedByNonStaticMarsh` | 31 | 30 |  |
| `NotPayable` | 32 | 31 |  |
| `BlockedByThreatState` | 33 | 32 |  |
| `SingleTileNotSupported` | 34 | 33 |  |
| `AreaNotOwned` | 35 | 34 |  |
| `MergingEdgeNotAllowed` | 36 | 35 |  |
| `InvalidSewerHeight` | 37 | 36 |  |

### MeshGraphCrossingReason

Group MeshGraph, dataset id 2286.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `River` | 0 | 0 |  |
| `Marsh` | 1 | 1 |  |
| `Wall` | 2 | 2 |  |
| `Street` | 3 | 3 |  |
| `Sea` | 4 | 4 |  |
| `Coast` | 6 | 5 |  |
| `Canal` | 5 | 6 |  |
| `Hedge` | 7 | 7 |  |
| `Embankment` | 8 | 8 |  |
| `Sewer` | 9 | 9 |  |

### MeshGraphType

Group MeshGraph, dataset id 2291.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Street` | 0 | 0 |  |
| `Wall` | 1 | 1 |  |
| `Aqueduct` | 2 | 2 |  |
| `Canal` | 3 | 3 |  |
| `Hedge` | 4 | 4 |  |
| `Sewer` | 5 | 5 |  |


## MapGenerator

### ConstructionAreaSize

Group MapGenerator, dataset id 2328.

Size of Construction Area (Thresholds configured in 2002538 MapGenerator)

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Small` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Large` | 2 | 2 |  |
| `XL` | 4 | 3 |  |
| `Continental` | 3 | 4 |  |

### IslandDifficulty

Group MapGenerator, dataset id 429.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Normal` | 0 | 0 |  |
| `Hard` | 1 | 1 |  |

### IslandForcedRotation

Group MapGenerator, dataset id 1856.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `DontCare` | 0 | 0 |  |
| `_0` | 1 | 1 |  |
| `_90` | 2 | 2 |  |
| `_180` | 3 | 3 |  |
| `_270` | 4 | 4 |  |

### IslandGameType

Group MapGenerator, dataset id 1858.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SandboxSingleplayer` | 1 | 0 |  |
| `SandboxMultilayer` | 2 | 1 |  |
| `CampaignMode` | 3 | 2 |  |

### IslandSize

Group MapGenerator, dataset id 430.

Slot Size while map generation (thresholds configured in 2002538 MapGenerator)

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Small` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Large` | 2 | 2 |  |
| `XL` | 4 | 3 |  |
| `Continental` | 6 | 4 |  |

### IslandType

Group MapGenerator, dataset id 431.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Normal` | 0 | 0 |  |
| `Starter` | 1 | 1 |  |
| `Decoration` | 2 | 2 |  |
| `ThirdParty` | 3 | 3 |  |
| `PirateIsland` | 4 | 4 |  |
| `CliffIsland` | 5 | 5 |  |
| `ReservedForPlayer` | 6 | 6 |  |
| `VolcanicIsland` | 7 | 7 | not exported in main;cdlc01 |

### MapTemplateSize

Group MapGenerator, dataset id 432.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Small` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Large` | 2 | 2 |  |

### ResourceAmount

Group MapGenerator, dataset id 433.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Low` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `High` | 2 | 2 |  |


## Jira

### JiraFeedbackTopic

Group Jira, dataset id 434.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Gameplay` | 0 | 0 |  |
| `AI` | 1 | 1 |  |
| `Audio` | 2 | 2 |  |
| `Graphics` | 3 | 3 |  |
| `Controls` | 4 | 4 |  |
| `Leveldesign` | 5 | 5 |  |
| `Multiplayer` | 6 | 6 |  |
| `UI` | 7 | 7 |  |
| `Other` | 8 | 8 |  |

### JiraFeedbackType

Group Jira, dataset id 435.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Feedback` | 0 | 0 |  |
| `Bug` | 1 | 1 |  |
| `Improvement` | 2 | 2 |  |


## Economy

### FreeAreaType

Group Economy, dataset id 422.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 4 | 0 |  |
| `Forest` | 0 | 1 |  |
| `Meadow` | 1 | 2 |  |
| `Beehive` | 2 | 3 |  |
| `Marsh` | 21 | 4 |  |
| `Embankment` | 22 | 5 |  |

### IndustrializationType

Group Economy, dataset id 1874.

Dataset describing the type of buff that should be applied to targets

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Powerplant` | 0 | 0 |  |

### MotorizableType

Group Economy, dataset id 1883.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 2 | 0 |  |
| `Tractor` | 0 | 1 |  |
| `Silo` | 1 | 2 |  |

### NeedAttributeType

Group Economy, dataset id 2100. **Fixed by the engine: cannot grow by data.**

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Population` | 0 | 0 |  |
| `Money` | 2 | 1 |  |
| `Happiness` | 3 | 2 |  |
| `Health` | 7 | 3 |  |
| `FireSafety` | 8 | 4 |  |
| `Belief` | 5 | 5 |  |
| `Knowledge` | 4 | 6 |  |
| `Prestige` | 6 | 7 |  |

### NeedCategoryType

Group Economy, dataset id 2104.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Public` | 0 | 0 |  |
| `Food` | 1 | 1 |  |
| `Fashion` | 2 | 2 |  |
| `Household` | 3 | 3 |  |
| `Wonders` | 4 | 4 |  |
| `Culture` | 5 | 5 |  |

### RecipeBuildingType

Group Economy, dataset id 1957.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Multifactory` | 0 | 0 |  |
| `Restaurant` | 1 | 1 |  |
| `Mall` | 2 | 2 |  |

### StorageLevel

Group Economy, dataset id 436.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Meta` | 0 | 0 |  |
| `Area` | 1 | 1 |  |
| `Building` | 2 | 2 |  |

### StorageType

Group Economy, dataset id 437.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Kontor` | 0 | 0 |  |
| `Warehouse` | 2 | 1 |  |
| `Depot` | 3 | 2 |  |
| `Villa` | 6 | 3 |  |


## Notifications

### NotificationArchiveCategory

Group Notifications, dataset id 441.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `General` | 0 | 0 |  |
| `Warning` | 1 | 1 |  |
| `Character` | 8 | 2 |  |

### NotificationCallbackType

Group Notifications, dataset id 438.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Corporation` | 2 | 1 |  |
| `Construction` | 3 | 2 |  |

### NotificationConnectedFeature

Group Notifications, dataset id 2537.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Generic` | 7 | 0 |  |
| `Tech` | 0 | 1 |  |
| `Religion` | 1 | 2 |  |
| `Military` | 2 | 3 |  |
| `Diplomacy` | 3 | 4 |  |
| `Fire` | 4 | 5 |  |
| `Riot` | 5 | 6 |  |
| `Illness` | 6 | 7 |  |
| `VolcanoEmbellished` | 8 | 8 | not exported in main;cdlc01 |

### NotificationDiplomacyConversationType

Group Notifications, dataset id 2499.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Dialogue` | 0 | 0 |  |
| `Interjection` | 1 | 1 |  |

### NotificationDurationSetting

Group Notifications, dataset id 2406.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Short` | 0 | 0 |  |
| `Standard` | 1 | 1 |  |
| `Long` | 2 | 2 |  |

### NotificationGroup

Group Notifications, dataset id 1673.

Group of notification that resemble the same kind of notifcation. Used to group         together notifications

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 2 | 0 |  |
| `IncidentFire` | 1 | 1 |  |
| `IncidentRiot` | 7 | 2 |  |
| `IncidentIllness` | 8 | 3 |  |
| `Visitors` | 9 | 4 |  |
| `PlayerClick` | 10 | 5 |  |
| `PaMSyGossip` | 13 | 6 |  |
| `IncidentTremor` | 14 | 7 |  |

### NotificationTone

Group Notifications, dataset id 2359.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Neutral` | 0 | 0 |  |
| `Positive` | 2 | 1 |  |
| `Celebration` | 3 | 2 |  |
| `Negative` | 1 | 3 |  |
| `Critical` | 4 | 4 |  |

### NotificationTopic

Group Notifications, dataset id 2360.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `PleaseSelectTopic` | 0 | 0 |  |
| `Incidents` | 1 | 1 |  |
| `Quests` | 2 | 2 |  |
| `TradeRoutes` | 3 | 3 |  |
| `ShipConstruction` | 4 | 4 |  |
| `Tech` | 5 | 5 |  |
| `Diplomacy` | 6 | 6 |  |
| `Military` | 7 | 7 |  |
| `Trade` | 8 | 8 |  |
| `Progress` | 9 | 9 |  |
| `Holidays` | 10 | 10 |  |
| `Monuments` | 11 | 11 |  |
| `IslandTakeover` | 12 | 12 |  |
| `Contracts` | 13 | 13 |  |
| `MetaProgression` | 14 | 14 |  |
| `Workforce` | 15 | 15 |  |
| `OnlineGame` | 16 | 16 |  |
| `Screenshot` | 17 | 17 |  |
| `Achievements` | 18 | 18 |  |
| `Religion` | 19 | 19 |  |
| `TroopRecruitment` | 20 | 20 |  |
| `SaveGame` | 21 | 21 |  |
| `Playtime` | 22 | 22 |  |
| `UnitArrival` | 23 | 23 |  |
| `Economy` | 24 | 24 |  |
| `PaMSy` | 25 | 25 |  |
| `Volcano` | 26 | 26 | not exported in main;cdlc01 |
| `Note` | 27 | 27 |  |
| `HippodromeRaces` | 28 | 28 |  |
| `HippodromeBetting` | 29 | 29 |  |
| `ArrivingVisitors` | 30 | 30 |  |
| `DisabledMythicItems` | 31 | 31 |  |
| `EgyptSeasons` | 32 | 32 |  |

### NotificationType

Group Notifications, dataset id 440.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Character` | 0 | 0 |  |
| `Main` | 1 | 1 |  |
| `Side` | 2 | 2 |  |
| `OnScreenText` | 4 | 3 |  |
| `Campaign` | 5 | 4 |  |
| `Audio` | 8 | 5 |  |
| `Major` | 10 | 6 |  |

### UIScenesEnterableByGovernorRequests

Group Notifications, dataset id 2422.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Romanization` | 0 | 0 |  |


## ConstructionAI

### AIAvenueEndsOrientation

Group ConstructionAI, dataset id 2651.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `TowardsInner` | 3 | 0 |  |
| `TowardsOuter` | 0 | 1 |  |
| `TowardsSameSide` | 1 | 2 |  |
| `Random` | 2 | 3 |  |

### AIAvenueMiddleOrientation

Group ConstructionAI, dataset id 2652.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SameSide` | 0 | 0 |  |
| `Random` | 1 | 1 |  |
| `Random_0_180` | 2 | 2 |  |

### AIAvenueOrnamentalRotationDeprecated

Group ConstructionAI, dataset id 1796.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Random` | 0 | 0 |  |
| `_0_Or_180` | 1 | 1 |  |
| `_90_Or_270` | 2 | 2 |  |
| `_0` | 3 | 3 |  |
| `_90` | 4 | 4 |  |
| `_180` | 5 | 5 |  |
| `_270` | 6 | 6 |  |

### AIBlockLayoutTypes

Group ConstructionAI, dataset id 1695.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `City` | 0 | 0 |  |
| `Production` | 1 | 1 |  |
| `Misc` | 3 | 2 |  |

### AIBudgets

Group ConstructionAI, dataset id 1717.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Construction` | 0 | 0 |  |
| `Military` | 1 | 1 |  |
| `Shares` | 3 | 2 |  |

### AIBuildableTypes

Group ConstructionAI, dataset id 1777.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `CoastPoints` | 0 | 0 |  |
| `FromGrid` | 1 | 1 |  |

### AICityBlockTypes

Group ConstructionAI, dataset id 1674.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SingleRow` | 5 | 0 |  |
| `DoubleRow` | 0 | 1 |  |
| `DoubleRowAvenue` | 10 | 2 |  |
| `ShapeO` | 3 | 3 |  |
| `ShapeH` | 4 | 4 |  |
| `ShapeU` | 8 | 5 |  |
| `ShapeL` | 11 | 6 |  |
| `StreetsInCorners` | 7 | 7 |  |
| `SquarePublic` | 9 | 8 |  |
| `INTERNAL_PureOrnamental` | 1 | 9 |  |
| `INTERNAL_Fallback` | 6 | 10 |  |

### AICityWallsShape

Group ConstructionAI, dataset id 2501.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Octagon` | 0 | 0 |  |
| `Hexagon` | 1 | 1 |  |
| `Rect` | 2 | 2 |  |
| `IrregularPolygon` | 3 | 3 |  |

### AIIslandPriority

Group ConstructionAI, dataset id 2481.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Main` | 2 | 0 |  |
| `Secondary` | 3 | 1 |  |

### AIMaterialReservationBudget

Group ConstructionAI, dataset id 2614.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Monument` | 0 | 0 |  |
| `WallAndTower` | 1 | 1 |  |
| `AqueductAndCanal` | 2 | 2 |  |
| `SettlementCost` | 3 | 3 |  |

### AIOrnamentalArea

Group ConstructionAI, dataset id 340.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Production` | 0 | 0 |  |
| `City` | 1 | 1 |  |
| `RailroadHiding` | 6 | 2 |  |

### AISessionRole

Group ConstructionAI, dataset id 1855.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Main` | 0 | 0 | Exists exactly once, is the main session of the AI |
| `MainForRegion` | 2 | 1 | Exists once for every region (might be the same as a Main session) |
| `Other` | 1 | 2 | All Sessions which are not the Main session OR Main for region session |

### AISettlePreventTypes

Group ConstructionAI, dataset id 2604.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `OnlyPreventFirstSettle` | 0 | 0 |  |
| `PreventSettleDuringCampaignActs` | 1 | 1 |  |
| `ContinentalIslandDifficultyOption` | 2 | 2 |  |

### AITakeoverStrategy

Group ConstructionAI, dataset id 2538.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `StayVassalized` | 0 | 0 | Will stay vassalized forever |
| `DiscardAndWipe` | 1 | 1 | Kontor will be deleted and island will be free again |
| `ClaimAndWipe` | 2 | 2 | AI Will keep the kontor but nothing else |
| `ClaimAndAssimilate` | 3 | 3 | AI will keep the kontor and the buildings, but slowly delete the buildings with time |

### AITowerCategory

Group ConstructionAI, dataset id 2520.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `BehindCityRing` | 0 | 0 |  |
| `BehindAdditionalSeparationWalls` | 1 | 1 |  |
| `AtHarborsWithoutWalls` | 2 | 2 |  |
| `Random` | 3 | 3 |  |

### AITradeProductionBalancing

Group ConstructionAI, dataset id 2653.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ByProducerAmount` | 0 | 0 |  |
| `ByDelta` | 1 | 1 |  |

### AIUnitPurpose

Group ConstructionAI, dataset id 1693.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `TradeRoute` | 1 | 0 |  |
| `SettleMission` | 3 | 1 |  |
| `ActiveTrade` | 4 | 2 |  |
| `MilitaryWater` | 0 | 3 |  |
| `Transit` | 6 | 4 |  |
| `New` | 5 | 5 |  |
| `Idle` | 2 | 6 |  |
| `Repair` | 9 | 7 |  |
| `GoodTransfer` | 10 | 8 |  |
| `MilitaryLand` | 13 | 9 |  |
| `SectorProject` | 14 | 10 |  |

### ConstructionOrientation

Group ConstructionAI, dataset id 2521.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Any` | 0 | 0 |  |
| `Diagonal` | 1 | 1 |  |
| `AxisAligned` | 2 | 2 |  |

### RomanizationDirection

Group ConstructionAI, dataset id 2384.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `RomanOnly` | 0 | 0 |  |
| `RomanFirst` | 1 | 1 |  |
| `RegionalFirst` | 2 | 2 |  |
| `RegionalOnly` | 3 | 3 |  |


## Ratings

### AIFreeformInnerRatioType

Group Ratings, dataset id 1893.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Blocked` | 0 | 0 |  |
| `Unused` | 1 | 1 |  |

### AIPlacementScoreTypes

Group Ratings, dataset id 1665.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `CulturalCompound` | 0 | 0 |  |
| `CulturalModule` | 1 | 1 |  |
| `CityResidence` | 2 | 2 |  |
| `CityResidenceUpgrade` | 39 | 3 |  |
| `CityResidenceMove` | 40 | 4 |  |
| `CityPublic` | 3 | 5 |  |
| `HarborCoastal` | 5 | 6 |  |
| `HarborDefenseCoastal` | 6 | 7 |  |
| `HarborWater` | 7 | 8 |  |
| `HarborDefenseWater` | 8 | 9 |  |
| `ProductionFarmCompound` | 10 | 10 |  |
| `ProductionFarmModule` | 11 | 11 |  |
| `ProductionFarmFreeform` | 16 | 12 |  |
| `ProductionSimple` | 12 | 13 |  |
| `ProductionFreeAreaProductivity` | 17 | 14 |  |
| `ProductionSimpleWithinFreeAreaProductivityBlock` | 18 | 15 |  |
| `BlockProductionFreeformFarm` | 14 | 16 |  |
| `BlockProductionFreeAreaProductivity` | 49 | 17 |  |
| `BlockProductionDefault` | 24 | 18 |  |
| `BlockProductionFNC` | 55 | 19 |  |
| `BlockCityFirstResidence` | 53 | 20 |  |
| `BlockCityResidence` | 20 | 21 |  |
| `BlockCityPublic` | 21 | 22 |  |
| `BlockCityPublicNeedCistern` | 50 | 23 |  |
| `BlockCityVilla` | 28 | 24 |  |
| `BlockCityScholars` | 41 | 25 |  |
| `BlockCultural` | 23 | 26 |  |
| `BlockWarehouse` | 26 | 27 |  |
| `BlockMiscBaracks` | 37 | 28 |  |
| `DistrictProductionLure` | 29 | 29 |  |
| `DistrictCityCenter` | 51 | 30 |  |
| `DistrictColloseumRect` | 52 | 31 |  |
| `DistrictEncampment` | 54 | 32 |  |

### AIRatingDistanceMetric

Group Ratings, dataset id 1778.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default_StaticAbsoluteValue` | 0 | 0 |  |

### AIRatingDistanceTargets

Group Ratings, dataset id 1662.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `CityCenter` | 0 | 0 |  |
| `Kontor` | 1 | 1 |  |
| `ReferencePos` | 2 | 2 | The feature where this rating is used may provide a reference position which             is accessible by this option |
| `Coast` | 3 | 3 | Only available for harbor buildings, only the coast of one specific harbor is checked |
| `SeaCoarse` | 14 | 4 | Coarse air distance to the next Statically Blocked Sea |
| `StaticBlocker_Coarse` | 4 | 5 |  |
| `Warehouse` | 5 | 6 |  |
| `City` | 6 | 7 |  |
| `ProductionLure` | 7 | 8 |  |
| `HarborDefense` | 8 | 9 | The closest harbor defense tower |
| `UpgradeCenter` | 12 | 10 |  |
| `CityRingWallCenter` | 15 | 11 |  |

### AIRatingOverlapType

Group Ratings, dataset id 2490.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MonumentRect` | 0 | 0 |  |
| `CityRingWallDefendedArea` | 2 | 1 |  |

### AIRatingStateCategories

Group Ratings, dataset id 1661.

These categories combine certain FineGridStates

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Streets` | 0 | 0 |  |
| `Railway` | 8 | 1 |  |
| `Pipe` | 9 | 2 |  |
| `Buildings` | 1 | 3 |  |
| `Preview` | 2 | 4 |  |
| `StaticBlockedLand` | 3 | 5 |  |
| `Quay` | 4 | 6 |  |
| `Shippath` | 5 | 7 |  |
| `Basin` | 6 | 8 |  |
| `UnusedWithinBlock` | 7 | 9 |  |

### AIRatingSubRects

Group Ratings, dataset id 1664.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Shippath` | 0 | 0 |  |
| `Basin` | 1 | 1 |  |
| `CompoundMain` | 2 | 2 | The main building rect of a compound (e.g. a farm or a cultural building) |
| `CompoundModules` | 3 | 3 | The rects of all modules belonging to the compound (e.g. farm fields or             cultural modules) |
| `This` | 4 | 4 | uses the given Rating function on the same data which the current rating is             operating on. |
| `AdditionalStreet` | 8 | 5 |  |

### AIRatingWithinRangeType

Group Ratings, dataset id 2474.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Cistern` | 0 | 0 |  |


## DayNight

### DaytimePeriod

Group DayNight, dataset id 1834.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Sunrise` | 2 | 0 |  |
| `Day` | 0 | 1 |  |
| `Sunset` | 3 | 2 |  |
| `Night` | 1 | 3 |  |

### DaytimePresets

Group DayNight, dataset id 1841.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Dawn` | 0 | 0 |  |
| `Day` | 1 | 1 |  |
| `Dusk` | 2 | 2 |  |
| `Night` | 3 | 3 |  |

### DaytimeSetting

Group DayNight, dataset id 1831.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Manual` | 5 | 0 |  |
| `Auto_Advance` | 0 | 1 |  |
| `Real_Sync` | 6 | 2 |  |

### FeedbackUnitNightBehavior

Group DayNight, dataset id 1833.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 1 | 0 | default means show at day and if shown is depending on the building night             behavior |
| `OnlyShowAtNight` | 0 | 1 |  |
| `OnlyShowAtDay` | 3 | 2 |  |
| `AlwaysShow` | 2 | 3 |  |

### LocalFeedbackNightBehavior

Group DayNight, dataset id 1832.

Defines how the local feedback should behave at night. Note that this might be         overriden for single units.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `HideAll` | 0 | 0 | At night all local feedback will be hidden |
| `HideRand` | 2 | 1 | The local feedback is randomly reduced by night |
| `HideNone` | 1 | 2 | The local feedback stays the same at night |


## Fertilizer

### FertilizerType

Group Fertilizer, dataset id 1837.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Water` | 0 | 0 |  |
| `Marsh` | 1 | 1 |  |

### IrrigationLevel

Group Fertilizer, dataset id 1838.

The different states of irrgation on a tile (used for regional irrigation system)

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoWater` | 1 | 0 |  |
| `LowWater` | 0 | 1 |  |
| `MediumWater` | 2 | 2 |  |
| `HighWater` | 3 | 3 |  |
| `FullWater` | 4 | 4 |  |

### IrrigationRequirement

Group Fertilizer, dataset id 2666.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 2 | 0 |  |
| `Farmland` | 0 | 1 | static irrigation or watered land |
| `Dry` | 3 | 2 |  |
| `BoostedByFarmland` | 5 | 3 |  |

### IrrigationTileType

Group Fertilizer, dataset id 1840.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default_None` | 5 | 0 |  |
| `Egypt_Embankment` | 0 | 1 |  |
| `Source_Building_Small` | 1 | 2 |  |
| `Source_Building_Medium` | 8 | 3 |  |
| `Source_Building_Large` | 9 | 4 |  |
| `Source_Editor_Handpainted` | 10 | 5 |  |
| `Source_Editor_Handpainted_Negative` | 11 | 6 |  |
| `Source_Condition1` | 6 | 7 |  |
| `Source_Condition2` | 7 | 8 |  |
| `Source_Condition3` | 12 | 9 |  |
| `Source_Static` | 15 | 10 |  |
| `Source_Canal` | 13 | 11 |  |

### WaterSpreadRule

Group Fertilizer, dataset id 1839.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MaxAbsDist` | 2 | 0 |  |
| `EulerDist` | 1 | 1 |  |
| `ManhattanDist` | 0 | 2 |  |


## PhoenixGenerated

### AqueductConsumptionType

Group PhoenixGenerated, dataset id 2264.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Optional` | 1 | 1 |  |
| `Mandatory` | 2 | 2 |  |

### CampaignBanner

Group PhoenixGenerated, dataset id 2496.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Generic` | 0 | 0 |  |
| `Chapter01` | 1 | 1 |  |
| `Chapter02` | 2 | 2 |  |
| `Chapter03` | 3 | 3 |  |
| `Chapter04` | 4 | 4 |  |
| `Chapter05` | 5 | 5 |  |
| `Chapter06` | 6 | 6 |  |
| `Chapter07` | 7 | 7 |  |
| `Chapter08` | 8 | 8 |  |
| `Chapter09` | 9 | 9 |  |
| `LastBanner` | 10 | 10 |  |

### CityStatusSize

Group PhoenixGenerated, dataset id 2275.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `small` | 0 | 0 |  |
| `med` | 1 | 1 |  |
| `large` | 2 | 2 |  |

### DeityColors

Group PhoenixGenerated, dataset id 2424.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Teal` | 0 | 0 |  |
| `PastelGreen` | 1 | 1 |  |
| `Yellow` | 2 | 2 |  |
| `Orange` | 3 | 3 |  |
| `Red` | 4 | 4 |  |
| `Blue` | 5 | 5 |  |
| `Purple` | 6 | 6 |  |
| `Lime` | 7 | 7 |  |
| `Cyan` | 8 | 8 |  |
| `LightGray` | 9 | 9 |  |

### GamepadAction

Group PhoenixGenerated, dataset id 1966.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Blocked` | 856 | 0 |  |
| `ChangeTabLeft` | 0 | 1 |  |
| `ChangeTabRight` | 1 | 2 |  |
| `ChangeTabUp` | 1259 | 3 |  |
| `ChangeTabDown` | 1260 | 4 |  |
| `ChangeSubtabLeft` | 2 | 5 |  |
| `ChangeSubtabRight` | 3 | 6 |  |
| `ChangeTabLeftAlt` | 174 | 7 |  |
| `ChangeTabRightAlt` | 175 | 8 |  |
| `ChangeTabLeftOnRelease` | 1386 | 9 |  |
| `ChangeTabRightOnRelease` | 1387 | 10 |  |
| `SliderLeft` | 1136 | 11 |  |
| `SliderRight` | 1137 | 12 |  |
| `ComboBoxToggle` | 44 | 13 |  |
| `ButtonPress` | 1053 | 14 |  |
| `ButtonRelease` | 1054 | 15 |  |
| `PushFocus` | 118 | 16 |  |
| `PullFocus` | 119 | 17 |  |
| `CloseCancel` | 12 | 18 |  |
| `AnyKey` | 57 | 19 |  |
| `ScrollLeft` | 45 | 20 |  |
| `ScrollRight` | 46 | 21 |  |
| `ScrollUp` | 47 | 22 |  |
| `ScrollDown` | 48 | 23 |  |
| `ScrollVertical` | 1347 | 24 |  |
| `FocusMoveToTop` | 1223 | 25 |  |
| `FocusMoveToTopRight` | 1224 | 26 |  |
| `FocusMoveToRight` | 1225 | 27 |  |
| `FocusMoveToBottomRight` | 1226 | 28 |  |
| `FocusMoveToBottom` | 1227 | 29 |  |
| `FocusMoveToBottomLeft` | 1228 | 30 |  |
| `FocusMoveToLeft` | 1229 | 31 |  |
| `FocusMoveToTopLeft` | 1230 | 32 |  |
| `BuildModePrimaryActionPress` | 725 | 33 |  |
| `BuildModePrimaryActionRelease` | 726 | 34 |  |
| `BuildModeSecondaryActionPress` | 727 | 35 |  |
| `BuildModeSecondaryActionRelease` | 728 | 36 |  |
| `BuildModeRotateActionPress` | 729 | 37 |  |
| `BuildModeRotateActionRelease` | 730 | 38 |  |
| `ToggleBuildToolMode` | 613 | 39 |  |
| `TargetManagerPrimaryActionPress` | 731 | 40 |  |
| `TargetManagerPrimaryActionRelease` | 732 | 41 |  |
| `TargetManagerSecondaryActionPress` | 733 | 42 |  |
| `TargetManagerSecondaryActionRelease` | 734 | 43 |  |
| `TargetManagerModifier` | 910 | 44 |  |
| `TargetManagerClearSelection` | 171 | 45 |  |
| `TargetManagerToggleNotification` | 173 | 46 |  |
| `ConstructionMenuAccessMenu` | 1146 | 47 |  |
| `ConstructionMenuToggleBlueprintMode` | 615 | 48 |  |
| `ConstructionMenuToggleDiagonalBuild` | 1175 | 49 |  |
| `ConstructionMenuToggleUpgradeTool` | 1337 | 50 |  |
| `ConstructionMenuTogglePolygonBrush` | 1345 | 51 |  |
| `ConstructionMenuToggleMeshGraphPath` | 1411 | 52 |  |
| `ConstructionMenuToggleFarmFields` | 1421 | 53 |  |
| `ConstructionRadialChangeContent` | 687 | 54 |  |
| `ConstructionRadialCategorySorting` | 111 | 55 |  |
| `ConstructionRadialBuildingPlace` | 112 | 56 |  |
| `ConstructionRadialBuildingCancel` | 113 | 57 |  |
| `ConstructionRadialBuildingRotate` | 641 | 58 |  |
| `ConstructionRadialSlideNext` | 1250 | 59 |  |
| `ConstructionRadialSlidePrevious` | 1251 | 60 |  |
| `ConstructionRadialPreviewScroll` | 1258 | 61 |  |
| `ConstructionRadialJumpToUnit` | 1277 | 62 |  |
| `ConstructionRadialToggleUnitSelection` | 1278 | 63 |  |
| `ConstructionRadialSelectUnit` | 1315 | 64 |  |
| `ConstructionRadialFavoriteSelect` | 1376 | 65 |  |
| `ConstructionRadialFavoriteJumpTo` | 1377 | 66 |  |
| `ConstructionRadialFavoriteToggle` | 1382 | 67 |  |
| `ConstructionRadialFavoriteReplace` | 1381 | 68 |  |
| `ConstructionRadialFavoriteRemove` | 1378 | 69 |  |
| `ConstructionRadialFavoriteReorder` | 1379 | 70 |  |
| `ConstructionMenuRadialOpenBuildSettings` | 1344 | 71 |  |
| `ConstructionMenuRadialToggleAutoBattle` | 1365 | 72 |  |
| `ConstructionRadialDemolishFoundation` | 1412 | 73 |  |
| `CameraReset` | 139 | 74 |  |
| `CameraFastMove` | 104 | 75 |  |
| `CameraPitch` | 140 | 76 |  |
| `CameraNavigateToKontorOrNextOfSelection` | 147 | 77 |  |
| `DiplomacyParticipantToSelect` | 1168 | 78 |  |
| `DiplomacyRequestFocusInfoPanel` | 1231 | 79 |  |
| `DiplomacyRequestFocusOverview` | 1232 | 80 |  |
| `DiplomacyOpenReputationOverview` | 1244 | 81 |  |
| `MinimapEditGameSpeed` | 1142 | 82 |  |
| `MinimapIncreaseGameSpeed` | 1143 | 83 |  |
| `MinimapDecreaseGameSpeed` | 1144 | 84 |  |
| `MinimapRequestFocus` | 1257 | 85 |  |
| `MinimapChangeZoomLevel` | 1369 | 86 |  |
| `MinimapResetPanning` | 1370 | 87 |  |
| `FocusObjectMenu` | 36 | 88 |  |
| `TradeChangeAmount` | 136 | 89 |  |
| `TradeThrowOverboard` | 137 | 90 |  |
| `TradeDeleteGood` | 609 | 91 |  |
| `TradeResetTrade` | 1359 | 92 |  |
| `TradeLoadGood` | 1290 | 93 |  |
| `TradeRevertSlotAction` | 1367 | 94 |  |
| `QuickNavigationOpenState` | 169 | 95 |  |
| `QuickNavigationLeaveState` | 90 | 96 |  |
| `QuickNavigationShowPreviousSession` | 93 | 97 |  |
| `QuickNavigationShowNextSession` | 94 | 98 |  |
| `QuickNavigationTeleport` | 167 | 99 |  |
| `QuickNavigationZoomToWorldmap` | 969 | 100 |  |
| `QuickNavigationShowFilterPanel` | 1040 | 101 |  |
| `QuickNavigationHideFilterPanel` | 1041 | 102 |  |
| `QuickNavigationShowIslandPanel` | 1050 | 103 |  |
| `QuickNavigationFocusIslandPanel` | 1052 | 104 |  |
| `DebugToggleCheatOverlay` | 960 | 105 |  |
| `DebugToggleCheatOverlayAlternative` | 961 | 106 |  |
| `DebugCheatOverlayFavouritesToggle` | 106 | 107 |  |
| `DebugToggleHideUI` | 962 | 108 |  |
| `DebugToggleHideUIAlternative` | 963 | 109 |  |
| `StrategicMapOpenFilters` | 141 | 110 |  |
| `StrategicMapClearAllFilters` | 142 | 111 |  |
| `StrategicMapResetZoom` | 644 | 112 |  |
| `StrategicMapShowPreviousSession` | 719 | 113 |  |
| `StrategicMapShowNextSession` | 720 | 114 |  |
| `StrategicMapPan` | 1328 | 115 |  |
| `StrategicMapRotate` | 1329 | 116 |  |
| `LoadingPrevTip` | 167 | 117 |  |
| `LoadingNextTip` | 168 | 118 |  |
| `LoadingStart` | 169 | 119 |  |
| `ObjectMenuItemSocketing` | 738 | 120 |  |
| `ObjectMenuItemUnsocketing` | 739 | 121 |  |
| `ObjectMenuItemActivating` | 740 | 122 |  |
| `ObjectMenuIncreaseSliderValue` | 745 | 123 |  |
| `ObjectMenuDecreaseSliderValue` | 746 | 124 |  |
| `ObjectMenuOpenStatistics` | 741 | 125 |  |
| `ObjectMenuOpenKeyboard` | 999 | 126 |  |
| `ObjectMenuToggleBuffPopup` | 1131 | 127 |  |
| `FocusTradeRouteMenu` | 646 | 128 |  |
| `TradeRouteChangeStationOrder` | 145 | 129 |  |
| `TradeRouteOpenStationOptions` | 144 | 130 |  |
| `TradeRouteLoadGood` | 947 | 131 |  |
| `TradeRouteUnloadGood` | 948 | 132 |  |
| `TradeRouteEditGood` | 949 | 133 |  |
| `TradeRouteRemoveGood` | 205 | 134 |  |
| `TradeRoutesAddShip` | 956 | 135 |  |
| `TradeRouteRemoveShip` | 185 | 136 |  |
| `TradeRouteReplaceShip` | 950 | 137 |  |
| `TradeRoutePauseShip` | 186 | 138 |  |
| `TradeRouteDiscardCargo` | 187 | 139 |  |
| `TradeRouteToggleShipDetails` | 199 | 140 |  |
| `TradeRouteDeleteStation` | 143 | 141 |  |
| `TradeRouteLoadToAllSlots` | 717 | 142 |  |
| `TradeRouteUnloadToAllSlots` | 955 | 143 |  |
| `TradeRouteFocusStrategicMap` | 895 | 144 |  |
| `TradeRouteLeaveMoveStationModePrimary` | 1326 | 145 |  |
| `TradeRoutesLeaveMoveStationModeSecondary` | 1327 | 146 |  |
| `SystemPopupAccept` | 188 | 147 |  |
| `SystemPopupAcceptHold` | 912 | 148 |  |
| `SystemPopupAcceptAlt` | 913 | 149 |  |
| `SystemPopupAcceptAltHold` | 914 | 150 |  |
| `SystemPopupDecline` | 189 | 151 |  |
| `SystemPopupDeclineHold` | 926 | 152 |  |
| `SystemPopupRetry` | 933 | 153 |  |
| `MonumentTogglePhase` | 174 | 154 |  |
| `MonumentEventShowDetails` | 661 | 155 |  |
| `MonumentEventCancelExhibition` | 664 | 156 |  |
| `MonumentEventCollectReward` | 663 | 157 |  |
| `MonumentEventStartGame` | 1324 | 158 |  |
| `EnterShipSelectionBrushMode` | 117 | 159 |  |
| `FocusMapFromTradeRouteOverview` | 127 | 160 |  |
| `FocusTradeRouteOverviewFromMap` | 128 | 161 |  |
| `Quicksave` | 149 | 162 |  |
| `HoldAtoDelete` | 151 | 163 |  |
| `JumpToQuestLocation` | 164 | 164 |  |
| `StatisticsAddOrRemoveIslandSelection` | 1249 | 165 |  |
| `StatisticsSwitchBreakdownPages` | 1276 | 166 |  |
| `ShipyardOMSetRallyPoint` | 711 | 167 |  |
| `ShipyardOMRemoveFromQueue` | 712 | 168 |  |
| `ShipyardOMOpenModules` | 1139 | 169 |  |
| `PrestigeToggleCollection` | 1404 | 170 |  |
| `PauseMenuOpenFirstPartyProfile` | 1002 | 171 |  |
| `PauseMenuToggleGamepadPreview` | 1170 | 172 |  |
| `TogglePauseMenu` | 656 | 173 |  |
| `TradeRouteOverviewResetFilter` | 965 | 174 |  |
| `TradeRouteRenameGroup` | 1383 | 175 |  |
| `RouteOverviewRename` | 713 | 176 |  |
| `RouteOverviewMoveToGroup` | 714 | 177 |  |
| `RouteOverviewDelete` | 715 | 178 |  |
| `QuickSelectNewIslandHarbourBlueprint` | 892 | 179 |  |
| `VideoSkipCutscene` | 851 | 180 |  |
| `OpenStaticHelp` | 864 | 181 |  |
| `OpenInfocorner` | 1289 | 182 |  |
| `ResidentViewLeaveView` | 897 | 183 |  |
| `ResidentViewInteract` | 898 | 184 |  |
| `ResidentViewStopInteraction` | 899 | 185 |  |
| `ResidentViewSwitchCharacter` | 1371 | 186 |  |
| `ResidentViewRun` | 901 | 187 |  |
| `ResidentViewJump` | 902 | 188 |  |
| `ResidentViewRocketJump` | 903 | 189 |  |
| `ResidentViewFeedbackKill` | 922 | 190 |  |
| `ResidentViewFeedbackFollow` | 923 | 191 |  |
| `ResidentViewFeedbackPray` | 904 | 192 |  |
| `ResidentViewFeedbackChaseAway` | 924 | 193 |  |
| `ResidentViewSwitchCharacterMode` | 1375 | 194 |  |
| `ResidentViewDance` | 1373 | 195 |  |
| `ResidentViewToggleQuests` | 1374 | 196 |  |
| `ToggleCameraModifier` | 911 | 197 |  |
| `CrossSaveUpload` | 944 | 198 |  |
| `CrossSaveDownload` | 945 | 199 |  |
| `ConnectNotificationOpenOverlay` | 946 | 200 |  |
| `MPNotificationOnlineMode` | 995 | 201 |  |
| `DesyncRecover` | 996 | 202 |  |
| `DesyncShowLog` | 997 | 203 |  |
| `DesyncBackToTitle` | 998 | 204 |  |
| `TechTreeStartTech` | 1035 | 205 |  |
| `TechTreeStopTech` | 1036 | 206 |  |
| `TechTreeToggleInformation` | 1037 | 207 |  |
| `TechTreeFocusSlot` | 1056 | 208 |  |
| `TechTreeOpenQueue` | 1057 | 209 |  |
| `TechTreeFocusKnowlegde` | 1058 | 210 |  |
| `TechTreeToggleQueueSortMode` | 1066 | 211 |  |
| `TechTreeMoveTechToQueueStart` | 1067 | 212 |  |
| `OMLighthouseAbortContract` | 1038 | 213 |  |
| `OMResidenceCollapseCategory` | 1064 | 214 |  |
| `ReligionShowEffectDetails` | 1051 | 215 |  |
| `ShipModulesAddModule` | 1096 | 216 |  |
| `ShipModulesRemoveModule` | 1097 | 217 |  |
| `ShipModulesCollapseStatistics` | 1098 | 218 |  |
| `ShipModulesRotateShip` | 1132 | 219 |  |
| `ShipModulesResetConfig` | 1317 | 220 |  |
| `ShipModulesSaveChanges` | 1318 | 221 |  |
| `HUDArchivesRequestFocus` | 1141 | 222 |  |
| `HUDGovernorsBarJumoToIncident` | 1165 | 223 |  |
| `HUDGovernorsBarOpenDomain` | 1166 | 224 |  |
| `QuicktoolsToggleContext` | 1147 | 225 |  |
| `QuicktoolsEditSector` | 1148 | 226 |  |
| `QuicktoolsAccessMenu` | 1150 | 227 |  |
| `QuicktoolsCopyBuilding` | 1368 | 228 |  |
| `ContextmenuFirstEntry` | 1152 | 229 |  |
| `ContextmenuSecondEntry` | 1153 | 230 |  |
| `ContextmenuThirdEntry` | 1154 | 231 |  |
| `OptionsMenuResetSingleSetting` | 1155 | 232 |  |
| `OptionsMenuResetPage` | 1156 | 233 |  |
| `NotificationFocus` | 1161 | 234 |  |
| `NotificationJumpTo` | 1162 | 235 |  |
| `NotificationHideType` | 1163 | 236 |  |
| `NotificationMuteType` | 1164 | 237 |  |
| `ItemsClearItemSocket` | 1169 | 238 |  |
| `AssemblyTakeoverFocusMacroMap` | 1173 | 239 |  |
| `AssemblyTakeoverFocusIslandList` | 1174 | 240 |  |
| `QuestTrackQuest` | 1248 | 241 |  |
| `QuestToggleQuests` | 1241 | 242 |  |
| `QuestCancelContract` | 1242 | 243 |  |
| `QuestTrackerNewNotificationRequestFocus` | 1213 | 244 |  |
| `QuestTrackerTrackNewQuestNotification` | 1214 | 245 |  |
| `QuestTrackerUnfocus` | 1356 | 246 |  |
| `QuestTrackerClose` | 1361 | 247 |  |
| `QuestTrackerBack` | 1358 | 248 |  |
| `QuestTriggerVoiceLine` | 1330 | 249 |  |
| `QuestOpenImagePopup` | 1331 | 250 |  |
| `QuestBookJumpTo` | 1332 | 251 |  |
| `QuestToggleQtVisibility` | 1419 | 252 |  |
| `HUDNotificationsGovernorRequestsFocus` | 1178 | 253 |  |
| `HUDNotificationsGovernorRequestsDiscard` | 1179 | 254 |  |
| `OMCosmeticToolSelectPreviousAppearance` | 1180 | 255 |  |
| `OMCosmeticToolSelectNextAppearance` | 1181 | 256 |  |
| `OMCosmeticToolRotateCounterclockwise` | 1182 | 257 |  |
| `OMCosmeticToolRotateClockwise` | 1183 | 258 |  |
| `OMCosmeticToolSelectPreviousSkin` | 1184 | 259 |  |
| `OMCosmeticToolSelectNextSkin` | 1185 | 260 |  |
| `OMCosmeticToolCopySkin` | 1320 | 261 |  |
| `OMCosmeticToolPasteSkin` | 1321 | 262 |  |
| `LoadProfileLoadProfile` | 1204 | 263 |  |
| `LoadProfileDeleteProfile` | 1205 | 264 |  |
| `LoadProfileDetails` | 1207 | 265 |  |
| `LoadProfileSave` | 1208 | 266 |  |
| `LoadProfileLoadSave` | 1209 | 267 |  |
| `LoadProfileDeleteSave` | 1210 | 268 |  |
| `LoadProfileSaveOpenSetup` | 1355 | 269 |  |
| `LoadProfileToggleCrossSave` | 1211 | 270 |  |
| `LoadProfileToggleCloudSave` | 1212 | 271 |  |
| `DayNightSelectPreset` | 1366 | 272 |  |
| `DayNightSelectTime` | 1215 | 273 |  |
| `DayNightAcceptTime` | 1216 | 274 |  |
| `DayNightSetTimeDay` | 1217 | 275 |  |
| `DayNightSetTimeNight` | 1218 | 276 |  |
| `DayNightSetTimeDawn` | 1219 | 277 |  |
| `DayNightSetTimeDusk` | 1220 | 278 |  |
| `DayNightToggleCycle` | 1221 | 279 |  |
| `OMUnitShipSessionSwitchExpand` | 1222 | 280 |  |
| `OMUnitShipThrowOverboard` | 1240 | 281 |  |
| `OMUnitNextStance` | 1294 | 282 |  |
| `OMUnitPreviousStance` | 1295 | 283 |  |
| `OMUnitGroupSelectAllOfType` | 1360 | 284 |  |
| `ProfileCustomizationRandomize` | 1235 | 285 |  |
| `NarrrativeSequenceSkipTalkingHeads` | 1236 | 286 |  |
| `NarrativeSequenceAdvanceTalkingHeads` | 1237 | 287 |  |
| `FirstTimeUXStartGame` | 1238 | 288 |  |
| `FirstTimeUXEnterOptions` | 1239 | 289 |  |
| `InfoTipToggleLock` | 1243 | 290 |  |
| `ShopRedeemCode` | 1245 | 291 |  |
| `ShopOpenBuyOverlay` | 1246 | 292 |  |
| `EffectTrayExpandCollapse` | 1247 | 293 |  |
| `ExplainerPopupAdvance` | 1255 | 294 |  |
| `PhotoModeToggleMenu` | 1396 | 295 |  |
| `PhotoModeToggleGrid` | 1397 | 296 |  |
| `PhotoModeTakeScreenshot` | 1266 | 297 |  |
| `PhotoModeMoveVerticallyUp` | 1408 | 298 |  |
| `PhotoModeMoveVerticallyDown` | 1409 | 299 |  |
| `PhotoModeHideUI` | 1399 | 300 |  |
| `PhotoModeResetSetting` | 1402 | 301 |  |
| `DiplomacyToggleInfoPanel` | 1270 | 302 |  |
| `VariableGameSpeedFocusButton` | 1272 | 303 |  |
| `WarehouseOpenPassiveTrade` | 1279 | 304 |  |
| `GameSetupPageConfirm` | 1280 | 305 |  |
| `AdvancedDifficultiesResetAll` | 1285 | 306 |  |
| `AdvancedDifficultiesRandomizeSeed` | 1316 | 307 |  |
| `GameSetupDifficultySelectionEdit` | 1286 | 308 |  |
| `GameSetupDifficultySelectionReset` | 1287 | 309 |  |
| `GameSetupLobbyOpenFriendList` | 1297 | 310 |  |
| `GameSetupLobbyCancelInvite` | 1298 | 311 |  |
| `GameSetupLobbyAddGovernor` | 1310 | 312 |  |
| `GameSetupLobbyEditGovernor` | 1311 | 313 |  |
| `GameSetupLobbyRemoveGovernor` | 1302 | 314 |  |
| `GameSetupLobbyKick` | 1300 | 315 |  |
| `GameSetupLobbyReinivte` | 1301 | 316 |  |
| `GameSetupLobbyMoveToSlot` | 1303 | 317 |  |
| `GameSetupLobbyEditProfile` | 1304 | 318 |  |
| `GameSetupGovernorSelectionToggleInfoFocus` | 1363 | 319 |  |
| `FriendListInviteFriend` | 1305 | 320 |  |
| `FriendListCancelInvite` | 1306 | 321 |  |
| `OpenPlayerContextMenu` | 1307 | 322 |  |
| `CurentPlayerTagOpenInfo` | 1296 | 323 |  |
| `NewsFollowLink` | 1292 | 324 |  |
| `OMAqueductJumpTo` | 1309 | 325 |  |
| `GovernorSelectionPopupAccept` | 1314 | 326 |  |
| `NotificationShowOptions` | 1319 | 327 |  |
| `TradeRoutesCreateNewRoute` | 1322 | 328 |  |
| `TradeRoutesOpenFilterPopup` | 1323 | 329 |  |
| `PrestigeFocusDetails` | 1325 | 330 |  |
| `WorldMapReturnToLastSession` | 1333 | 331 |  |
| `AchievementsClaimSet` | 1334 | 332 |  |
| `QuestTrackerOpenQuestBook` | 1339 | 333 |  |
| `HUDArchivesReplay` | 1340 | 334 |  |
| `PreTitleSwitchLanguage` | 1343 | 335 |  |
| `HallOfFameClaimReward` | 1352 | 336 |  |
| `HallOfFamePreview` | 1354 | 337 |  |
| `TextInputClearField` | 1362 | 338 |  |
| `MPListToggleFocus` | 1388 | 339 |  |
| `HippodromeEventCompareAll` | 1393 | 340 |  |
| `HippodromeEventShowInfo` | 1410 | 341 |  |
| `StorageAppendSocket` | 1407 | 342 |  |
| `GoodsRemoveGoodSocket` | 1394 | 343 |  |
| `NoteDelete` | 1400 | 344 |  |
| `NoteAdd` | 1401 | 345 |  |
| `DiplomacyPortraitSelectionFocusRotation` | 1406 | 346 |  |
| `PhotoModeOpenConsoleShare` | 1413 | 347 |  |
| `StampsPopupDelete` | 1414 | 348 |  |
| `StampsPopupConfirm` | 1420 | 349 |  |
| `StampsOpenPopup` | 1416 | 350 |  |
| `StampsOpenPopupBuildMode` | 1417 | 351 |  |
| `OpenFeatureLink` | 1418 | 352 |  |
| `StatisticsSwitchItemListAndBreakdownFocus` | 1423 | 353 |  |

### GameSpeed

Group PhoenixGenerated, dataset id 2387.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Paused` | 0 | 0 |  |
| `HalfSpeed` | 1 | 1 |  |
| `Normal` | 2 | 2 |  |
| `Fast` | 3 | 3 |  |
| `Fastest` | 4 | 4 |  |

### GameSpeedState

Group PhoenixGenerated, dataset id 2386.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Paused` | 0 | 0 |  |
| `Normal` | 2 | 1 |  |
| `Fast` | 3 | 2 |  |
| `Fastest` | 4 | 3 |  |

### GlobalIncidentUiType

Group PhoenixGenerated, dataset id 2656.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `VolcanoPhase0` | 8 | 0 |  |
| `VolcanoPhase1` | 4 | 1 |  |
| `VolcanoPhase2` | 5 | 2 |  |
| `VolcanoPhase3` | 6 | 3 |  |
| `VolcanoPhase4` | 7 | 4 |  |
| `EgyptDrySeason` | 9 | 5 |  |
| `EgyptFloodSeason` | 10 | 6 |  |

### InfoTipDirection

Group PhoenixGenerated, dataset id 2269.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Right` | 6 | 0 |  |
| `Bottom` | 7 | 1 |  |
| `Left` | 8 | 2 |  |
| `Top` | 9 | 3 |  |
| `TopRight` | 5 | 4 |  |
| `TopLeft` | 3 | 5 |  |
| `BottomRight` | 0 | 6 |  |
| `BottomLeft` | 2 | 7 |  |
| `Center` | 10 | 8 |  |

### MajorNotificationType

Group PhoenixGenerated, dataset id 2686.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `VolcanoPhase0` | 1 | 1 |  |
| `VolcanoPhase1` | 2 | 2 |  |
| `VolcanoPhase2` | 3 | 3 |  |
| `VolcanoPhase3` | 4 | 4 |  |
| `VolcanoPhase4` | 5 | 5 |  |
| `HippodromeRaceStarted` | 6 | 6 |  |
| `HippodromeRaceWon` | 7 | 7 |  |
| `HippodromeRaceWonPlayer` | 8 | 8 |  |
| `TechNotification` | 9 | 9 |  |
| `SectorProjectIsFinished` | 10 | 10 |  |
| `EgyptDrySeason` | 11 | 11 |  |
| `EgyptFloodSeason` | 12 | 12 |  |

### MinimapMarkerType

Group PhoenixGenerated, dataset id 2385.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Villa` | 0 | 0 |  |
| `Kontor` | 1 | 1 |  |
| `MainQuest` | 7 | 2 |  |
| `SideQuest` | 8 | 3 |  |
| `TradeShip` | 3 | 4 |  |
| `MilitaryShip` | 4 | 5 |  |
| `MilitaryUnits` | 10 | 6 |  |
| `Lighthouse` | 9 | 7 |  |
| `DLC03VillageHippo` | 15 | 8 |  |
| `DLC03VillageCrocodile` | 16 | 9 |  |
| `DLC03VillageJackal` | 17 | 10 |  |
| `DLC03SectorProject` | 18 | 11 |  |

### OptionalNeedsStatus

Group PhoenixGenerated, dataset id 2352.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Positive` | 0 | 0 |  |
| `Neutral` | 1 | 1 |  |
| `Bad` | 2 | 2 |  |
| `VeryBad` | 4 | 3 |  |

### PassiveTradeState

Group PhoenixGenerated, dataset id 2334.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoOffer` | 5 | 0 |  |
| `Buy` | 0 | 1 |  |
| `Sell` | 1 | 2 |  |
| `BuyAndSell` | 2 | 3 |  |

### PhotoModeLogoPosition

Group PhoenixGenerated, dataset id 2694.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Off` | 8 | 0 |  |
| `TopLeft` | 0 | 1 |  |
| `TopRight` | 1 | 2 |  |
| `BottomRight` | 2 | 3 |  |
| `BottomLeft` | 3 | 4 |  |
| `TopCenter` | 4 | 5 |  |
| `BottomCenter` | 5 | 6 |  |
| `Center` | 6 | 7 |  |

### PortraitMood

Group PhoenixGenerated, dataset id 1701.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Neutral` | 5 | 0 |  |
| `Positive` | 9 | 1 |  |
| `Negative` | 4 | 2 |  |
| `Neutral2` | 6 | 3 |  |
| `Positive2` | 10 | 4 |  |
| `Negative2` | 8 | 5 |  |

### ProductivityWheelSpeed

Group PhoenixGenerated, dataset id 2342.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Paused` | 0 | 0 |  |
| `VerySlow` | 1 | 1 |  |
| `Slow` | 2 | 2 |  |
| `Normal` | 3 | 3 |  |
| `Fast` | 4 | 4 |  |
| `VeryFast` | 5 | 5 |  |

### QuestObjectiveStyle

Group PhoenixGenerated, dataset id 2602.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Objective` | 0 | 0 |  |
| `Title` | 1 | 1 |  |
| `GenericEntry` | 2 | 2 |  |
| `Italics` | 3 | 3 |  |

### QuestStyle

Group PhoenixGenerated, dataset id 2711.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `MainQuestBaseGame` | 1 | 1 |  |
| `MainQuestEgypt` | 2 | 2 |  |
| `SectorProjectPyramid` | 3 | 3 |  |
| `TimeLimitedChallenges` | 4 | 4 |  |

### QuestTrackerState

Group PhoenixGenerated, dataset id 2357.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `Expanded` | 1 | 1 |  |
| `Collapsed` | 2 | 2 |  |

### ResidenceRiskState

Group PhoenixGenerated, dataset id 2122.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `VeryLow` | 0 | 0 |  |
| `Low` | 1 | 1 |  |
| `Medium` | 2 | 2 |  |
| `High` | 3 | 3 |  |
| `VeryHigh` | 4 | 4 |  |

### RuinsConstructionBuildingType

Group PhoenixGenerated, dataset id 2085.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `PhyrophiansRuins` | 0 | 0 |  |
| `GenericRuins` | 1 | 1 |  |
| `SouthAmericaBasin` | 2 | 2 |  |

### ScenarioType

Group PhoenixGenerated, dataset id 2012.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `GreenGameJam` | 0 | 0 |  |
| `ElNino` | 69 | 1 |  |
| `MrPostMan` | 71 | 2 |  |
| `GameMode` | 70 | 3 |  |
| `ExportMaster` | 72 | 4 |  |

### ScreenAreaOption

Group PhoenixGenerated, dataset id 2703.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `EditSetup` | 0 | 0 |  |
| `EditLayout` | 2 | 1 |  |
| `RemoveScreen` | 3 | 2 |  |
| `Close` | 4 | 3 |  |

### ScreenOption

Group PhoenixGenerated, dataset id 2704.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AddScreen` | 0 | 0 |  |
| `MergeScreens` | 1 | 1 |  |
| `SplitScreens` | 2 | 2 |  |

### SplendourRank

Group PhoenixGenerated, dataset id 2688.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Bronze` | 1 | 1 |  |
| `Silver` | 2 | 2 |  |
| `Gold` | 3 | 3 |  |
| `Maximum` | 4 | 4 |  |

### SubtitlesColors

Group PhoenixGenerated, dataset id 2432.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Blue` | 0 | 0 |  |
| `Red` | 1 | 1 |  |
| `PastelGreen` | 2 | 2 |  |
| `Yellow` | 3 | 3 |  |
| `Teal` | 4 | 4 |  |
| `Orange` | 5 | 5 |  |
| `Purple` | 6 | 6 |  |
| `Lime` | 7 | 7 |  |
| `Cyan` | 8 | 8 |  |
| `Pink` | 9 | 9 |  |
| `Beige` | 10 | 10 |  |

### SubtitlesSize

Group PhoenixGenerated, dataset id 2433.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SizeMinus1` | 0 | 0 |  |
| `Default` | 1 | 1 |  |
| `Size1` | 2 | 2 |  |
| `Size2` | 3 | 3 |  |

### TechItemCategoryColor

Group PhoenixGenerated, dataset id 2341.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoColor` | 0 | 0 |  |
| `Blue` | 1 | 1 |  |
| `Purple` | 2 | 2 |  |
| `Green` | 3 | 3 |  |
| `RustRed` | 4 | 4 |  |
| `Brown` | 5 | 5 |  |
| `Yellow` | 6 | 6 |  |

### TextPopupType

Group PhoenixGenerated, dataset id 2303.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Image` | 4 | 0 |  |
| `ImageFullscreen` | 5 | 1 |  |
| `ManxMap` | 0 | 2 |  |
| `Letter01` | 3 | 3 |  |
| `ScrollHorizontal01` | 28 | 4 |  |
| `ScrollVertical01` | 29 | 5 |  |
| `ScrollVertical02` | 30 | 6 |  |

### TextSizeGameOption

Group PhoenixGenerated, dataset id 2042.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Default` | 0 | 0 |  |
| `Medium` | 1 | 1 |  |
| `Large` | 2 | 2 |  |

### TutorialUiCategory

Group PhoenixGenerated, dataset id 1733.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ActiveTrade` | 86 | 0 |  |
| `ConstructionMenu` | 0 | 1 |  |
| `ConstructionMenuPins` | 80 | 2 |  |
| `Diplomacy` | 83 | 3 |  |
| `FeatureBar` | 75 | 4 |  |
| `HUDGovernorBar` | 69 | 5 |  |
| `HUDMinimap` | 78 | 6 |  |
| `InfoTip` | 82 | 7 |  |
| `OMBlueprint` | 71 | 8 |  |
| `OMCityInstitution` | 63 | 9 |  |
| `OMGovernorVilla` | 70 | 10 |  |
| `OMKontor` | 64 | 11 |  |
| `OMMonumentEvent` | 88 | 12 |  |
| `OMProduction` | 3 | 13 |  |
| `OMResidence` | 6 | 14 |  |
| `OMRecruitment` | 79 | 15 |  |
| `OMSettleIsland` | 67 | 16 |  |
| `OMShip` | 7 | 17 |  |
| `OMWarehouse` | 65 | 18 |  |
| `OMRuin` | 81 | 19 |  |
| `Prestige` | 89 | 20 |  |
| `QuickMenu` | 66 | 21 |  |
| `QuickNavigationMap` | 34 | 22 |  |
| `SessionButtonPrompt` | 84 | 23 |  |
| `Religion` | 77 | 24 |  |
| `Reputation` | 87 | 25 |  |
| `TechTree` | 76 | 26 |  |
| `TradeRoutes` | 49 | 27 |  |
| `TransferGoods` | 85 | 28 |  |
| `UIPlayground` | 62 | 29 |  |

### WarningType

Group PhoenixGenerated, dataset id 2592.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `Minor` | 1 | 1 |  |
| `Major` | 2 | 2 |  |


## Scenario

### ScenarioAchievementType

Group Scenario, dataset id 2024.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `VCBronze` | 0 | 0 |  |
| `VCSilver` | 3 | 1 |  |
| `VCGold` | 4 | 2 |  |
| `Milestone` | 1 | 3 |  |
| `Badge` | 2 | 4 |  |

### ScenarioVictoryConditionType

Group Scenario, dataset id 1996.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ScenarioBronze` | 0 | 0 |  |
| `ScenarioSilver` | 1 | 1 |  |
| `ScenarioGold` | 2 | 2 |  |


## Test

### TestVisibilityMode

Group Test, dataset id 2119.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `First` | 1 | 0 |  |
| `Second` | 2 | 1 |  |


## Seasons

### SeasonSelectionOrderType

Group Seasons, dataset id 2144.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Successive` | 0 | 0 |  |
| `Random` | 1 | 1 |  |


## Reputation

### ReputationSpecialState

Group Reputation, dataset id 2365.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoSpecialState` | 0 | 0 |  |
| `Rebellion` | 1 | 1 |  |
| `RebellionPending` | 4 | 2 | State for humans only, when they can decide to rebel |
| `ProConsul` | 2 | 3 |  |
| `ProConsulPending` | 6 | 4 |  |
| `Consul` | 3 | 5 |  |
| `ConsulPending` | 5 | 6 | State for humans only if they decide if they want to become consul |
| `EmperorChangePending` | 7 | 7 | The player won a rebellion and took the replace emperor option. He now needs to choose the new emperor. |

### ReputationZones

Group Reputation, dataset id 2361.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `HostileZone` | 0 | 0 |  |
| `UnrulyZone` | 1 | 1 |  |
| `CasualZone` | 2 | 2 |  |
| `EffortZone` | 3 | 3 |  |
| `ChallengeZone` | 4 | 4 |  |


## Units

### AIUnitCategory

Group Units, dataset id 2446.

Used to categorize a unit for the Military AI

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MeleeInfantry` | 0 | 0 |  |
| `RangedInfantry` | 1 | 1 |  |
| `MeleeCavalry` | 2 | 2 |  |
| `RangedCavalry` | 5 | 3 |  |
| `ArtilleryAgainstMultipleTargets` | 3 | 4 |  |
| `ArtilleryAgainstSingleTargets` | 6 | 5 |  |
| `Building` | 4 | 6 |  |
| `MilitaryShip` | 7 | 7 |  |
| `NonMilitaryShip` | 8 | 8 |  |

### AttackBehaviorType

Group Units, dataset id 2302.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Melee` | 0 | 0 |  |
| `Charge` | 1 | 1 |  |
| `Range` | 2 | 2 |  |
| `Torch` | 3 | 3 |  |

### AttackPiercingType

Group Units, dataset id 2290.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `None` | 0 | 0 |  |
| `DefenseHalfed` | 1 | 1 |  |
| `DefenseIgnored` | 2 | 2 |  |

### GroupBehaviorType

Group Units, dataset id 2421.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Idle` | 0 | 0 |  |
| `Move` | 1 | 1 |  |
| `Attack` | 2 | 2 |  |
| `Embark` | 3 | 3 |  |
| `Disembark` | 4 | 4 |  |
| `Patrol` | 5 | 5 |  |
| `Collect` | 6 | 6 |  |
| `SwitchSession` | 7 | 7 |  |
| `Escort` | 9 | 8 |  |
| `Desert` | 10 | 9 |  |
| `SelfDestruct` | 11 | 10 |  |
| `StanceAggressive` | 12 | 11 |  |
| `StanceEvasive` | 13 | 12 |  |
| `Halt` | 14 | 13 |  |

### HealthChangeCause

Group Units, dataset id 2366.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SelfHeal` | 0 | 0 |  |
| `UnitAttack` | 1 | 1 |  |
| `Shipwrecked` | 2 | 2 |  |
| `Incident` | 4 | 3 |  |
| `ResidenceDecay` | 5 | 4 |  |
| `ActionSpawn` | 6 | 5 |  |
| `DebugCheat` | 7 | 6 |  |
| `SituationalThreat` | 8 | 7 |  |

### LandAISpareTimeActivityType

Group Units, dataset id 2500.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Patrol` | 0 | 0 |  |
| `HoldPosition` | 1 | 1 |  |
| `VisitPublicServiceBuilding` | 2 | 2 |  |
| `Encamp` | 3 | 3 |  |

### LineOfSightHeightCategory

Group Units, dataset id 2587.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MilitaryBuilding` | 0 | 0 |  |
| `MilitaryWall` | 1 | 1 |  |
| `CivilBuildingSmall` | 2 | 2 |  |
| `CivilBuildingBig` | 3 | 3 |  |

### MoraleShockEventType

Group Units, dataset id 2533.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NearbyEnemyDesertClose` | 0 | 0 |  |
| `NearbyEnemyDesertFar` | 1 | 1 |  |
| `NearbyEnemyWaveringClose` | 2 | 2 |  |
| `NearbyEnemyWaveringFar` | 3 | 3 |  |
| `AllyReinforcement` | 4 | 4 |  |
| `NearbyAllyDesertClose` | 5 | 5 |  |
| `NearbyAllyDesertFar` | 6 | 6 |  |
| `NearbyAllyWaveringClose` | 7 | 7 |  |
| `NearbyAllyWaveringFar` | 8 | 8 |  |

### ObjectMatcherUnitCategory

Group Units, dataset id 2518.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Military` | 0 | 0 |  |
| `NonMilitary` | 1 | 1 |  |

### ObjectMatcherUnitType

Group Units, dataset id 2517.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Land` | 0 | 0 |  |
| `Naval` | 1 | 1 |  |
| `Stationary` | 2 | 2 |  |

### ProjectileArcTraversalMode

Group Units, dataset id 2441.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Linear` | 0 | 0 | Move along the projectile arc linearily |
| `InverseEaseInOut` | 1 | 1 | Move along the projectile fast, then slow, then fast again |
| `EaseInOut` | 2 | 2 | Move along the projectile slow, then fast, then slow again |

### ProjectileImpactMaterial

Group Units, dataset id 2453.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Ground` | 0 | 0 |  |
| `Water` | 1 | 1 |  |
| `Sand` | 4 | 2 |  |
| `Wood` | 2 | 3 |  |
| `Stone` | 3 | 4 |  |
| `Soldier` | 5 | 5 |  |

### ProjectileRotationMode

Group Units, dataset id 2440.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `KeepDefaultRotation` | 1 | 0 | If set, projectiles will be spawned as defined in the CFG and not rotate at all |
| `KeepLaunchRotation` | 2 | 1 | If set, projectiles will be spawned based on their launch angle, then keep their rotation |
| `FollowArc` | 0 | 2 | If set, projectiles will be spawned based on their launch angle, then adapt the rotation so that the +x-axis will point along the arc. The z-axis is locked (no roll), the y-axis will point upwards-ish, tilting back and for depending on the arc |

### RuinStateBehavior

Group Units, dataset id 2437.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SpawnDynamicRuinMeshes` | 3 | 0 | Generic ruin meshes are spawned based on the objects hitboxes |
| `AnimateWithRenderConditions` | 1 | 1 | Render Conditions are set, which trigger predefined destruction animations |
| `ReplaceWithCustomMesh` | 2 | 2 | The mesh is replaced with a custom mesh showing a destructed state of the object |

### ShipHullType

Group Units, dataset id 2476.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Nose` | 0 | 0 |  |
| `Deck` | 1 | 1 |  |
| `Rear` | 2 | 2 |  |

### ShipModulePlacement

Group Units, dataset id 2349.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FrontBackAlternating` | 0 | 0 |  |
| `CenterDistributed` | 1 | 1 |  |
| `OccupyAll` | 2 | 2 |  |

### ShipModuleType

Group Units, dataset id 2348.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Mast` | 0 | 0 |  |
| `Rows` | 1 | 1 |  |
| `AdditionalHull` | 2 | 2 |  |
| `Ram` | 3 | 3 |  |
| `Archers` | 4 | 4 |  |
| `Scorpion` | 5 | 5 |  |
| `Catapult` | 6 | 6 |  |
| `Cosmetic` | 7 | 7 |  |

### SituationalThreatGlobal

Group Units, dataset id 2523.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `LowWorkforce` | 0 | 0 |  |
| `Trespassing` | 1 | 1 |  |
| `MissingGarrisonVilla` | 2 | 2 |  |

### SituationalThreatLocal

Group Units, dataset id 2503.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FlankFar` | 0 | 0 |  |
| `FlankClose` | 1 | 1 |  |
| `RearFar` | 2 | 2 |  |
| `RearClose` | 3 | 3 |  |
| `NearbyDromedarii` | 6 | 4 |  |

### SituationalThreatLocalGroup

Group Units, dataset id 2682.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AnyUnit` | 0 | 0 |  |
| `DromedariiUnit` | 1 | 1 |  |

### UnitActorType

Group Units, dataset id 2305.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Composite` | 0 | 0 |  |
| `Single` | 1 | 1 |  |

### UnitApplyCondition

Group Units, dataset id 2337.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `SuccessfullAttack` | 0 | 0 |  |

### UnitArmorType

Group Units, dataset id 2277.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoArmor` | 0 | 0 |  |
| `LightArmor` | 1 | 1 |  |
| `MediumArmor` | 3 | 2 |  |
| `HeavyArmor` | 2 | 3 |  |

### UnitAttackerType

Group Units, dataset id 2300.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Melee` | 0 | 0 |  |
| `Range` | 1 | 1 |  |
| `Siege` | 2 | 2 |  |

### UnitDefenderType

Group Units, dataset id 2301.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `InfantryTroop` | 0 | 0 |  |
| `CavalryTroop` | 8 | 1 |  |
| `ArtilleryTroop` | 9 | 2 |  |
| `Ship` | 3 | 3 |  |
| `ReinforcedWall` | 11 | 4 |  |
| `Palisade` | 4 | 5 |  |
| `DefenseBuilding` | 10 | 6 |  |
| `MilitaryBuilding` | 6 | 7 |  |
| `CivilianBuilding` | 5 | 8 |  |
| `InvincibleBuilding` | 7 | 9 |  |

### UnitDispositionState

Group Units, dataset id 2343.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Deployed` | 0 | 0 |  |
| `Embarked` | 1 | 1 |  |
| `Encamped` | 2 | 2 |  |
| `Shipwrecked` | 3 | 3 |  |

### UnitJaggednessType

Group Units, dataset id 2519.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `OffsetAlternatingColumns` | 0 | 0 | Every even/odd spot in the formation is offset this much towards the front/back |
| `OffsetRandomly` | 1 | 1 | Every spot in the formation is offset this much in a random direction |

### UnitLineOfSightType

Group Units, dataset id 2283.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FlatLine` | 0 | 0 |  |
| `BallisticCurve` | 1 | 1 |  |

### UnitShieldType

Group Units, dataset id 2278.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoShield` | 0 | 0 |  |
| `LightShield` | 1 | 1 |  |
| `MediumShield` | 3 | 2 |  |
| `HeavyShield` | 2 | 3 |  |

### UnitStance

Group Units, dataset id 2409.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Aggressive` | 0 | 0 |  |
| `Neutral` | 1 | 1 |  |
| `Evasive` | 2 | 2 |  |
| `NoAttack` | 3 | 3 |  |

### UnitStatType

Group Units, dataset id 2297.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `HeadCount` | 0 | 0 |  |
| `UnitHealth` | 1 | 1 |  |
| `OffenseRange` | 7 | 2 |  |
| `OffenseMelee` | 2 | 3 |  |
| `Defense` | 3 | 4 |  |
| `Speed` | 4 | 5 |  |
| `Morale` | 5 | 6 |  |

### UnitStatusEffect

Group Units, dataset id 2338.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Stun` | 0 | 0 |  |


## AccountSettings

### AccountSetting

Group AccountSettings, dataset id 2261.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `IncidentMusicEnabled` | 0 | 0 |  |
| `CombatMusicEnabled` | 1 | 1 |  |
| `CameraModifierToggleEnabled` | 3 | 2 |  |
| `ShipSelectionToggleEnabled` | 4 | 3 |  |
| `ConstructionMenuAccessToggleEnabled` | 92 | 4 |  |
| `SwapAnalogSticks` | 5 | 5 |  |
| `CameraAutoFastMoveEnabled` | 6 | 6 |  |
| `CameraAutoFastMoveAccelerationDelay` | 7 | 7 |  |
| `CameraAutoFastMoveAccelerationDuration` | 8 | 8 |  |
| `ShowSlotGhosts` | 10 | 9 |  |
| `DefaultTutorialLevel` | 91 | 10 |  |
| `EnableCoopPingBubbles` | 13 | 11 |  |
| `UseRightclickMenu` | 14 | 12 |  |
| `EdgeScrolling` | 15 | 13 |  |
| `BuildGrid` | 16 | 14 |  |
| `Infolayer` | 17 | 15 |  |
| `UpgradeInfolayer` | 18 | 16 |  |
| `ConstructionHighlight` | 19 | 17 |  |
| `AutoBlueprint` | 20 | 18 |  |
| `HighContrastEnabled` | 23 | 19 | enables high contrast mode for textfields in the UI |
| `EnableIrrigationPlacementMode` | 24 | 20 | enables irrigation mode preventing placing modules which require irrigation             to be placed on unirrigated tiles |
| `RomanLettersOnlyEnabled` | 26 | 21 | if true all fonts in the whole game will rendered as roman only (no italic,             no bold) |
| `SansSerifOnlyEnabled` | 27 | 22 | if true the font for all languages will be replaced by a font without any             serifs |
| `CameraDragSensitivity` | 2 | 23 |  |
| `CameraScrollSensitivity` | 28 | 24 | controls the scroll speed of the ingame camera when using edge scrolling |
| `CameraKeyboardSensitivity` | 29 | 25 | controls the scroll speed of the ingame camera when using keys |
| `ProductionFlyoutsEnabled` | 30 | 26 | If false factories do no longer show flyouts of their produced goods |
| `IsMinimapRotationEnabled` | 31 | 27 | If true, the minimap will rotate with the camera, if false, the minimap will             always point north - only for relevant for gamepad mode |
| `EnableSelectionWheelNeutralState` | 32 | 28 | If true, selection wheels keep their selection even if the stick comes back             to a neutral position |
| `RadialMenuMaxEntriesIndex` | 33 | 29 | Index of the setting for the max entries of construction and ship radial menu |
| `ControllerIsMinimapRotationEnabled` | 102 | 30 |  |
| `ControllerVibrationIntensity` | 34 | 31 | Gamepad controller intensity value between 0.0 and 1.0 |
| `ControllerTriggerSensitivity` | 35 | 32 |  |
| `ControllerLongPressDuration` | 36 | 33 |  |
| `ControllerShortPressDuration` | 37 | 34 |  |
| `ControllerInvertAxisMoveX` | 38 | 35 |  |
| `ControllerInvertAxisMoveY` | 39 | 36 |  |
| `ControllerInvertAxisPanX` | 40 | 37 |  |
| `ControllerInvertAxisPanY` | 41 | 38 |  |
| `ControllerInvertAxisRotate` | 42 | 39 |  |
| `ControllerInvertAxisZoom` | 43 | 40 |  |
| `ControllerInvertAxisTilt` | 44 | 41 |  |
| `ControllerInvertAxisFpsX` | 45 | 42 |  |
| `ControllerInvertAxisFpsY` | 46 | 43 |  |
| `ControlerInnerDeadzoneLeft` | 47 | 44 |  |
| `ControlerInnerDeadzoneRight` | 48 | 45 |  |
| `ControlerOuterDeadzoneLeft` | 49 | 46 |  |
| `ControlerOuterDeadzoneRight` | 50 | 47 |  |
| `EnableAdaptiveTriggerEffects` | 51 | 48 |  |
| `EnableAdvancedButtonMapping` | 52 | 49 |  |
| `ControllerCameraPanSpeedMultiplier` | 53 | 50 |  |
| `CameraBuildModePanSpeedMultiplier` | 54 | 51 |  |
| `ControllerCameraFastMoveSpeedMultiplier` | 55 | 52 |  |
| `ControllerCameraRotateSpeedMultiplier` | 56 | 53 |  |
| `ControllerCameraZoomSpeedMultiplier` | 57 | 54 |  |
| `AlternativeGrassColorMode` | 58 | 55 | enables the alternative grass color for some specific ornaments |
| `EnableSetSailButton` | 59 | 56 | If true, the set sail button is active in the loading and scenario loading             scene |
| `CameraControl` | 61 | 57 |  |
| `BuildModeDragTypeDefault` | 62 | 58 |  |
| `BuildModeDragTypeStreet` | 63 | 59 |  |
| `BuildModeDragTypeFields` | 64 | 60 |  |
| `SubititlesVisible` | 65 | 61 |  |
| `SubtitleBackgroundOpacity` | 66 | 62 |  |
| `SubtitleColor` | 84 | 63 |  |
| `SubtitleSize` | 67 | 64 |  |
| `SubtitlesInFullscreenMenusEnabled` | 88 | 65 |  |
| `AutoSaveInterval` | 68 | 66 |  |
| `AutosaveLimit` | 81 | 67 |  |
| `ExtendedCameraDistanceEnabled` | 69 | 68 |  |
| `EnableNeedsUnlockPopup` | 82 | 69 |  |
| `NotificationDurationIndex` | 83 | 70 |  |
| `ColorBlindMode` | 86 | 71 |  |
| `HoldActionsEnabled` | 87 | 72 |  |
| `UiScaling` | 90 | 73 |  |
| `IncludeTradeEstimationInBalance` | 93 | 74 |  |
| `HudMode` | 95 | 75 |  |
| `DiagonalBuildEnabled` | 96 | 76 |  |
| `DayNightCycleEnabled` | 97 | 77 |  |
| `ResearchSpeed` | 98 | 78 |  |
| `TiltShiftEnabled` | 99 | 79 |  |
| `TiltShiftBlurRadius` | 100 | 80 |  |
| `TiltShiftFocusAreaSize` | 101 | 81 |  |
| `EnableCameraShakes` | 104 | 82 |  |
| `EnableWeatherEffects` | 105 | 83 |  |
| `TutorialStandaloneFeatureDlc01` | 106 | 84 |  |
| `TutorialStandaloneFeatureDlc02` | 109 | 85 |  |
| `TutorialStandaloneFeatureDlc03` | 114 | 86 |  |
| `InputAllowDevices` | 107 | 87 |  |
| `DisplayChallengesInQuestTracker` | 110 | 88 |  |
| `OwnRacerHighlightMode` | 111 | 89 |  |
| `SelectedRacerHighlightMode` | 112 | 90 |  |
| `StampSortMode` | 116 | 91 |  |
| `OpenStampLibraryOnCreation` | 120 | 92 |  |
| `AutoAcceptFestivals` | 121 | 93 |  |
| `EnableBrightText` | 128 | 94 |  |
| `BrightTextMultiplier` | 129 | 95 |  |
| `EnableHighContrast` | 130 | 96 |  |
| `HighContrastFactor` | 131 | 97 |  |

### StampSortMode

Group AccountSettings, dataset id 2721.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `CreationDate` | 0 | 0 |  |
| `Alphanumeric` | 1 | 1 |  |


## System

### AutosaveLimit

Group System, dataset id 2266.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Unlimited` | 3 | 0 |  |
| `Adaptive` | 4 | 1 |  |


## Text

### TextStyleRuleRounding

Group Text, dataset id 2270.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Round` | 0 | 0 |  |
| `Ceil` | 1 | 1 |  |
| `Floor` | 2 | 2 |  |
| `TowardZero` | 3 | 3 |  |

### TextStyles

Group Text, dataset id 2268.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Rounded` | 61 | 0 |  |
| `RoundedStrict` | 87 | 1 |  |
| `RoundedLimit3` | 62 | 2 |  |
| `RoundedLimit4` | 63 | 3 |  |
| `RoundedLimit5` | 64 | 4 |  |
| `RoundedUp` | 65 | 5 |  |
| `RoundedDown` | 80 | 6 |  |
| `RoundedDownLimit3` | 81 | 7 |  |
| `RoundedDownLimit4` | 82 | 8 |  |
| `RoundedDownLimit5` | 83 | 9 |  |
| `SignedRounded` | 66 | 10 |  |
| `RoundedEstimation` | 67 | 11 |  |
| `Decimal` | 68 | 12 |  |
| `DecimalLimit2` | 69 | 13 |  |
| `DecimalLimit3` | 70 | 14 |  |
| `SignedDecimal` | 71 | 15 |  |
| `SignedDecimalLimit2` | 72 | 16 |  |
| `SignedDecimalLimit3` | 73 | 17 |  |
| `Signed2Decimal` | 85 | 18 |  |
| `Percentage` | 74 | 19 |  |
| `SignedPercentage` | 75 | 20 |  |
| `TimeStamp` | 91 | 21 |  |
| `Time` | 76 | 22 |  |
| `Duration` | 84 | 23 |  |
| `InvertedSignedRounded` | 77 | 24 |  |
| `InvertedRounded` | 78 | 25 |  |
| `Speed` | 79 | 26 |  |
| `RomanNumeral` | 86 | 27 |  |
| `Multiply100` | 88 | 28 |  |
| `RoundedLong` | 89 | 29 |  |
| `Currency` | 90 | 30 |  |
| `InvertedRoundedStrict` | 92 | 31 |  |
| `NeedAttributes` | 93 | 32 |  |
| `NeedAttributesRoundedDown` | 94 | 33 |  |


## Tracking

### TrackingBuildingChangedType

Group Tracking, dataset id 2311.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `BuildingBuilt` | 0 | 0 |  |
| `BlueprintBuilt` | 1 | 1 |  |
| `BuildingDestroyed` | 2 | 2 |  |
| `BlueprintDestroyed` | 3 | 3 |  |
| `BuildingUpgraded` | 4 | 4 |  |
| `BlueprintUpgraded` | 5 | 5 |  |

### TrackingFinishedReasonType

Group Tracking, dataset id 2527.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `AnnihilationIsland` | 0 | 0 |  |
| `Bankruptcy` | 1 | 1 |  |
| `Surrender` | 2 | 2 |  |
| `Action` | 3 | 3 |  |
| `Subjugation` | 4 | 4 |  |
| `AnnihilationWar` | 5 | 5 |  |
| `LostRebellion` | 6 | 6 |  |

### TrackingGameFinishedType

Group Tracking, dataset id 2526.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Defeated` | 0 | 0 |  |

### TrackingInvasionType

Group Tracking, dataset id 2491.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FeudInvasion` | 0 | 0 |  |
| `WarInvasion` | 1 | 1 |  |

### TrackingItemState

Group Tracking, dataset id 2494.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Unequipped` | 0 | 0 |  |
| `Passive` | 1 | 1 |  |
| `Active` | 2 | 2 |  |

### TrackingMatchMakingType

Group Tracking, dataset id 2310.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `StandardMatch` | 5 | 0 |  |
| `PersistentCoop` | 6 | 1 |  |
| `LateJoin` | 7 | 2 |  |
| `PersistentCoopLateJoin` | 8 | 3 |  |

### TrackingSkinObjectType

Group Tracking, dataset id 2528.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Ship` | 0 | 0 |  |
| `LandUnit` | 1 | 1 |  |
| `Building` | 2 | 2 |  |

### TrackingUnitDestroyContext

Group Tracking, dataset id 2388.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `KilledByOthers` | 0 | 0 |  |
| `ManuallyDeleted` | 1 | 1 |  |
| `DespawnedByQuest` | 2 | 2 |  |

### TrackingUnitType

Group Tracking, dataset id 2410.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `LandUnit` | 0 | 0 |  |
| `TradeShipUnit` | 1 | 1 |  |
| `MilitaryShipUnit` | 2 | 2 |  |

### TrackingWarChangeReason

Group Tracking, dataset id 2492.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `ParticipantsChanged` | 0 | 0 |  |
| `WarStarted` | 1 | 1 |  |
| `WarEnded` | 2 | 2 |  |
| `Other` | 3 | 3 |  |
| `LeftGame` | 4 | 4 |  |
| `StartedGame` | 5 | 5 |  |


## Tech

### TechCategory

Group Tech, dataset id 2665.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Economy` | 0 | 0 |  |
| `Civic` | 1 | 1 |  |
| `Military` | 2 | 2 |  |
| `DLC01` | 3 | 3 |  |
| `DLC02` | 4 | 4 |  |
| `DLC03` | 5 | 5 |  |

### TechStateForConditionCheck

Group Tech, dataset id 2371.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Researched` | 0 | 0 |  |
| `Researchable` | 1 | 1 |  |
| `NeighborResearched` | 2 | 2 |  |


## Challenges

### ChallengeDisplaySetting

Group Challenges, dataset id 2702.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Visible` | 0 | 0 |  |
| `Hidden` | 1 | 1 |  |
| `VisibleInLateGame` | 2 | 2 |  |

### ChallengeEventAttributeIDs

Group Challenges, dataset id 2390.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoProgress` | 1 | 0 |  |
| `TestAttributeDONOTUSE` | 0 | 1 |  |

### ChallengeEventSignalIDs

Group Challenges, dataset id 2389.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `TestEventDONOTUSE` | 0 | 0 |  |
| `DestroyPirateShip` | 2 | 1 |  |
| `SoldGoodsToTrader` | 3 | 2 |  |
| `BuildPublicServiceBuilding` | 4 | 3 |  |
| `ActiveTrade` | 5 | 4 |  |
| `BuildHarborBuilding` | 6 | 5 |  |
| `BuildLandUnit` | 7 | 6 |  |
| `BuildShip` | 8 | 7 |  |
| `DestroyPirateAnything` | 9 | 8 |  |
| `EarnMoneyFromTrade` | 10 | 9 |  |
| `FulfillContract` | 11 | 10 |  |
| `LevelUpGod` | 12 | 11 |  |
| `ProduceGood` | 13 | 12 |  |
| `ResearchTech` | 14 | 13 |  |
| `ResolveIncident` | 15 | 14 |  |
| `StartFestival` | 16 | 15 |  |
| `UpgradeStreets` | 17 | 16 |  |
| `BuildGrammatici` | 18 | 17 |  |
| `ProduceLivestock` | 19 | 18 |  |
| `FulfillAnyContractForTrader` | 20 | 19 |  |
| `UpgradeStreetsToMarble` | 21 | 20 |  |
| `BuildLatiumFarm` | 22 | 21 |  |
| `BuildTrireme` | 23 | 22 |  |
| `SellLivestockToTrader` | 24 | 23 |  |
| `SpendMoneyAtLatiumTrader` | 25 | 24 |  |
| `BuildLandUnitInSession` | 26 | 25 |  |
| `BuildQuinquireme` | 27 | 26 |  |
| `BuildPenteconter` | 28 | 27 |  |
| `BuyOrReceiveSpecialist` | 29 | 28 |  |
| `HostFestivalOrGame` | 30 | 29 |  |
| `SailedDistance` | 31 | 30 |  |
| `BuildKnowledgeBuilding` | 32 | 31 |  |
| `SellFoodAndDrinkToTrader` | 33 | 32 |  |
| `BuildHedge` | 34 | 33 |  |
| `BuildVigiles` | 35 | 34 |  |
| `BuildConcreteChain` | 36 | 35 |  |
| `BuildReligionBuilding` | 37 | 36 |  |
| `BuildAqueductOrCanal` | 38 | 37 |  |
| `BuildReligionBuildingInSession` | 39 | 38 |  |


## Diplomacy

### DiplomacyAction

Group Diplomacy, dataset id 346.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `DeclareWar` | 0 | 0 |  |
| `DeclareFeud` | 38 | 1 |  |
| `RequestCeasefireTreaty` | 45 | 2 |  |
| `MakePeace` | 51 | 3 |  |
| `RequestAllianceTreaty` | 21 | 4 |  |
| `Subjugate` | 49 | 5 |  |
| `RequestDefensiveTreaty` | 39 | 6 |  |
| `RequestNonAggressionTreaty` | 40 | 7 |  |
| `RequestTradeTreaty` | 42 | 8 |  |
| `OfferGift` | 52 | 9 |  |
| `RequestGift` | 55 | 10 |  |
| `OfferLoan` | 53 | 11 |  |
| `RequestLoan` | 54 | 12 |  |
| `DemandRansom` | 57 | 13 |  |
| `JoinRebellion` | 58 | 14 |  |
| `ConsulSubjugate` | 59 | 15 |  |
| `Discover` | 60 | 16 |  |
| `MakeWhitePeace` | 61 | 17 |  |

### DiplomacyActionBlockReason

Group Diplomacy, dataset id 2516.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Unblocked` | 0 | 0 |  |
| `TreatyOnCooldown` | 5 | 1 |  |
| `RenewTimeNotReached` | 6 | 2 |  |
| `OnlyWarDeclarerCanRequestCeasefire` | 7 | 3 |  |
| `NoNonAggressionTreatyWithOtherRebellionSide` | 8 | 4 |  |
| `NoAlliancePirateIsInOtherAlliance` | 9 | 5 |  |
| `NoCeasefirePirateIsInAnotherAlliance` | 10 | 6 |  |
| `NoAllianceDuringWar` | 11 | 7 |  |
| `OnlyOneLoanPerPerson` | 14 | 8 |  |
| `CantSubjugateWithoutConsuleStatus` | 15 | 9 |  |
| `CantSubjugateWithoutAlliance` | 16 | 10 |  |
| `NoWarBecauseOfNonAggression` | 17 | 11 |  |
| `NoWarBecauseOnSameRebellionSide` | 18 | 12 |  |
| `CantAffordThis` | 19 | 13 |  |
| `OtherCantAffordThis` | 25 | 14 |  |
| `WaitingOnAnswerFromOtherGovernor` | 20 | 15 |  |
| `IsNotUnlocked` | 22 | 16 |  |
| `DiplomacyStateDoesntAllowIt` | 24 | 17 |  |
| `WasLockedByTrigger` | 26 | 18 |  |
| `NoReputationChangeDuringPendingState` | 27 | 19 |  |

### DiplomacyReasonGameEvent

Group Diplomacy, dataset id 2484.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `IslandTakeover` | 1 | 0 |  |

### DiplomacyRebellionJoinState

Group Diplomacy, dataset id 2681.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Undecided` | 1 | 0 |  |
| `Neutral` | 2 | 1 |  |
| `Rebel` | 3 | 2 |  |
| `Loyal` | 4 | 3 |  |

### DiplomacyState

Group Diplomacy, dataset id 345.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Undiscovered` | 9 | 0 |  |
| `Alliance` | 3 | 1 |  |
| `DefensivePact` | 11 | 2 |  |
| `Peace` | 1 | 3 |  |
| `War` | 0 | 4 |  |

### DiplomacySubState

Group Diplomacy, dataset id 2324.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `NoAggressionTreaty` | 4 | 0 |  |
| `TradeTreaty` | 6 | 1 |  |
| `CeasefireTreaty` | 7 | 2 |  |

### DiplomacyWarScoreType

Group Diplomacy, dataset id 2561.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `MilitaryShip` | 0 | 0 |  |
| `MilitaryLand` | 1 | 1 |  |
| `MilitaryDefense` | 2 | 2 |  |
| `TradeShip` | 3 | 3 |  |
| `Structural` | 4 | 4 |  |

### DiplomacyWarState

Group Diplomacy, dataset id 2560.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Dominating` | 0 | 0 |  |
| `Struggling` | 1 | 1 |  |
| `CloseToWin` | 2 | 2 |  |
| `CloseToLoss` | 3 | 3 |  |

### DiplomacyWarType

Group Diplomacy, dataset id 2555.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `Feud` | 0 | 0 |  |
| `FullWar` | 1 | 1 |  |
| `Annihiliation` | 2 | 2 |  |
| `PirateWar` | 3 | 3 |  |
| `RebellionWar` | 4 | 4 |  |


## InWorldFeedback

### GradientRadiusType

Group InWorldFeedback, dataset id 2508.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `FreeArea` | 0 | 0 |  |
| `FreeAreaUsed` | 1 | 1 |  |
| `EffectSource` | 2 | 2 |  |
| `MoveKontorGhost` | 3 | 3 | when moving a kontor slot on an unclaimed island, the ship shows the aloowed radius |
| `FarmRadiusOutside` | 4 | 4 |  |
| `RepairCrane` | 5 | 5 |  |
| `Tower` | 6 | 6 |  |
| `TowerUsed` | 7 | 7 |  |
| `GuestHouse` | 8 | 8 |  |
| `GuestHouseUsed` | 9 | 9 |  |


## Religion

### ReligionNotificationType

Group Religion, dataset id 2524.

| Item | Data id | Lua | Note |
| --- | ---: | ---: | --- |
| `WonderUnlocked` | 0 | 0 |  |
| `WonderLocked` | 1 | 1 |  |
| `GlobalPatronChanged` | 2 | 2 |  |
| `GlobalPatronCountdownStarted` | 3 | 3 |  |
| `TargetMilestoneReached` | 4 | 4 |  |

## Only in the Lua stubs

### datasets.DCVolcanoObisidanDrops

| Value | Number |
| --- | ---: |
| `Invalid` | -1 |
| `Plenty` | 0 |
| `Medium` | 1 |
| `Off` | 2 |
| `Count` | 3 |

### datasets.LandAISpareTimeActivity

| Value | Number |
| --- | ---: |
| `Invalid` | -1 |
| `Patrol` | 0 |
| `HoldPosition` | 1 |
| `VisitPublicServiceBuilding` | 2 |
| `Encamp` | 3 |
| `Count` | 4 |

### datasets.MoraleSituationalThreatFlanking

| Value | Number |
| --- | ---: |
| `Invalid` | -1 |
| `FlankFar` | 0 |
| `FlankClose` | 1 |
| `RearFar` | 2 |
| `RearClose` | 3 |
| `Count` | 4 |

### datasets.MoraleSituationalThreatGlobal

| Value | Number |
| --- | ---: |
| `Invalid` | -1 |
| `LowWorkforce` | 0 |
| `Trespassing` | 1 |
| `Count` | 2 |

### datasets.ShipHullPosition

| Value | Number |
| --- | ---: |
| `Invalid` | -1 |
| `Nose` | 0 |
| `Deck` | 1 |
| `Rear` | 2 |
| `Count` | 3 |

### datasets.StatisticScreenGovernanceSubCategories

| Value | Number |
| --- | ---: |
| `Invalid` | -1 |
| `Maintenance` | 0 |
| `Effects` | 1 |
| `BaseAttributes` | 2 |
| `Count` | 3 |

### datasets.TakeOverCosts

| Value | Number |
| --- | ---: |
| `Invalid` | -1 |
| `Nothing` | 0 |
| `Money` | 1 |
| `Reputation` | 2 |
| `Count` | 3 |

## Engine enums

### halo.AchievementDifficultyDisplay

| Value | Number |
| --- | ---: |
| `Bronze` | 0x5509DF53 |
| `Silver` | 0x563A779D |
| `Gold` | 0x59C7DF59 |

### halo.AchievementsContentVersion

| Value | Number |
| --- | ---: |
| `Main` | 0x5D39814C |
| `Egypt` | 0x543BC3D3 |

### halo.AchievementState

| Value | Number |
| --- | ---: |
| `InProgress` | 0x54A9BBE6 |
| `Claimable` | 0x56306B4C |
| `Completed` | 0x54D11E29 |

### halo.ActiveTradeMode

| Value | Number |
| --- | ---: |
| `Trading` | 0x52F9BA3C |
| `Bartering` | 0x5AC5BAFC |

### halo.ActiveTradeRerollType

| Value | Number |
| --- | ---: |
| `Default` | 0x58576A6F |
| `Niche` | 0x560368BA |
| `Rarity` | 0x517B30B5 |

### halo.ActiveTradeRightsState

| Value | Number |
| --- | ---: |
| `TradePossible` | 0x5862A1BF |
| `EmperorAllTraderEmbargo` | 0x5EBECF19 |
| `EmperorRepresantiveEmbargo` | 0x5E9A968A |
| `NoTradeRights` | 0x55828ED4 |

### halo.Alignment_3Anchors

| Value | Number |
| --- | ---: |
| `Begin` | 0x5A72FCBB |
| `Middle` | 0x501122A8 |
| `End` | 0x50C5B3ED |

### halo.Alignment_4Anchors

| Value | Number |
| --- | ---: |
| `Left` | 0x5D8F9C33 |
| `Right` | 0x52175949 |
| `Top` | 0x576E395F |
| `Bottom` | 0x5734BE79 |

### halo.Alignment_6Anchors

| Value | Number |
| --- | ---: |
| `TopLeft` | 0x576E395F |
| `Left` | 0x5D8F9C33 |
| `BottomLeft` | 0x5734BE79 |
| `TopRight` | 0x5A2412E3 |
| `Right` | 0x52175949 |
| `BottomRight` | 0x5514E465 |

### halo.AqueductWaterBasinState

| Value | Number |
| --- | ---: |
| `Connected` | 0x5EB6055B |
| `SourceHasNoChildren` | 0x537C712D |
| `CisternNotConnected` | 0x5DCC9B01 |

### halo.AvatarStatus

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5D2E4E2D |
| `Uninitialized` | 0x55B43DC4 |
| `Unavailable` | 0x597A1FB2 |
| `Loading` | 0x5519E785 |
| `Loaded` | 0x528EFEDC |

### halo.BackgroundPosition

| Value | Number |
| --- | ---: |
| `Invalid` | 0x52C37961 |
| `UnderThisScene` | 0x5675499D |
| `UnderLastScene` | 0x5FE2A205 |

### halo.BadgePosition

| Value | Number |
| --- | ---: |
| `TopRight` | 0x53C27EDE |
| `Top` | 0x5794A3F9 |
| `TopLeft` | 0x5902CC1B |
| `BottomRight` | 0x5B5A6C9C |
| `Bottom` | 0x52AA1F0D |

### halo.BadgeType

| Value | Number |
| --- | ---: |
| `New` | 0x5AB6D9A7 |
| `Warning` | 0x578BAF4A |
| `Complete` | 0x5C1BC609 |

### halo.BenchFadingState

| Value | Number |
| --- | ---: |
| `StartAfterEnterSession` | 0x50B2527B |
| `StartLoading` | 0x5DD51FBC |
| `FinishLoading` | 0x51D183E7 |

### halo.BtnVersionsStyles_DS

| Value | Number |
| --- | ---: |
| `BtnText_Square` | 0x59BBE3E1 |
| `BtnIcon_Square` | 0x5A342C4A |
| `BtnCircle_Square` | 0x58B3F78B |

### halo.BubbleState

| Value | Number |
| --- | ---: |
| `Offscreen` | 0x5E520F71 |
| `Collapsed` | 0x5CD32947 |
| `Expanded` | 0x56C26B04 |

### halo.BubbleType

| Value | Number |
| --- | ---: |
| `Quest` | 0x538A91A8 |
| `WorldHint` | 0x5C75A571 |
| `UIHint` | 0x58A5ED2B |

### halo.BuildModeModuleType

| Value | Number |
| --- | ---: |
| `FreeArea` | 0x51CAF390 |
| `Modules` | 0x5F133EAF |
| `Canals` | 0x5DEC97A1 |

### halo.CampaignBanner

| Value | Number |
| --- | ---: |
| `Generic` | 0x59C8CA7F |
| `Chapter01` | 0x559B0D46 |
| `Chapter02` | 0x53D12EC6 |
| `Chapter03` | 0x58D83FAE |
| `Chapter04` | 0x5DCC5843 |
| `Chapter05` | 0x5E6E9607 |
| `Chapter06` | 0x5E00C062 |
| `Chapter07` | 0x527DA1EE |
| `Chapter08` | 0x53936D13 |
| `Chapter09` | 0x53B9789A |
| `LastBanner` | 0x537F0CF5 |

### halo.CaretPosition

| Value | Number |
| --- | ---: |
| `Default` | 0x56FC05D8 |
| `Left` | 0x57039CCD |
| `Right` | 0x520E581B |

### halo.ColorPalettes

| Value | Number |
| --- | ---: |
| `Default` | 0x5459F7F2 |
| `Deuteranopia` | 0x5D9DE5FB |
| `Protanopia` | 0x5E7EEDE4 |
| `Tritanopia` | 0x57FB52A5 |

### halo.ConstructionMenuBtnOverlayIconStyles

| Value | Number |
| --- | ---: |
| `Unloaded` | 0x5F70E3BC |
| `Icon` | 0x5E085955 |
| `Icon_Bg` | 0x5C1F5BFC |
| `Icon_DropShadow` | 0x504F47BD |
| `Icon_Bg_DropShadow` | 0x51E57100 |

### halo.ConstructionMenuBtnUnlockOverlay

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5813196F |
| `Single` | 0x59CB9FEC |
| `PairWithNext` | 0x5AB8B01C |
| `PairWithPrevious` | 0x5E12311A |
| `TrioWithNext` | 0x5D561A0F |
| `TrioWithPrevious` | 0x55CC892A |
| `QuartetWithNext` | 0x586A516B |
| `QuartetWithPrevious` | 0x5CAB78B7 |

### halo.ConstructionMenuEntryBtnsPopupType

| Value | Number |
| --- | ---: |
| `IsInvisible` | 0x512AA71F |
| `BuildingsGroups` | 0x57200096 |
| `ProductionChain` | 0x5772923F |
| `Empty` | 0x5E5AB2AB |

### halo.ConstructionMenuStampEditContext

| Value | Number |
| --- | ---: |
| `ConstructionMenu` | 0x58F8CF08 |
| `BuildMode` | 0x5341AE9D |

### halo.ConstructtionMenuRadialBtnsLayoutType

| Value | Number |
| --- | ---: |
| `SingleEntry` | 0x544C3F76 |
| `Groups` | 0x5D4679ED |
| `ProductionChain` | 0x5AEDE009 |
| `UpgradeTool` | 0x519B655A |
| `CopyTool` | 0x59A3C016 |

### halo.ConstructtionMenuRadialMenuType

| Value | Number |
| --- | ---: |
| `Construction` | 0x544C3F76 |
| `Ornaments` | 0x5D4679ED |
| `Ships` | 0x5F8C4D39 |
| `Units` | 0x5A6B7C9D |
| `Lodes` | 0x589C1E5C |
| `Favorites` | 0x5AD66213 |

### halo.ContentAlignment

| Value | Number |
| --- | ---: |
| `Left` | 0x56C8DDC6 |
| `Centered` | 0x5E9894E6 |

### halo.ContractType

| Value | Number |
| --- | ---: |
| `Delivery` | 0x566B988E |
| `Destroy` | 0x5205E9DD |
| `Escort` | 0x5E789406 |
| `PickUp` | 0x5A36627B |
| `Sell` | 0x5BFF1CB9 |

### halo.CoopPlayerCount

| Value | Number |
| --- | ---: |
| `OnePlayer` | 0x565B1C6A |
| `TwoPlayers` | 0x534C6562 |
| `ThreePlayers` | 0x500BE470 |

### halo.CosmeticToolDataStates

| Value | Number |
| --- | ---: |
| `Neutral` | 0x5EFC9A01 |
| `Default` | 0x50BB7B9E |
| `Restricted` | 0x5AEEC5E7 |

### halo.CosmeticToolRotationEnum

| Value | Number |
| --- | ---: |
| `MixedState` | 0x5F28E1B8 |
| `Left` | 0x5F98BDFC |
| `Up` | 0x5B9E0F6E |
| `Right` | 0x505AFD6E |
| `Down` | 0x572417B1 |

### halo.CreditsTextStylesEnum

| Value | Number |
| --- | ---: |
| `Style_Header` | 0x53B87C1D |
| `Style_Left` | 0x5AB6C3CF |
| `Style_Right` | 0x574A59F5 |
| `Style_NoBackground` | 0x5F01A6BD |
| `Style_Image` | 0x5191BBE9 |

### halo.DeityColors

| Value | Number |
| --- | ---: |
| `Teal` | 0x51481409 |
| `PastelGreen` | 0x530DFBA8 |
| `Yellow` | 0x53C77F10 |
| `Orange` | 0x553EE1C7 |
| `Red` | 0x55C39FA1 |
| `Blue` | 0x579DFA10 |
| `Purple` | 0x5B3489DB |
| `Lime` | 0x526EDA69 |
| `Cyan` | 0x5C338DC3 |
| `LightGray` | 0x5536FA44 |

### halo.DiamondGridCreationPriority

| Value | Number |
| --- | ---: |
| `Beginning` | 0x52394006 |
| `End` | 0x54058EFE |

### halo.DiplomacyInfoLayout

| Value | Number |
| --- | ---: |
| `Default` | 0x5431AF79 |
| `ParticipantComparison` | 0x50D5E19B |
| `Emperor` | 0x55F2EA9C |

### halo.DiplomacyInfoPanelState

| Value | Number |
| --- | ---: |
| `Invisible` | 0x51785AE3 |
| `Expanded` | 0x5B4AA9C7 |
| `Collapsed` | 0x5538C8CD |

### halo.DiplomacyParticipantRank

| Value | Number |
| --- | ---: |
| `Default` | 0x58A6276C |
| `Emperor` | 0x5EDC0532 |
| `Consul` | 0x58451312 |
| `ProConsul` | 0x5C1E98B9 |
| `Rebel` | 0x5BD91BF5 |
| `Pirate` | 0x54CA6C7B |

### halo.DiplomacyParticipantType

| Value | Number |
| --- | ---: |
| `CurrentPlayer` | 0x547DF222 |
| `MPplayer` | 0x50E52C73 |
| `Other` | 0x5A13E969 |

### halo.DiplomacyState

| Value | Number |
| --- | ---: |
| `Undiscovered` | 0x50265703 |
| `Alliance` | 0x5DE6D375 |
| `DefensivePact` | 0x50DBAB3D |
| `Peace` | 0x58BB468B |
| `Ceasefire` | 0x5EAE8B4C |
| `War` | 0x53A332B5 |
| `Feud` | 0x5343773D |
| `Rebellion` | 0x52E0D4EC |
| `PirateWar` | 0x5922941E |
| `Inactive` | 0x539074B8 |

### halo.DragBehaviour

| Value | Number |
| --- | ---: |
| `MoveGhost` | 0x5DC27400 |
| `MoveSource` | 0x515C29D4 |

### halo.DraggablePositionRestriction

| Value | Number |
| --- | ---: |
| `SpecifiedRange` | 0x52EB071A |
| `Viewport` | 0x5A0B62C8 |

### halo.DragType

| Value | Number |
| --- | ---: |
| `Invalid` | 0x597164C6 |
| `ItemSocket` | 0x5436AD22 |
| `CargoProductStack` | 0x5772A8F6 |
| `CargoItemStack` | 0x57391B56 |
| `StorageProductStack` | 0x5606935A |
| `StorageItemStack` | 0x530EDE11 |
| `ConstructionMenuEntry` | 0x54D00B83 |
| `ConstructionMenuPin` | 0x585B9BBC |
| `ConstructionMenuPinMaterial` | 0x56ED3327 |
| `TechTreeItemQueueOrder` | 0x50B34991 |
| `ActiveTradeBuyStack` | 0x504458B1 |
| `ActiveTradeSellStack` | 0x50D0A04F |
| `ScreenArea` | 0x5B1C6B8B |

### halo.DynamicImageSizing

| Value | Number |
| --- | ---: |
| `Stretch` | 0x574E3710 |
| `KeepAspectRatio` | 0x5C53DEE6 |
| `Cover` | 0x57D009CF |

### halo.Enum2Entry

| Value | Number |
| --- | ---: |
| `One` | 0x53C32CD6 |
| `Two` | 0x54A1CA06 |

### halo.Enum3Entry

| Value | Number |
| --- | ---: |
| `One` | 0x50DAD313 |
| `Two` | 0x5D93C5F9 |
| `Three` | 0x50DA9ACF |

### halo.EvacuationStates

| Value | Number |
| --- | ---: |
| `Threatened` | 0x5E30A288 |
| `SeriouslyThreatened` | 0x5F10989A |
| `EvacuationInProgress` | 0x50DEF46E |
| `EvacuationSucceeded` | 0x56E64089 |
| `EvacuationFailed` | 0x5E633427 |

### halo.ExplainerPopupConnectorState

| Value | Number |
| --- | ---: |
| `Default` | 0x5402AA1A |
| `Hint` | 0x5D53AED9 |
| `Complete` | 0x59A270CC |

### halo.FocusNavigationWrapping

| Value | Number |
| --- | ---: |
| `None` | 0x580C4EE8 |
| `Horizontal` | 0x5242888A |
| `Vertical` | 0x5CD65216 |
| `All` | 0x52CA6A92 |

### halo.FocusRestoreType

| Value | Number |
| --- | ---: |
| `RestoreOuterFocus` | 0x54DB4FAA |
| `RestoreInnerFocus` | 0x545C7BD6 |

### halo.GamepadAction

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5044C610 |
| `Blocked` | 0x5DE3A0F6 |
| `ChangeTabLeft` | 0x5FED91CF |
| `ChangeTabRight` | 0x5E9D826B |
| `ChangeTabUp` | 0x57BCC96F |
| `ChangeTabDown` | 0x59D6C488 |
| `ChangeSubtabLeft` | 0x525E52B9 |
| `ChangeSubtabRight` | 0x55DE84CD |
| `ChangeTabLeftAlt` | 0x58F737D1 |
| `ChangeTabRightAlt` | 0x5E32E4C6 |
| `ChangeTabLeftOnRelease` | 0x53F75642 |
| `ChangeTabRightOnRelease` | 0x510FBAB2 |
| `SliderLeft` | 0x5D87C8A4 |
| `SliderRight` | 0x563F4154 |
| `ComboBoxToggle` | 0x5D040F8D |
| `ButtonPress` | 0x5A9DBD84 |
| `ButtonRelease` | 0x5EC19F2F |
| `PushFocus` | 0x5C046756 |
| `PullFocus` | 0x596A8C1B |
| `CloseCancel` | 0x5BEEEF10 |
| `AnyKey` | 0x58DEC725 |
| `ScrollLeft` | 0x50C51F86 |
| `ScrollRight` | 0x52286E00 |
| `ScrollUp` | 0x5D9532B7 |
| `ScrollDown` | 0x53FC28C5 |
| `ScrollVertical` | 0x5002E35D |
| `FocusMoveToTop` | 0x56DF73FE |
| `FocusMoveToTopRight` | 0x5EB964A4 |
| `FocusMoveToRight` | 0x54ACFAF5 |
| `FocusMoveToBottomRight` | 0x5D338F21 |
| `FocusMoveToBottom` | 0x516ED07E |
| `FocusMoveToBottomLeft` | 0x53445DAC |
| `FocusMoveToLeft` | 0x5BBB0D86 |
| `FocusMoveToTopLeft` | 0x5C2A64B7 |
| `BuildModePrimaryActionPress` | 0x566181EA |
| `BuildModePrimaryActionRelease` | 0x585221F1 |
| `BuildModeSecondaryActionPress` | 0x5ECB01A2 |
| `BuildModeSecondaryActionRelease` | 0x5F463272 |
| `BuildModeRotateActionPress` | 0x521C9CAE |
| `BuildModeRotateActionRelease` | 0x51C38609 |
| `ToggleBuildToolMode` | 0x53635E0B |
| `TargetManagerPrimaryActionPress` | 0x50FF29FB |
| `TargetManagerPrimaryActionRelease` | 0x5DE953E1 |
| `TargetManagerSecondaryActionPress` | 0x5E3EB848 |
| `TargetManagerSecondaryActionRelease` | 0x51EE4449 |
| `TargetManagerModifier` | 0x5357A7E0 |
| `TargetManagerClearSelection` | 0x5118F1E5 |
| `TargetManagerToggleNotification` | 0x5B89D230 |
| `ConstructionMenuAccessMenu` | 0x55C69370 |
| `ConstructionMenuToggleBlueprintMode` | 0x56F6CD3B |
| `ConstructionMenuToggleDiagonalBuild` | 0x5EF97AFD |
| `ConstructionMenuToggleUpgradeTool` | 0x52BE799F |
| `ConstructionMenuTogglePolygonBrush` | 0x586DFE87 |
| `ConstructionMenuToggleMeshGraphPath` | 0x55C252CC |
| `ConstructionMenuToggleFarmFields` | 0x596D3E87 |
| `ConstructionRadialChangeContent` | 0x5192044F |
| `ConstructionRadialCategorySorting` | 0x5E97F90B |
| `ConstructionRadialBuildingPlace` | 0x517F68A9 |
| `ConstructionRadialBuildingCancel` | 0x5E70E5E1 |
| `ConstructionRadialBuildingRotate` | 0x5B945B74 |
| `ConstructionRadialSlideNext` | 0x59BE39C3 |
| `ConstructionRadialSlidePrevious` | 0x58B86A8C |
| `ConstructionRadialPreviewScroll` | 0x5A12113C |
| `ConstructionRadialJumpToUnit` | 0x54E21AFE |
| `ConstructionRadialToggleUnitSelection` | 0x54BA4369 |
| `ConstructionRadialSelectUnit` | 0x523ECFBC |
| `ConstructionRadialFavoriteSelect` | 0x59DB2E88 |
| `ConstructionRadialFavoriteJumpTo` | 0x5FE48B84 |
| `ConstructionRadialFavoriteToggle` | 0x5BE6946A |
| `ConstructionRadialFavoriteReplace` | 0x59FD6E36 |
| `ConstructionRadialFavoriteRemove` | 0x5B645278 |
| `ConstructionRadialFavoriteReorder` | 0x534219BA |
| `ConstructionMenuRadialOpenBuildSettings` | 0x5614F268 |
| `ConstructionMenuRadialToggleAutoBattle` | 0x5443F1A7 |
| `ConstructionRadialDemolishFoundation` | 0x56014A8B |
| `CameraReset` | 0x5AB56E9D |
| `CameraFastMove` | 0x569685E7 |
| `CameraPitch` | 0x5F8E3CB7 |
| `CameraNavigateToKontorOrNextOfSelection` | 0x539B91CB |
| `DiplomacyParticipantToSelect` | 0x51474DED |
| `DiplomacyRequestFocusInfoPanel` | 0x5FC6E7AA |
| `DiplomacyRequestFocusOverview` | 0x537EDEE0 |
| `DiplomacyOpenReputationOverview` | 0x51016AEC |
| `MinimapEditGameSpeed` | 0x5DAC537D |
| `MinimapIncreaseGameSpeed` | 0x5DB795C8 |
| `MinimapDecreaseGameSpeed` | 0x5AA5BBA3 |
| `MinimapRequestFocus` | 0x50B7D6C9 |
| `MinimapChangeZoomLevel` | 0x56C1BC4A |
| `MinimapResetPanning` | 0x5946614A |
| `FocusObjectMenu` | 0x5A007108 |
| `TradeChangeAmount` | 0x5FB503D5 |
| `TradeThrowOverboard` | 0x5CAB5710 |
| `TradeDeleteGood` | 0x5D03427F |
| `TradeResetTrade` | 0x55BE4C8D |
| `TradeLoadGood` | 0x5B0B0F32 |
| `TradeRevertSlotAction` | 0x5721F5E9 |
| `QuickNavigationOpenState` | 0x5FC34D0C |
| `QuickNavigationLeaveState` | 0x52FFC731 |
| `QuickNavigationShowPreviousSession` | 0x53E92318 |
| `QuickNavigationShowNextSession` | 0x56AA483A |
| `QuickNavigationTeleport` | 0x5E411AE6 |
| `QuickNavigationZoomToWorldmap` | 0x534EE744 |
| `QuickNavigationShowFilterPanel` | 0x51531501 |
| `QuickNavigationHideFilterPanel` | 0x5CB0ED24 |
| `QuickNavigationShowIslandPanel` | 0x507ACEC0 |
| `QuickNavigationFocusIslandPanel` | 0x5163EE9D |
| `DebugToggleCheatOverlay` | 0x5029864B |
| `DebugToggleCheatOverlayAlternative` | 0x5303A6E0 |
| `DebugCheatOverlayFavouritesToggle` | 0x50AF52C2 |
| `DebugToggleHideUI` | 0x5AD8E7B0 |
| `DebugToggleHideUIAlternative` | 0x5D2C2BC3 |
| `StrategicMapOpenFilters` | 0x5F385878 |
| `StrategicMapClearAllFilters` | 0x5FFCA35B |
| `StrategicMapResetZoom` | 0x5FE5C1F6 |
| `StrategicMapShowPreviousSession` | 0x5B7C3CD0 |
| `StrategicMapShowNextSession` | 0x58F06E7C |
| `StrategicMapPan` | 0x55E1F739 |
| `StrategicMapRotate` | 0x51DFA606 |
| `LoadingPrevTip` | 0x510B43AA |
| `LoadingNextTip` | 0x5AA5D24D |
| `LoadingStart` | 0x563E3A90 |
| `ObjectMenuItemSocketing` | 0x5FA39CC8 |
| `ObjectMenuItemUnsocketing` | 0x5B2ECE1E |
| `ObjectMenuItemActivating` | 0x5E76563E |
| `ObjectMenuIncreaseSliderValue` | 0x57DC3BF1 |
| `ObjectMenuDecreaseSliderValue` | 0x5E6E2867 |
| `ObjectMenuOpenStatistics` | 0x58747BCD |
| `ObjectMenuOpenKeyboard` | 0x561E733F |
| `ObjectMenuToggleBuffPopup` | 0x5C68D657 |
| `FocusTradeRouteMenu` | 0x5AF548C5 |
| `TradeRouteChangeStationOrder` | 0x5BDAF98C |
| `TradeRouteOpenStationOptions` | 0x589FA44B |
| `TradeRouteLoadGood` | 0x5CE10C05 |
| `TradeRouteUnloadGood` | 0x5BDEA036 |
| `TradeRouteEditGood` | 0x51446495 |
| `TradeRouteRemoveGood` | 0x5FE17A64 |
| `TradeRoutesAddShip` | 0x5C1B4B76 |
| `TradeRouteRemoveShip` | 0x5730CA5E |
| `TradeRouteReplaceShip` | 0x5E610DEF |
| `TradeRoutePauseShip` | 0x5B2E91A1 |
| `TradeRouteDiscardCargo` | 0x51E70E82 |
| `TradeRouteToggleShipDetails` | 0x59CF8577 |
| `TradeRouteDeleteStation` | 0x5F42F0D2 |
| `TradeRouteLoadToAllSlots` | 0x532B1991 |
| `TradeRouteUnloadToAllSlots` | 0x56728F0D |
| `TradeRouteFocusStrategicMap` | 0x5E788ADF |
| `TradeRouteLeaveMoveStationModePrimary` | 0x5842BD41 |
| `TradeRoutesLeaveMoveStationModeSecondary` | 0x56B06C8F |
| `SystemPopupAccept` | 0x5FA37033 |
| `SystemPopupAcceptHold` | 0x53ECD974 |
| `SystemPopupAcceptAlt` | 0x52D5A5D6 |
| `SystemPopupAcceptAltHold` | 0x5EC3B3DB |
| `SystemPopupDecline` | 0x5625DA44 |
| `SystemPopupDeclineHold` | 0x59684A29 |
| `SystemPopupRetry` | 0x578FB70B |
| `MonumentTogglePhase` | 0x5F8C06F4 |
| `MonumentEventShowDetails` | 0x521C5D98 |
| `MonumentEventCancelExhibition` | 0x514A0BAD |
| `MonumentEventCollectReward` | 0x53E95165 |
| `MonumentEventStartGame` | 0x521CCB95 |
| `EnterShipSelectionBrushMode` | 0x5DA9CBA0 |
| `FocusMapFromTradeRouteOverview` | 0x5F506304 |
| `FocusTradeRouteOverviewFromMap` | 0x5C88C264 |
| `Quicksave` | 0x5B118E44 |
| `HoldAtoDelete` | 0x508E720B |
| `JumpToQuestLocation` | 0x5305B4B4 |
| `StatisticsAddOrRemoveIslandSelection` | 0x5ED6BD39 |
| `StatisticsSwitchBreakdownPages` | 0x5B3DD911 |
| `ShipyardOMSetRallyPoint` | 0x59029AFC |
| `ShipyardOMRemoveFromQueue` | 0x54C467F7 |
| `ShipyardOMOpenModules` | 0x5AC5C4EB |
| `PrestigeToggleCollection` | 0x54BC7CB0 |
| `PauseMenuOpenFirstPartyProfile` | 0x509914BD |
| `PauseMenuToggleGamepadPreview` | 0x586C13F0 |
| `TogglePauseMenu` | 0x59BF6C51 |
| `TradeRouteOverviewResetFilter` | 0x50847CBC |
| `TradeRouteRenameGroup` | 0x5F470F1E |
| `RouteOverviewRename` | 0x5F3E71AF |
| `RouteOverviewMoveToGroup` | 0x5DABB396 |
| `RouteOverviewDelete` | 0x5FB1A3B3 |
| `QuickSelectNewIslandHarbourBlueprint` | 0x54CA5EEA |
| `VideoSkipCutscene` | 0x5765D641 |
| `OpenStaticHelp` | 0x51CC8D8B |
| `OpenInfocorner` | 0x5410C5AE |
| `ResidentViewLeaveView` | 0x52851283 |
| `ResidentViewInteract` | 0x5399266A |
| `ResidentViewStopInteraction` | 0x55B71569 |
| `ResidentViewSwitchCharacter` | 0x5574A562 |
| `ResidentViewRun` | 0x592DC11F |
| `ResidentViewJump` | 0x5582DB47 |
| `ResidentViewRocketJump` | 0x5534A4B9 |
| `ResidentViewFeedbackKill` | 0x5E0FAF4F |
| `ResidentViewFeedbackFollow` | 0x5913C91C |
| `ResidentViewFeedbackPray` | 0x56133612 |
| `ResidentViewFeedbackChaseAway` | 0x5E8646A4 |
| `ResidentViewSwitchCharacterMode` | 0x5A995948 |
| `ResidentViewDance` | 0x52758312 |
| `ResidentViewToggleQuests` | 0x5944DF65 |
| `ToggleCameraModifier` | 0x584C38F5 |
| `CrossSaveUpload` | 0x5D8BB1E6 |
| `CrossSaveDownload` | 0x50C99D98 |
| `ConnectNotificationOpenOverlay` | 0x5745329D |
| `MPNotificationOnlineMode` | 0x5DB34514 |
| `DesyncRecover` | 0x577F99DE |
| `DesyncShowLog` | 0x502AAF47 |
| `DesyncBackToTitle` | 0x5490DFE8 |
| `TechTreeStartTech` | 0x511DA3DB |
| `TechTreeStopTech` | 0x5ACF0FBE |
| `TechTreeToggleInformation` | 0x559AA4E5 |
| `TechTreeFocusSlot` | 0x55FBEC8D |
| `TechTreeOpenQueue` | 0x599A97F6 |
| `TechTreeFocusKnowlegde` | 0x594C8C0C |
| `TechTreeToggleQueueSortMode` | 0x57912927 |
| `TechTreeMoveTechToQueueStart` | 0x5CE86265 |
| `OMLighthouseAbortContract` | 0x581E890C |
| `OMResidenceCollapseCategory` | 0x5DFF0546 |
| `ReligionShowEffectDetails` | 0x58DBDABE |
| `ShipModulesAddModule` | 0x5DFA09FC |
| `ShipModulesRemoveModule` | 0x5C289D21 |
| `ShipModulesCollapseStatistics` | 0x52621317 |
| `ShipModulesRotateShip` | 0x52286B6B |
| `ShipModulesResetConfig` | 0x58389A97 |
| `ShipModulesSaveChanges` | 0x5589A546 |
| `HUDArchivesRequestFocus` | 0x5D138989 |
| `HUDGovernorsBarJumoToIncident` | 0x533B6146 |
| `HUDGovernorsBarOpenDomain` | 0x5A7529FC |
| `QuicktoolsToggleContext` | 0x5F78C5C8 |
| `QuicktoolsEditSector` | 0x53CC38AF |
| `QuicktoolsAccessMenu` | 0x53ECA607 |
| `QuicktoolsCopyBuilding` | 0x5A9F4D3F |
| `ContextmenuFirstEntry` | 0x596ACF6D |
| `ContextmenuSecondEntry` | 0x54A5041A |
| `ContextmenuThirdEntry` | 0x598A954A |
| `OptionsMenuResetSingleSetting` | 0x51AF85A3 |
| `OptionsMenuResetPage` | 0x56CC8BDB |
| `NotificationFocus` | 0x5B6BF4EB |
| `NotificationJumpTo` | 0x5A6E584D |
| `NotificationHideType` | 0x5E702A28 |
| `NotificationMuteType` | 0x58325258 |
| `ItemsClearItemSocket` | 0x5F5BA8AB |
| `AssemblyTakeoverFocusMacroMap` | 0x5AFF24D4 |
| `AssemblyTakeoverFocusIslandList` | 0x55813374 |
| `QuestTrackQuest` | 0x5FCCC2F0 |
| `QuestToggleQuests` | 0x5708DB82 |
| `QuestCancelContract` | 0x5BF1EE10 |
| `QuestTrackerNewNotificationRequestFocus` | 0x50154D9F |
| `QuestTrackerTrackNewQuestNotification` | 0x55471423 |
| `QuestTrackerUnfocus` | 0x53106BE3 |
| `QuestTrackerClose` | 0x51B052E9 |
| `QuestTrackerBack` | 0x587F353E |
| `QuestTriggerVoiceLine` | 0x5E761EBE |
| `QuestOpenImagePopup` | 0x54225BFC |
| `QuestBookJumpTo` | 0x58E4B290 |
| `QuestToggleQtVisibility` | 0x59C6744F |
| `HUDNotificationsGovernorRequestsFocus` | 0x5CDA7070 |
| `HUDNotificationsGovernorRequestsDiscard` | 0x50A94A43 |
| `OMCosmeticToolSelectPreviousAppearance` | 0x5F10801C |
| `OMCosmeticToolSelectNextAppearance` | 0x5360AB52 |
| `OMCosmeticToolRotateCounterclockwise` | 0x5AB5C1BB |
| `OMCosmeticToolRotateClockwise` | 0x502C1A83 |
| `OMCosmeticToolSelectPreviousSkin` | 0x50C430D5 |
| `OMCosmeticToolSelectNextSkin` | 0x557FF5E7 |
| `OMCosmeticToolCopySkin` | 0x5BD814E1 |
| `OMCosmeticToolPasteSkin` | 0x58C24E21 |
| `LoadProfileLoadProfile` | 0x505BF93A |
| `LoadProfileDeleteProfile` | 0x5C752A89 |
| `LoadProfileDetails` | 0x51867403 |
| `LoadProfileSave` | 0x5F42A3DA |
| `LoadProfileLoadSave` | 0x5BE6C4EB |
| `LoadProfileDeleteSave` | 0x55998C41 |
| `LoadProfileSaveOpenSetup` | 0x57855D32 |
| `LoadProfileToggleCrossSave` | 0x5A437FB2 |
| `LoadProfileToggleCloudSave` | 0x56311B50 |
| `DayNightSelectPreset` | 0x512574CA |
| `DayNightSelectTime` | 0x5A81F42A |
| `DayNightAcceptTime` | 0x53FCCDCB |
| `DayNightSetTimeDay` | 0x5294DD37 |
| `DayNightSetTimeNight` | 0x5EE4C791 |
| `DayNightSetTimeDawn` | 0x50D9BDE0 |
| `DayNightSetTimeDusk` | 0x5F37646E |
| `DayNightToggleCycle` | 0x5BE64C43 |
| `OMUnitShipSessionSwitchExpand` | 0x52AE9AEE |
| `OMUnitShipThrowOverboard` | 0x506D28DD |
| `OMUnitNextStance` | 0x5565B213 |
| `OMUnitPreviousStance` | 0x5B58B60A |
| `OMUnitGroupSelectAllOfType` | 0x5F913383 |
| `ProfileCustomizationRandomize` | 0x587E7919 |
| `NarrrativeSequenceSkipTalkingHeads` | 0x5447E88B |
| `NarrativeSequenceAdvanceTalkingHeads` | 0x5C8441CF |
| `FirstTimeUXStartGame` | 0x5B1BFCCD |
| `FirstTimeUXEnterOptions` | 0x5225198B |
| `InfoTipToggleLock` | 0x5697661D |
| `ShopRedeemCode` | 0x5EE1CA8D |
| `ShopOpenBuyOverlay` | 0x55F659ED |
| `EffectTrayExpandCollapse` | 0x540E94D7 |
| `ExplainerPopupAdvance` | 0x52F50BC1 |
| `PhotoModeToggleMenu` | 0x5509C161 |
| `PhotoModeToggleGrid` | 0x5BB9503E |
| `PhotoModeTakeScreenshot` | 0x52198C28 |
| `PhotoModeMoveVerticallyUp` | 0x587FB0D6 |
| `PhotoModeMoveVerticallyDown` | 0x5A3F9B57 |
| `PhotoModeHideUI` | 0x56AD54CC |
| `PhotoModeResetSetting` | 0x5C2AEBD3 |
| `DiplomacyToggleInfoPanel` | 0x50F878DA |
| `VariableGameSpeedFocusButton` | 0x5BA8BA79 |
| `WarehouseOpenPassiveTrade` | 0x548F5345 |
| `GameSetupPageConfirm` | 0x504F992B |
| `AdvancedDifficultiesResetAll` | 0x50246267 |
| `AdvancedDifficultiesRandomizeSeed` | 0x5346DB83 |
| `GameSetupDifficultySelectionEdit` | 0x546B080D |
| `GameSetupDifficultySelectionReset` | 0x53468C42 |
| `GameSetupLobbyOpenFriendList` | 0x565C7624 |
| `GameSetupLobbyCancelInvite` | 0x51F7CF8F |
| `GameSetupLobbyAddGovernor` | 0x5F66A2D7 |
| `GameSetupLobbyEditGovernor` | 0x51CB7907 |
| `GameSetupLobbyRemoveGovernor` | 0x5C3A32F5 |
| `GameSetupLobbyKick` | 0x5BD040F4 |
| `GameSetupLobbyReinivte` | 0x5F03C1E1 |
| `GameSetupLobbyMoveToSlot` | 0x5FF60BE8 |
| `GameSetupLobbyEditProfile` | 0x572CBA38 |
| `GameSetupGovernorSelectionToggleInfoFocus` | 0x5BC47AB6 |
| `FriendListInviteFriend` | 0x5DF1BD59 |
| `FriendListCancelInvite` | 0x53AB438E |
| `OpenPlayerContextMenu` | 0x5334C067 |
| `CurentPlayerTagOpenInfo` | 0x5A9CA742 |
| `NewsFollowLink` | 0x597117E0 |
| `OMAqueductJumpTo` | 0x5858542C |
| `GovernorSelectionPopupAccept` | 0x5D5B210F |
| `NotificationShowOptions` | 0x5697EC70 |
| `TradeRoutesCreateNewRoute` | 0x5448DBB7 |
| `TradeRoutesOpenFilterPopup` | 0x5D389B0F |
| `PrestigeFocusDetails` | 0x5446305C |
| `WorldMapReturnToLastSession` | 0x5783DAB1 |
| `AchievementsClaimSet` | 0x5D9101EF |
| `QuestTrackerOpenQuestBook` | 0x574BDD1F |
| `HUDArchivesReplay` | 0x58236406 |
| `PreTitleSwitchLanguage` | 0x5CA8C05A |
| `HallOfFameClaimReward` | 0x54097311 |
| `HallOfFamePreview` | 0x51EBEF46 |
| `TextInputClearField` | 0x56BAC44F |
| `MPListToggleFocus` | 0x55E63E0A |
| `HippodromeEventCompareAll` | 0x56BF31C2 |
| `HippodromeEventShowInfo` | 0x5D25F14D |
| `StorageAppendSocket` | 0x5775458E |
| `GoodsRemoveGoodSocket` | 0x584BA38F |
| `NoteDelete` | 0x5A450189 |
| `NoteAdd` | 0x5588B946 |
| `DiplomacyPortraitSelectionFocusRotation` | 0x5D180B5F |
| `PhotoModeOpenConsoleShare` | 0x57E8285F |
| `StampsPopupDelete` | 0x5D55632D |
| `StampsPopupConfirm` | 0x56751A65 |
| `StampsOpenPopup` | 0x58042CF3 |
| `StampsOpenPopupBuildMode` | 0x5540A2DB |
| `OpenFeatureLink` | 0x521E4BE3 |
| `StatisticsSwitchItemListAndBreakdownFocus` | 0x56637158 |

### halo.GamepadActionEventType

| Value | Number |
| --- | ---: |
| `Press` | 0x51735F4D |
| `Release` | 0x549325CD |
| `ShortRelease` | 0x57D47118 |
| `DoubleTap` | 0x5DC93D20 |
| `Hold` | 0x523FB340 |
| `HoldStarted` | 0x57DE2F59 |

### halo.GamePadBtnCount

| Value | Number |
| --- | ---: |
| `SingleButton` | 0x5A24F5E3 |
| `TwoButtons` | 0x5576829D |

### halo.GamePadBtnState

| Value | Number |
| --- | ---: |
| `Normal` | 0x5AFD3834 |
| `Unassigned` | 0x565DC55B |
| `Selected` | 0x5612C657 |
| `Highlighted` | 0x556EE0B0 |

### halo.GamepadButtonType

| Value | Number |
| --- | ---: |
| `Invalid` | 0x56B4C5ED |
| `A` | 0x58743AC7 |
| `B` | 0x50C3E6CB |
| `Y` | 0x54334BCB |
| `X` | 0x5779B979 |
| `LS_all` | 0x5CBF6AB3 |
| `LS_RightRotation` | 0x54BA15C7 |
| `LS_LefttRotation` | 0x572E844C |
| `LS_Horizontal` | 0x5552053E |
| `LS_Vertical` | 0x5BFE518D |
| `LS_Left` | 0x54C3CB51 |
| `LS_Right` | 0x5B57A7FC |
| `LS_Up` | 0x5C0CD6F6 |
| `LS_Down` | 0x5D92F325 |
| `LS_Button` | 0x5CF05D00 |
| `RS_all` | 0x5780D67C |
| `RS_RightRotation` | 0x5C5608FC |
| `RS_LeftRotation` | 0x579E1E02 |
| `RS_Horizontal` | 0x516D5CB9 |
| `RS_Vertical` | 0x5A70D319 |
| `RS_Left` | 0x5A7F8D31 |
| `RS_Right` | 0x5DC2E671 |
| `RS_Up` | 0x50B45F74 |
| `RS_Down` | 0x5941579D |
| `RS_Button` | 0x59EDA874 |
| `Dpad_all` | 0x5A0C7D18 |
| `Dpad_Vertical` | 0x535F77F2 |
| `Dpad_Horizontal` | 0x5B919659 |
| `Dpad_up` | 0x577239A2 |
| `Dpad_down` | 0x5604CCE3 |
| `Dpad_left` | 0x5DAACC04 |
| `Dpad_right` | 0x57F872F6 |
| `LB` | 0x5DC651A4 |
| `RB` | 0x51758527 |
| `LT` | 0x5373CF86 |
| `RT` | 0x511A7EEA |
| `View` | 0x5AB117C3 |
| `Menu` | 0x5F190102 |
| `Share` | 0x595EB80B |
| `AnyButton` | 0x5A7A0938 |
| `Unassigned` | 0x5E4EC6BF |

### halo.GamepadCursorState

| Value | Number |
| --- | ---: |
| `Default` | 0x59267FFB |
| `Interactive` | 0x57866059 |
| `InteractiveButDisabled` | 0x5E20ED78 |

### halo.GameSpeedState

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5B4FF0E2 |
| `Paused` | 0x5CDBC131 |
| `Normal` | 0x5A7BB33F |
| `Fast` | 0x59189735 |
| `Fastest` | 0x5A58DAE8 |

### halo.GlobalIncidentUiType

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5085A014 |
| `VolcanoPhase0` | 0x550D3C09 |
| `VolcanoPhase1` | 0x5993131E |
| `VolcanoPhase2` | 0x5136C155 |
| `VolcanoPhase3` | 0x5ED6E522 |
| `VolcanoPhase4` | 0x5605C52C |
| `EgyptDrySeason` | 0x505E8636 |
| `EgyptFloodSeason` | 0x5A5F8E93 |

### halo.GlobalPositionConversionType

| Value | Number |
| --- | ---: |
| `GlobalRelativeToWindow` | 0x5534EA9B |
| `GlobalRelativeToScene` | 0x57E2E1D8 |

### halo.GoodTransportState

| Value | Number |
| --- | ---: |
| `Transporting` | 0x5EC7A1D7 |
| `Loading` | 0x539C29D6 |
| `Moving` | 0x56B22AC2 |
| `Idle` | 0x500CD405 |
| `Queued` | 0x5124D403 |

### halo.GranaryOverflowLevel

| Value | Number |
| --- | ---: |
| `No` | 0x53545641 |
| `Slight` | 0x547CE636 |
| `Overflowing` | 0x5D429E54 |
| `Critical` | 0x5A68B3E4 |

### halo.GraphTexture

| Value | Number |
| --- | ---: |
| `Line` | 0x5561C209 |
| `Dots` | 0x51F4356D |
| `RectSmall` | 0x553F6FC2 |
| `RectLarge` | 0x5912DB52 |
| `RectBigger` | 0x50BBB693 |

### halo.GridType

| Value | Number |
| --- | ---: |
| `GoodItem` | 0x5647CD45 |
| `Button` | 0x5128A09D |

### halo.Hairline_2Sides_Style

| Value | Number |
| --- | ---: |
| `Default` | 0x5561430D |
| `Left` | 0x5216E84D |
| `Right` | 0x5648A799 |

### halo.HallOfFameProgressState

| Value | Number |
| --- | ---: |
| `IsCompleted` | 0x517F90D5 |
| `InProgress` | 0x5A61D8C1 |
| `New` | 0x5EA09769 |

### halo.HallOfFameRewardState

| Value | Number |
| --- | ---: |
| `Locked` | 0x5FC676F3 |
| `Unlocked` | 0x5B70F303 |
| `NotEnoughFame` | 0x56E000BD |
| `Claimed` | 0x5A6CEB35 |

### halo.HallOfFameRewardType

| Value | Number |
| --- | ---: |
| `Logo` | 0x567985E0 |
| `Color` | 0x57D84D09 |
| `Portrait` | 0x573FABDF |
| `Skin` | 0x5685B11A |
| `Ornament` | 0x57F5B633 |
| `God` | 0x551880BB |
| `Tech` | 0x56D4F754 |
| `Music` | 0x5D1D4186 |
| `Item` | 0x562CA782 |

### halo.HintAnchor

| Value | Number |
| --- | ---: |
| `TipTop` | 0x52C4E177 |
| `TipLeft` | 0x5F994758 |
| `TipRight` | 0x5625A084 |
| `TipBottom` | 0x567EFCBD |
| `TipTopRight` | 0x51621ACB |
| `TipBottomRight` | 0x5ED3DEB8 |
| `TipBottomLeft` | 0x5D36482E |
| `TipTopLeft` | 0x5A760C30 |

### halo.HippodromeEventRacerType

| Value | Number |
| --- | ---: |
| `Default` | 0x55F837F0 |
| `FirstPlace` | 0x5204177B |
| `SecondPlace` | 0x58ADF931 |
| `ThirdPlace` | 0x54C0E8BA |
| `Preparation` | 0x5BAD0829 |

### halo.HippodromeRacerState

| Value | Number |
| --- | ---: |
| `None` | 0x5FB6BA9D |
| `Boosted` | 0x52E9FC62 |
| `Exhausted` | 0x5F50F68A |

### halo.HippodromeRacerUIStyle

| Value | Number |
| --- | ---: |
| `Podium` | 0x505EA733 |
| `Simple` | 0x52A7925D |

### halo.HippodromeTestRace_TrainingBoostState

| Value | Number |
| --- | ---: |
| `Enabled` | 0x554229E5 |
| `Active` | 0x58385605 |
| `Used` | 0x5E33E982 |
| `Locked` | 0x576BE5AF |

### halo.HitAreaShape

| Value | Number |
| --- | ---: |
| `Rect` | 0x5F8E6475 |
| `RoundedRect` | 0x5E81A6C2 |
| `Circle` | 0x55A6C256 |
| `None` | 0x59BD8DF4 |

### halo.HUDArchive_NotificationTabContent

| Value | Number |
| --- | ---: |
| `Warnings` | 0x5E715AED |
| `General` | 0x54EF8F2A |
| `Character` | 0x54B5053C |
| `Notes` | 0x528019CA |
| `Settings` | 0x5242572C |

### halo.HUDArchivesPanelType

| Value | Number |
| --- | ---: |
| `NotificationArchive` | 0x55FA6963 |
| `QuestTracker` | 0x5C1B8E73 |

### halo.HUDPinDropAnimationType

| Value | Number |
| --- | ---: |
| `Invalid` | 0x530F9185 |
| `Add` | 0x5D52F240 |
| `Replace` | 0x575B90DE |
| `Remove` | 0x544B22AC |

### halo.IconType

| Value | Number |
| --- | ---: |
| `None` | 0x5FF6E7F5 |
| `Icon2D` | 0x5F721245 |
| `Icon3D` | 0x5C5B5B81 |
| `Portrait` | 0x524EF7DF |

### halo.ImageRender

| Value | Number |
| --- | ---: |
| `Stretch` | 0x55E1BAC2 |
| `AspectRatio` | 0x5B3E28B8 |
| `Cover` | 0x5EDEB8FA |

### halo.IncidentType

| Value | Number |
| --- | ---: |
| `NoIncident` | 0x5D860A93 |
| `Inferno` | 0x5BA1C8F8 |
| `Plague` | 0x5A8CD229 |
| `Rebellion` | 0x55A3FC94 |

### halo.InfoTipBackgroundType

| Value | Number |
| --- | ---: |
| `Default` | 0x5A59BAE2 |
| `Highlight` | 0x58D27F77 |

### halo.InfoTipDirection

| Value | Number |
| --- | ---: |
| `Right` | 0x5C930D67 |
| `Bottom` | 0x56E002DC |
| `Left` | 0x59E5E38C |
| `Top` | 0x511E2094 |
| `TopRight` | 0x579B803E |
| `TopLeft` | 0x5DCED2D4 |
| `BottomRight` | 0x5F58E2D2 |
| `BottomLeft` | 0x565850E2 |
| `Center` | 0x5985BBBB |

### halo.InfoTipFilter

| Value | Number |
| --- | ---: |
| `AllowList` | 0x556A6F7E |
| `DenyList` | 0x5D1776EC |

### halo.InfoTipIconStyle

| Value | Number |
| --- | ---: |
| `Default` | 0x5DED6360 |
| `Highlight` | 0x52601DA8 |

### halo.InfoTipID

| Value | Number |
| --- | ---: |
| `ID_1` | 0x5AB45D70 |
| `ID_2` | 0x53510DE5 |
| `ID_3` | 0x5F48A3B2 |
| `ID_4` | 0x53461CC3 |
| `ID_5` | 0x50154B73 |
| `ID_6` | 0x5F28CE74 |
| `ID_7` | 0x55C44E08 |
| `ID_8` | 0x5AA9AEF0 |
| `ID_9` | 0x5AFC88F7 |
| `ID_10` | 0x5D025D8E |

### halo.InfoTipImageSize

| Value | Number |
| --- | ---: |
| `Small` | 0x5A1625CC |
| `Medium` | 0x5DDD9EE2 |
| `Large` | 0x57DCC6F1 |

### halo.InfotipSegmentedProgressbarCell

| Value | Number |
| --- | ---: |
| `Active` | 0x53D2D161 |
| `CompletedNew` | 0x591A0393 |
| `Completed` | 0x58BA2031 |
| `Disabled` | 0x5147FDF1 |

### halo.InfotipStyle

| Value | Number |
| --- | ---: |
| `Light` | 0x5AFFA683 |
| `Dark` | 0x52DF9A8A |

### halo.InfoTipTextStyle

| Value | Number |
| --- | ---: |
| `Default` | 0x5A9C2A77 |
| `Highlight` | 0x51FCF7C9 |
| `Dialogue` | 0x5E6BF1BF |

### halo.InfoTipWarningState

| Value | Number |
| --- | ---: |
| `None` | 0x5BF1049C |
| `Warning` | 0x575FBDB0 |
| `Error` | 0x5D4514AC |

### halo.InputDevices

| Value | Number |
| --- | ---: |
| `MK` | 0x55F81213 |
| `Gamepad` | 0x5ABBFA0F |

### halo.InternetConnection

| Value | Number |
| --- | ---: |
| `Invalid` | 0x566D2E8A |
| `Connected` | 0x5A975249 |
| `ConnectedBut` | 0x5E2E5F97 |
| `Disconnected` | 0x5C364813 |
| `OfflineMode` | 0x5439BC31 |
| `UpcomingMaintenance` | 0x56D3969A |
| `OngoingMaintenance` | 0x5C043303 |

### halo.IslandStates

| Value | Number |
| --- | ---: |
| `LocalPlayer` | 0x5C509F26 |
| `SecondParty` | 0x5E0DDDB8 |
| `ThirdParty` | 0x5ED4E173 |
| `AtSea` | 0x5C6328E9 |
| `Unsettled` | 0x5E23019A |
| `Undiscovered` | 0x59343751 |
| `AtValley` | 0x50A9A097 |
| `DecoIsland` | 0x58EA63C5 |

### halo.ItemsNiche

| Value | Number |
| --- | ---: |
| `None` | 0x56D9DFBB |
| `Finance` | 0x50183143 |
| `Religion` | 0x5CF5270D |
| `Culture` | 0x57A7F18F |
| `Economy` | 0x56281CA7 |
| `Agriculture` | 0x5D9DFC19 |
| `Diplomacy` | 0x53AD9270 |
| `Military` | 0x5E7A1D54 |
| `Nautics` | 0x5735A18C |
| `Research` | 0x5944033C |

### halo.ItemsOrigin

| Value | Number |
| --- | ---: |
| `Testing` | 0x5E75A20B |
| `Base` | 0x59A222F8 |
| `PreOrder` | 0x5306A2C5 |
| `TwitchDrop` | 0x56B9E257 |
| `DLC01` | 0x50B75291 |
| `DLC02` | 0x5BB6D420 |
| `DLC03` | 0x55BB7D04 |

### halo.ItemsRarity

| Value | Number |
| --- | ---: |
| `Common` | 0x58083541 |
| `Rare` | 0x5109BF2B |
| `Epic` | 0x51CF72B6 |
| `Legendary` | 0x5977BF49 |
| `Mythic` | 0x5B69B974 |
| `Quest` | 0x50068224 |

### halo.ItemsType

| Value | Number |
| --- | ---: |
| `NonSocketable` | 0x5B9F3C4B |
| `Ship` | 0x55D1637C |
| `Villa` | 0x50B16231 |
| `Normal` | 0x5F38AB5A |

### halo.ListAlignment

| Value | Number |
| --- | ---: |
| `Forward` | 0x58D7615D |
| `Centered` | 0x56751397 |
| `Backward` | 0x53DE43EA |

### halo.ListElementDirection

| Value | Number |
| --- | ---: |
| `Forward` | 0x5A5FF7A0 |
| `Backward` | 0x51410B1B |
| `Both` | 0x5377C965 |

### halo.LockIconPosition

| Value | Number |
| --- | ---: |
| `Center` | 0x592F64C8 |
| `Center_Bottom` | 0x532B7FCB |
| `Right` | 0x52FC2C3A |
| `Right_Bottom` | 0x5E914133 |

### halo.MacroMapPosition

| Value | Number |
| --- | ---: |
| `DefaultPosition` | 0x5F12DFBA |
| `TradeRoute` | 0x5B03FA4D |

### halo.MacroMapProjectType

| Value | Number |
| --- | ---: |
| `SectorProject` | 0x5CC410FF |
| `SectorProjectTrader` | 0x5488EBFE |
| `SectorProjectDropoff` | 0x5FAB7827 |

### halo.MainMenuListEntrys

| Value | Number |
| --- | ---: |
| `IsGeneric` | 0x5BE5F614 |
| `IsNewGame` | 0x5E75BD2E |
| `IsGapVisible` | 0x51078EE1 |
| `IsUbisoftConnectVisible` | 0x598B120D |

### halo.MajorNotificationType

| Value | Number |
| --- | ---: |
| `Default` | 0x5085A014 |
| `VolcanoPhase0` | 0x550D3C09 |
| `VolcanoPhase1` | 0x5993131E |
| `VolcanoPhase2` | 0x5136C155 |
| `VolcanoPhase3` | 0x5ED6E522 |
| `VolcanoPhase4` | 0x5605C52C |
| `HippodromeRaceStarted` | 0x567258EA |
| `HippodromeRaceWon` | 0x5739CFC8 |
| `HippodromeRaceWonPlayer` | 0x5FD668A2 |
| `TechNotification` | 0x55C75243 |
| `SectorProjectIsFinished` | 0x50AA7BC3 |
| `EgyptDrySeason` | 0x5305E226 |
| `EgyptFloodSeason` | 0x596CD02C |

### halo.MinimapBtnType

| Value | Number |
| --- | ---: |
| `IsMainBtn` | 0x5AD2A496 |
| `IsFertilityBtn` | 0x5700DBF9 |

### halo.MinimapMarkerType

| Value | Number |
| --- | ---: |
| `Villa` | 0x53AD7E41 |
| `Kontor` | 0x5F35DE2E |
| `MainQuest` | 0x5C01040D |
| `SideQuest` | 0x5931CF11 |
| `TradeShip` | 0x5C420AB2 |
| `MilitaryShip` | 0x5A363474 |
| `MilitaryUnits` | 0x5433B080 |
| `Lighthouse` | 0x5215A75F |
| `DLC03VillageHippo` | 0x5343B59C |
| `DLC03VillageCrocodile` | 0x57949986 |
| `DLC03VillageJackal` | 0x55576FB6 |
| `DLC03SectorProject` | 0x50F4EBA5 |

### halo.ModelDisplayMode

| Value | Number |
| --- | ---: |
| `DisplayVariation` | 0x5799E9A9 |
| `DisplaySkin` | 0x5AB4C0FE |

### halo.ModelRender

| Value | Number |
| --- | ---: |
| `Model2D` | 0x56C32BE9 |
| `Model3D` | 0x585C1613 |

### halo.ModelRenderPreviewType

| Value | Number |
| --- | ---: |
| `CyclePreviewItems` | 0x5E07D0D2 |
| `CombinePreviewItems` | 0x5566B11B |

### halo.ModuleBuildinghInteractivity

| Value | Number |
| --- | ---: |
| `NoneInteractive` | 0x58709C4C |
| `InteractiveInfo` | 0x53573E2C |
| `Button` | 0x5B86E504 |

### halo.MonumentEventSplendourUnlockState

| Value | Number |
| --- | ---: |
| `Locked` | 0x564F3A46 |
| `Unlocked` | 0x52355AD3 |
| `NextUnlock` | 0x50A18189 |

### halo.MonumentEventStates

| Value | Number |
| --- | ---: |
| `EventSelection` | 0x530E0636 |
| `EventPreparation` | 0x5F99CE78 |
| `EventPreparationRunning` | 0x5113A66A |
| `EventRunning` | 0x5196D410 |
| `EventCompleted` | 0x5BF2E9F8 |
| `EventCooldown` | 0x50000A6F |
| `PracticeRunning` | 0x505BC0CA |
| `PracticeCompleted` | 0x55F72BB7 |

### halo.MonumentResourceInteractionState

| Value | Number |
| --- | ---: |
| `Interactive` | 0x5CD9E1D6 |
| `InteractiveWithValue` | 0x502C46EB |
| `BtnProgressValue` | 0x59B43027 |

### halo.MonumentResourceStates

| Value | Number |
| --- | ---: |
| `Active` | 0x5F5BE502 |
| `Inactive` | 0x5047BBE1 |
| `Paused` | 0x5EA61392 |

### halo.MonumentStates

| Value | Number |
| --- | ---: |
| `Prestart` | 0x525FF50F |
| `Locked` | 0x54DC3CBB |
| `Started` | 0x5C5C6495 |
| `Paused` | 0x56AA02FA |
| `Ended` | 0x56DE8D14 |

### halo.MouseButtonType

| Value | Number |
| --- | ---: |
| `Invalid` | 0x58B7D505 |
| `LeftMouseButton` | 0x5A6779D3 |
| `MiddleMouseButton` | 0x5664CD02 |
| `RightMouseButton` | 0x5489A46B |
| `Frame_LeftMouseButton` | 0x50DCE0B3 |
| `Frame_MiddleMouseButton` | 0x54A2DCA2 |
| `Frame_RightMouseButton` | 0x54E38591 |
| `Drag_LetMouseButton` | 0x5AE581AC |
| `Drag_MiddleMouseButton` | 0x54B2E2A7 |
| `Drag_RightMouseButton` | 0x579985C2 |
| `ScrollUpDown` | 0x5E4CE4D8 |
| `MouseMove` | 0x590FB6F6 |

### halo.MPCoopPlayerSlotState

| Value | Number |
| --- | ---: |
| `Empty` | 0x562D1BA4 |
| `Pending` | 0x59ACB25D |
| `InLobby` | 0x5A136DA0 |
| `Ready` | 0x5322478E |

### halo.MPPlayerGenericState

| Value | Number |
| --- | ---: |
| `Empty` | 0x534ECC22 |
| `Pending` | 0x5F6B9526 |
| `Joined` | 0x5E7A9D5F |
| `Loading` | 0x59A44D91 |
| `Ready` | 0x57C99CCF |
| `Disconnected` | 0x5DF12831 |

### halo.MPRivalSlotState

| Value | Number |
| --- | ---: |
| `Empty` | 0x5BB53B03 |
| `Rival` | 0x5F0EA3F5 |
| `Player` | 0x5F4A9F05 |
| `PlayerDefeated` | 0x5614FB6C |

### halo.NeedBarState

| Value | Number |
| --- | ---: |
| `Increasing` | 0x52575FD8 |
| `Fulfilled` | 0x56FB7857 |
| `Overflow` | 0x51E67786 |
| `Incident` | 0x5F1A3D5A |
| `Decreasing` | 0x57772379 |

### halo.NeedButtonState

| Value | Number |
| --- | ---: |
| `Active` | 0x5DF91567 |
| `Paused` | 0x56067019 |
| `Locked` | 0x546DDEB2 |
| `IsNotPausable` | 0x5CD1D327 |

### halo.NotificationArchiveType

| Value | Number |
| --- | ---: |
| `Warning` | 0x54045DA4 |
| `General` | 0x51A4D2B3 |
| `Character` | 0x54776CC8 |
| `Outdated` | 0x5BE2A1FD |
| `Note` | 0x53C03B17 |

### halo.NotificationTone

| Value | Number |
| --- | ---: |
| `Neutral` | 0x5EDF51C4 |
| `Positive` | 0x53270BAF |
| `Celebration` | 0x5662A756 |
| `Negative` | 0x519F3D70 |
| `Critical` | 0x5469D539 |

### halo.NotificationType

| Value | Number |
| --- | ---: |
| `Empty` | 0x55285133 |
| `Active` | 0x5C88FD7A |
| `Character` | 0x50221A63 |
| `CityBanner` | 0x5E441157 |
| `CampaignBanner` | 0x5978F0CB |
| `Major` | 0x5620A03B |
| `UnlocksBanner` | 0x57F3644F |
| `CampaignEnding` | 0x56131138 |

### halo.OMAlarmedTypes

| Value | Number |
| --- | ---: |
| `NoAlarmedState` | 0x5C786E63 |
| `IncidentFire` | 0x5F2BDF45 |
| `IncidentSickness` | 0x5131040D |
| `IncidentRiot` | 0x5B55D5FF |
| `ThreatEnemyLandAttack` | 0x5B8867B1 |

### halo.OMDrainageStates

| Value | Number |
| --- | ---: |
| `Empty` | 0x5E3D9641 |
| `Active` | 0x50F8519C |
| `Blocked` | 0x5E1C3563 |

### halo.OMFunctionalityState

| Value | Number |
| --- | ---: |
| `Functional` | 0x5E602683 |
| `Alarmed` | 0x5CA85A21 |
| `Ruin` | 0x598A6218 |
| `Takeover` | 0x5E0C1BAB |

### halo.OMLighthouseStates

| Value | Number |
| --- | ---: |
| `ContractsAvailable` | 0x53A06E16 |
| `ContractsActive` | 0x5921BF23 |
| `ContractsUnavailable` | 0x504AF7DB |
| `ContractsForbidden` | 0x538372B6 |

### halo.OnlinePlayerInvitationStatus

| Value | Number |
| --- | ---: |
| `Default` | 0x5142D818 |
| `Invitable` | 0x5C89C44B |
| `InvitationSent` | 0x58699365 |
| `InLobby` | 0x5B03EF17 |

### halo.OnlineStatus

| Value | Number |
| --- | ---: |
| `Online` | 0x53CB4E03 |
| `InAnno117` | 0x5897545A |
| `Ingame` | 0x5F5F727E |
| `Away` | 0x509A44CB |
| `Offline` | 0x591B611B |
| `Invalid` | 0x518A2CF7 |

### halo.OnScreenBubbleAnchor

| Value | Number |
| --- | ---: |
| `TipTop` | 0x5B992282 |
| `TipLeft` | 0x551C5918 |
| `TipRight` | 0x5C777A05 |
| `TipBottom` | 0x5F5A2AE3 |
| `TipTopLeft` | 0x5DCBA898 |
| `TipTopRight` | 0x5AEC4DB9 |
| `TipBottomLeft` | 0x5618E3F6 |
| `TipBottomRight` | 0x5322DF38 |

### halo.OnScreenHP

| Value | Number |
| --- | ---: |
| `Enemy` | 0x5F3C4510 |
| `Ally` | 0x5851F832 |
| `Takeover` | 0x5C0AA11D |

### halo.OptionalNeedsStatus

| Value | Number |
| --- | ---: |
| `Positive` | 0x522C58ED |
| `Neutral` | 0x5AE498F2 |
| `Bad` | 0x5621CBFE |
| `VeryBad` | 0x50751F59 |

### halo.PhotoModeLogoPosition

| Value | Number |
| --- | ---: |
| `Off` | 0x5715F54C |
| `TopLeft` | 0x52A6440F |
| `TopRight` | 0x523AA3C0 |
| `BottomRight` | 0x50DE3C0E |
| `BottomLeft` | 0x5736DA92 |
| `TopCenter` | 0x5180D653 |
| `BottomCenter` | 0x5DE6A2CA |
| `Center` | 0x5AA36C9B |

### halo.Platform

| Value | Number |
| --- | ---: |
| `Xbox` | 0x580C3CFD |
| `Playstation` | 0x59C47E63 |
| `Luna` | 0x5043BA1A |
| `PC` | 0x5D1C1BDB |

### halo.PlayerDevice

| Value | Number |
| --- | ---: |
| `Invalid` | 0x59DA2162 |
| `MK` | 0x5DDB2160 |
| `Gamepad` | 0x5223700E |

### halo.PlaygroundSection

| Value | Number |
| --- | ---: |
| `Invalid` | 0x55043452 |
| `Jan` | 0x5D368194 |
| `Farah` | 0x5213CA10 |
| `Jag` | 0x520BD70C |
| `Alex` | 0x542D33FC |
| `Elisabetta` | 0x5EEC08AE |
| `Christoph` | 0x57BAC80E |
| `Anastasiia` | 0x51A3B018 |
| `Rico` | 0x541B33F6 |
| `Christian` | 0x5C6C1A8C |
| `Ben` | 0x5CCA0CCD |
| `Joern` | 0x5A66D35B |
| `Max` | 0x5D98C7D3 |
| `Nhung` | 0x54EB9A61 |
| `Angus` | 0x5EBEADFD |
| `Aaron` | 0x59642455 |
| `DSLibrary` | 0x5D2156AF |
| `Peter` | 0x5148B308 |
| `Sebastian` | 0x5EAC11D5 |
| `Juanma` | 0x592523D1 |
| `Bien` | 0x5EC4E1BC |
| `Carlos` | 0x509001DB |
| `Eva` | 0x51D8CC2C |

### halo.PortraitMood

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5E3EEE79 |
| `Neutral` | 0x54A9C4B4 |
| `Positive` | 0x5E670A5A |
| `Negative` | 0x5A4CBE0D |
| `Neutral2` | 0x5AF72E7A |
| `Positive2` | 0x58FBE25C |
| `Negative2` | 0x536AAE0E |

### halo.PortraitVersion

| Value | Number |
| --- | ---: |
| `Portrait2D` | 0x5B39A668 |
| `Portrait3D` | 0x5DD3F3FC |

### halo.PositionConversionType

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5AA68FF6 |
| `LocalToGlobal` | 0x54DBC889 |
| `GlobalToLocal` | 0x5F418813 |

### halo.PrestigiousVisitorsDeliveryState

| Value | Number |
| --- | ---: |
| `IsTimerRunning` | 0x551F544F |
| `IsShipComing` | 0x54140242 |
| `IsShipWaiting` | 0x52675C32 |

### halo.PreTitleState

| Value | Number |
| --- | ---: |
| `Invalid` | 0x594403BA |
| `Start` | 0x507E4639 |
| `Connecting` | 0x5C5A08C9 |
| `Welcome` | 0x55FC03DE |
| `WelcomeBack` | 0x560F1869 |
| `FreeTrialEnding` | 0x58067215 |

### halo.ProductionAddOn

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5CBF8C53 |
| `FuelConsumption` | 0x5A063A53 |
| `SiloConsumption` | 0x5C92372E |
| `Dovecot` | 0x53D1D107 |

### halo.ProductionType

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5BFD55A3 |
| `Production` | 0x580D5CA2 |
| `Resource` | 0x5D32C5B8 |
| `Module` | 0x57035C89 |
| `FreeArea` | 0x5B9C3290 |

### halo.ProductivityWheelSpeed

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5DBF464B |
| `Paused` | 0x52CA6100 |
| `VerySlow` | 0x5744A557 |
| `Slow` | 0x5E698DB2 |
| `Normal` | 0x5BA31149 |
| `Fast` | 0x5814BF27 |
| `VeryFast` | 0x53B8CB71 |

### halo.ProgressBarColors

| Value | Number |
| --- | ---: |
| `Green` | 0x554B5B86 |
| `Yellow` | 0x5D2A1516 |
| `Red` | 0x5ED2E4BE |
| `Blue` | 0x5C1E82C9 |
| `Sandstone` | 0x58795E8C |
| `Base_Blue` | 0x5341960A |

### halo.Province

| Value | Number |
| --- | ---: |
| `Roman` | 0x5EC37DB7 |
| `Celtic` | 0x5D3164CD |
| `Emperor` | 0x56CACB18 |
| `Egyptian` | 0x56788B57 |

### halo.ProvinceType

| Value | Number |
| --- | ---: |
| `Heartlands` | 0x51BEFA66 |
| `Wetlands` | 0x549E4F56 |
| `Egyptian` | 0x5062E63C |

### halo.QuestbookCategoryTimerType

| Value | Number |
| --- | ---: |
| `NoTimer` | 0x5BBA30C9 |
| `Timer` | 0x565EAEBC |
| `Warningtimer` | 0x5D10C124 |

### halo.QuestEntryType

| Value | Number |
| --- | ---: |
| `Default` | 0x59494ED5 |
| `Campaign` | 0x56C941FD |
| `TLC` | 0x5B1881CA |

### halo.QuestObjectiveStyle

| Value | Number |
| --- | ---: |
| `Objective` | 0x5420C02D |
| `Title` | 0x5CFDF969 |
| `GenericEntry` | 0x5C7D4C61 |
| `Italics` | 0x569D52DE |

### halo.QuestStyle

| Value | Number |
| --- | ---: |
| `Default` | 0x5FF7590D |
| `MainQuestBaseGame` | 0x5000FEB9 |
| `MainQuestEgypt` | 0x54A0A518 |
| `SectorProjectPyramid` | 0x54D2CB85 |
| `TimeLimitedChallenges` | 0x59E08E65 |

### halo.QuestTyp

| Value | Number |
| --- | ---: |
| `Quest` | 0x524B963B |
| `MainQuest` | 0x563B3E56 |
| `ExplainerPopup` | 0x5EAE1A5A |
| `Contract` | 0x53F36562 |
| `SectorProject` | 0x57F4540E |
| `TLC` | 0x541472DB |

### halo.QuestUnreadType

| Value | Number |
| --- | ---: |
| `NoChanges` | 0x57D566B0 |
| `NewlyAdded` | 0x55289118 |
| `QuestUpdate` | 0x56570784 |

### halo.Rating

| Value | Number |
| --- | ---: |
| `None` | 0x531F5663 |
| `Level1` | 0x51792804 |
| `Level2` | 0x5F324A5B |
| `Level3` | 0x5F03B5A8 |
| `Level4` | 0x5ABE26ED |

### halo.RatingState

| Value | Number |
| --- | ---: |
| `Inactive` | 0x55D6F391 |
| `Active` | 0x5806585A |
| `Completed` | 0x57B9B308 |

### halo.Regions

| Value | Number |
| --- | ---: |
| `Default` | 0x52FA75F2 |
| `Heartlands` | 0x5EF8487D |
| `Wetlands` | 0x5AABDCD6 |
| `Egyptian` | 0x590E0DB8 |

### halo.RelativePositioningID

| Value | Number |
| --- | ---: |
| `Invalid` | 0x52467CD8 |
| `Testing` | 0x53AE4FF2 |
| `ChatNotifications` | 0x55D15591 |
| `Infocorner` | 0x5FA71D71 |
| `InfocornerPP` | 0x5E6751E6 |
| `InfocornerPP_Checker` | 0x51F2A527 |
| `HippodromeEvent_PodiomItem` | 0x5DF136F3 |
| `HippodromeEvent_RacerItem` | 0x5E29D2DF |

### halo.RelativePositioningType

| Value | Number |
| --- | ---: |
| `Invalid` | 0x539AC491 |
| `Source` | 0x596FC8FD |
| `Target` | 0x5272C494 |

### halo.ResidenceRiskState

| Value | Number |
| --- | ---: |
| `VeryLow` | 0x5F837332 |
| `Low` | 0x5C425535 |
| `Medium` | 0x5BB636E2 |
| `High` | 0x5DBDBEDA |
| `VeryHigh` | 0x5C71103C |

### halo.ResidenceUpgradeButtonStatus

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5CFF5E4B |
| `SingleUpgrade` | 0x523B55C0 |
| `SplitUpgrade` | 0x5A0E6100 |
| `MaxSingleUpgrade` | 0x5B762AC4 |

### halo.Resizing_DS

| Value | Number |
| --- | ---: |
| `Dynamic` | 0x54B05545 |
| `Fixed` | 0x5BEF9017 |

### halo.ResourceCoverage

| Value | Number |
| --- | ---: |
| `Placing_ResouceAvailable` | 0x56E3D048 |
| `Placing_NotEnoughResource` | 0x5C0CC68F |
| `Placed` | 0x559CC073 |

### halo.ResponseUnitState

| Value | Number |
| --- | ---: |
| `Restore` | 0x5D9435B6 |
| `Patrolling` | 0x53DC30BE |
| `Cure` | 0x5F3C7359 |

### halo.RomanizationType

| Value | Number |
| --- | ---: |
| `Invalid` | 0x588D8C49 |
| `Roman` | 0x5EBF9B80 |
| `Celtic` | 0x58EA5B2F |
| `RomanCeltic` | 0x5927C022 |
| `Egyptian` | 0x5A132882 |
| `RomanEgyptian` | 0x52AB27B5 |

### halo.RomanizationUnlockHint

| Value | Number |
| --- | ---: |
| `NoPathFulfilled` | 0x553EF4B4 |
| `SecondPathUnlocked` | 0x53372147 |
| `PathFullyReached` | 0x5195FF5F |

### halo.RouteErrorState

| Value | Number |
| --- | ---: |
| `Invalid` | 0x57683C27 |
| `None` | 0x587D76D2 |
| `Warning` | 0x5CC80168 |
| `Error` | 0x5B0E5AA1 |

### halo.ScalingApplication

| Value | Number |
| --- | ---: |
| `NonScalable` | 0x50141B8A |
| `XandY` | 0x51F792FB |
| `XOnly` | 0x53ED0036 |
| `YOnly` | 0x52833A02 |

### halo.ScreenAreaOption

| Value | Number |
| --- | ---: |
| `EditSetup` | 0x53881CA1 |
| `EditLayout` | 0x50E76507 |
| `RemoveScreen` | 0x5E0A49A2 |
| `Close` | 0x5DF58927 |

### halo.ScreenOption

| Value | Number |
| --- | ---: |
| `AddScreen` | 0x51DA5E57 |
| `MergeScreens` | 0x54B3A187 |
| `SplitScreens` | 0x50EFD35E |

### halo.ScriptConsoleOutputStyle

| Value | Number |
| --- | ---: |
| `Input` | 0x5AA92BE9 |
| `Output` | 0x5DAC889F |
| `Error` | 0x5C84D5D5 |

### halo.ScrollPanelFocusMovement

| Value | Number |
| --- | ---: |
| `BorderMovement` | 0x5C2A4B43 |
| `RelativeToContent` | 0x59432E5E |
| `None` | 0x59EAE9F9 |

### halo.SectorProjectPhase

| Value | Number |
| --- | ---: |
| `ProjectRunning` | 0x50A12070 |
| `ProjectCooldown` | 0x5C4C8FEB |
| `ProjectCompleted` | 0x53344ECF |
| `EventPreparation` | 0x5B4EE2E3 |
| `EventRunning` | 0x5CA442E3 |
| `EventCooldown` | 0x5B031302 |

### halo.SectorProjectResourceState

| Value | Number |
| --- | ---: |
| `Inactive` | 0x5A7C21D3 |
| `NotDelivered` | 0x5BEA4A3E |
| `Delivering` | 0x55785C12 |
| `Delivered` | 0x5CC783F0 |

### halo.SessionConnectivity

| Value | Number |
| --- | ---: |
| `Normal` | 0x56C556BA |
| `Bad` | 0x5F76004C |
| `Extreme` | 0x5ED81CA7 |

### halo.Shapes

| Value | Number |
| --- | ---: |
| `Square` | 0x55291EEA |
| `Circle` | 0x5EC15720 |
| `Triangle` | 0x5D551EC0 |

### halo.ShipModulesSlotType

| Value | Number |
| --- | ---: |
| `Military` | 0x52146C96 |
| `Civilian` | 0x583D12F7 |
| `Cargo` | 0x509500F5 |
| `CargoOrModule` | 0x54FE6FB2 |

### halo.ShipModuleType

| Value | Number |
| --- | ---: |
| `Military` | 0x541D3AB7 |
| `Civillian` | 0x54C75971 |

### halo.ShipStates

| Value | Number |
| --- | ---: |
| `Invalid` | 0x546830E1 |
| `Idle` | 0x5DEB3C0B |
| `Move` | 0x51CB9462 |
| `MoveSession` | 0x5D0B901D |
| `Trade` | 0x5550A78A |
| `Escourt` | 0x5A739184 |
| `Patrol` | 0x5F003EE8 |
| `Attack` | 0x5D6B8517 |

### halo.ShipStatesA7

| Value | Number |
| --- | ---: |
| `Invalid` | 0x546830E1 |
| `Idle` | 0x5DEB3C0B |
| `Patrol` | 0x5A739184 |
| `TradeRoute` | 0x5550A78A |
| `Expedition` | 0x58408FB4 |
| `LeavingSession` | 0x5FBB0C95 |
| `OnSale` | 0x5195A504 |
| `Charter` | 0x5D0993A5 |
| `UnderAttack` | 0x5F997107 |
| `Escorting` | 0x5715A07E |
| `TradeRoutePaused` | 0x52E447C5 |
| `None` | 0x59B9D380 |
| `Moving` | 0x51CB9462 |
| `DivingAreaFound` | 0x559F3172 |
| `DivingInProgress` | 0x53666923 |
| `AirDropping` | 0x58FF7800 |
| `TargetLost` | 0x5973EBDA |

### halo.ShipType

| Value | Number |
| --- | ---: |
| `Civilian` | 0x50AF4D03 |
| `Military` | 0x579469C1 |
| `Custom` | 0x58DD9741 |

### halo.ShopCardState

| Value | Number |
| --- | ---: |
| `None` | 0x5CB9E63D |
| `ReleasedOwned` | 0x56A5D8DE |
| `ReleasedNotOwned` | 0x5982CCE0 |
| `UpcomingOwned` | 0x52E9DAD4 |
| `UpcomingNotOwned` | 0x502F37E5 |

### halo.ShopCardType

| Value | Number |
| --- | ---: |
| `None` | 0x5093C0AD |
| `Bundle` | 0x5C34FBBD |
| `DLC` | 0x55934747 |
| `Cosmetic` | 0x5FD9E5D4 |

### halo.SlotBuildingType

| Value | Number |
| --- | ---: |
| `River` | 0x57E9A879 |
| `Mountain` | 0x5BA357F0 |
| `Marsh` | 0x5D7F9FF2 |

### halo.Sound_ActionType

| Value | Number |
| --- | ---: |
| `invalid` | 0x51B256C8 |
| `Affirmative` | 0x5F945556 |
| `Cancel` | 0x5666BC8D |
| `Delete` | 0x54F2ECDB |

### halo.SplendourRank

| Value | Number |
| --- | ---: |
| `None` | 0x517911D0 |
| `Bronze` | 0x5DEA970B |
| `Silver` | 0x5FD4CAC8 |
| `Gold` | 0x5FF7BA96 |
| `Maximum` | 0x52B39B1E |

### halo.StaticHelpContentPages

| Value | Number |
| --- | ---: |
| `DocklandsExportIntro` | 0x50D34CA7 |
| `DocklandsExportContracts` | 0x59C4C653 |
| `DocklandsExportContractsPyramid` | 0x5813D3D8 |
| `DocklandsExportContractsQualityLevel` | 0x58442349 |
| `DocklandsExportFulfillContracts` | 0x59A83C2E |
| `DocklandsExportUnlockModules` | 0x55E8396F |
| `TouristSeasonTourists` | 0x5BC21128 |
| `TouristSeasonHotels_1` | 0x57F1D932 |
| `TouristSeasonHotels_2` | 0x528D9DDF |
| `TouristSeasonBuses_1` | 0x54B91A0A |
| `TouristSeasonBuses_2` | 0x5C592A1F |
| `TouristSeasonVenues` | 0x52C19CDC |
| `TouristSeasonOrchards` | 0x58F48304 |
| `TouristSeasonChemicalPlants` | 0x5EDD8DA3 |
| `TouristSeasonRecipeBooks` | 0x53B534CF |
| `TouristSeasonIronTower` | 0x529A897D |
| `HighLifeSkyscrapers` | 0x5910545E |
| `HighLifePanoramaBenefits` | 0x5C7A1339 |
| `HighLifePanoramaRadius` | 0x53A85978 |
| `HighLifePanoramaCalculation` | 0x50E9A282 |
| `HighLifeAssemblyLines` | 0x5801CE75 |
| `HighLifeArtisansWorkshops` | 0x56A001E3 |
| `HighLifeOrchards` | 0x5AA461B0 |
| `HighLifeChemicalPlants` | 0x50743B4F |
| `HighLifeShoppingArcades` | 0x506EDDCB |
| `HighLifeRecipes` | 0x5DB12B6B |
| `HighLifeSkylineTower` | 0x56108F64 |
| `GreenGameJamEcoSystem` | 0x587D7DA9 |
| `GreenGameJamSoilQuality` | 0x539C5361 |
| `GreenGameJamAirQuality` | 0x5CEB2D09 |
| `GreenGameJamWaterQuality` | 0x5AE8352A |
| `GreenGameJamNonRenewableResources` | 0x528CC3F1 |
| `GreenGameJamRuinsOfXultuna` | 0x5EB5E0A8 |
| `SeedsOfChangeHacienda` | 0x5F28B1B7 |
| `SeedsOfChangeRecipes` | 0x54AD860D |
| `SeedsOfChangeFertiliser` | 0x5AC9D52F |
| `SeasonsOfSilver_Seasons` | 0x54532BBB |
| `SeasonsOfSilver_Silver` | 0x510E4C12 |
| `ScenariosIntro` | 0x583D6125 |
| `EmpireOfTheSkies_Post_Intro` | 0x5CC695E8 |
| `EmpireOfTheSkies_Post_GatherMail` | 0x503C9E66 |
| `EmpireOfTheSkies_Post_GatherMail_Scholars` | 0x5E419232 |
| `EmpireOfTheSkies_Post_AirMailRoute` | 0x5E302F2C |
| `EmpireOfTheSkies_ItemTransfer` | 0x57BC28AB |
| `EmpireOfTheSkies_War_Intro` | 0x5AEF77B4 |
| `EmpireOfTheSkies_War_Defense` | 0x54117029 |
| `EmpireOfTheSkies_War_Drops_Intro` | 0x56EE8F9E |
| `EmpireOfTheSkies_War_Drops_Action` | 0x5B8C219D |
| `EmpireOfTheSkies_War_DropFlow` | 0x5475F13E |
| `ClashOfCouriers_Intro` | 0x5362E274 |
| `ClashOfCouriers_StampsCharters` | 0x5160BA2C |
| `ClashOfCouriers_Competitors` | 0x57CD5AB8 |
| `General_Lifestyle` | 0x5467D65B |
| `HowToBuild_ConstructionMenu` | 0x58F79855 |
| `HowToBuild_Ornaments` | 0x55DE3952 |
| `HowToBuild_ConstructionMaterial` | 0x56313F85 |
| `HowToBuild_Streets` | 0x51FF22EE |
| `HowToBuild_StreetRange` | 0x5F5B12D7 |
| `HowToBuild_BlueprintMode` | 0x590C5D3A |
| `HowToBuild_ConstructingBlueprints` | 0x518A9076 |
| `HowToBuild_Tools` | 0x5D20C396 |
| `HowToBuild_ContextualCommands` | 0x5D2EBADE |
| `HowToBuild_Ruins` | 0x576752B5 |
| `TradingPosts_IslandStorage` | 0x5797BC15 |
| `TradingPosts_StorageCapacity` | 0x50941188 |
| `TradingPosts_LoadingRamps` | 0x58AF67C9 |
| `TradingPosts_Piers` | 0x565D6752 |
| `MetaResources_Coins` | 0x54D37368 |
| `MetaResources_GameOver` | 0x5085F6D0 |
| `MetaResources_Influence` | 0x5FEF6266 |
| `MetaResources_InfluenceSources` | 0x52B85687 |
| `Residents_BasicNeeds` | 0x59F5F45D |
| `Residents_UpgradingResidences` | 0x5A79B9F1 |
| `Residents_LuxuryNeeds` | 0x54870C5B |
| `Residents_Happiness` | 0x5CA08924 |
| `Residents_UnlockingNeeds` | 0x5CF94F36 |
| `Residents_PausingNeeds` | 0x5FF6E1F2 |
| `Residents_Workforce` | 0x513D18BA |
| `Residents_WorkforceShortage` | 0x524D2E35 |
| `Residents_CommuterPiers` | 0x5D76ECDB |
| `Residents_Festivals` | 0x53AC991E |
| `Production_InputOutput` | 0x59E2BB60 |
| `Production_Productivity` | 0x5BAA2B7C |
| `Production_BonusProductivity` | 0x5A56027E |
| `Production_ProcessingTime` | 0x5F11E091 |
| `Production_TransportCarts` | 0x554B32C7 |
| `Production_TransportCartsCapacity` | 0x5EA15294 |
| `Production_DistributionOfGoods` | 0x58F5269F |
| `Production_AnimalFarms` | 0x51FA0705 |
| `Production_CropFarms` | 0x576E3218 |
| `Production_ForestryBuildings` | 0x5CA93AF2 |
| `Production_CoastalBuildings` | 0x5C6C8A1F |
| `Production_SlotBuildings` | 0x5B2BF25D |
| `Production_WorkingConditions` | 0x59280846 |
| `PublicServices_PublicServices` | 0x5E1F3780 |
| `Incidents_Incidents` | 0x50B29AA3 |
| `Incidents_CityInstitutions` | 0x519EB329 |
| `Islands_FertilitiesDeposits` | 0x5991974C |
| `Islands_SettlingIslands` | 0x52D93732 |
| `Islands_Minimap` | 0x5A5E9B24 |
| `Islands_RegionMap` | 0x56B469D2 |
| `Islands_Worldmap` | 0x5ACD98A0 |
| `Islands_IslandShares` | 0x518B1D7E |
| `Islands_HostileTakeover` | 0x55651FE8 |
| `Ships_ShipTypes` | 0x510BBBC9 |
| `Ships_ShipTasks` | 0x57905870 |
| `Ships_ShipMenu` | 0x505085F0 |
| `Ships_TransferringGoods` | 0x594C291F |
| `Ships_NavalCombat` | 0x57F42C3E |
| `Ships_Stances` | 0x587358C6 |
| `Ships_HarbourDefenses` | 0x521EF873 |
| `Ships_ShipItems` | 0x5BD504F9 |
| `Ships_IslandWar` | 0x5F03CE4C |
| `Ships_MilitaryTakeover` | 0x5E5FA8D3 |
| `Ships_Shipyards` | 0x59EF3044 |
| `Items_ItemTypes` | 0x506920AE |
| `Items_ItemSources` | 0x5D8A4E0D |
| `Attractiveness_Attractiveness` | 0x5FD512EC |
| `Attractiveness_PublicMooring` | 0x525E28AC |
| `Attractiveness_VisitorsSpecialists` | 0x551F5193 |
| `Attractiveness_CulturalBuildings` | 0x54D2ED54 |
| `Attractiveness_CultureSets` | 0x54FEF6DA |
| `Trading_ActiveTrade` | 0x5AE66A51 |
| `Trading_PassiveTrade` | 0x5B3F83CC |
| `Trading_CharterRoutes` | 0x54DC1F19 |
| `Trading_TradeRoutes` | 0x5741CB3E |
| `Trading_TradeRoutesExample` | 0x55AF0678 |
| `Trading_Advanced` | 0x5BC3C7BD |
| `Trading_Trousbleshooting` | 0x50CA2943 |
| `Trading_OilRoutes` | 0x59C44F77 |
| `Diplomacy_Reputation` | 0x57E3F030 |
| `Diplomacy_Actions` | 0x575EF6B4 |
| `Diplomacy_Treaties` | 0x56ED26EA |
| `Diplomacy_Comparison` | 0x5F337FFE |
| `Rivals_Rivals` | 0x5607A0BA |
| `Rivals_Traders` | 0x5B86A58D |
| `Rivals_Pirates` | 0x5CBFE340 |
| `Electricity_Electricity` | 0x56CD391A |
| `Newspaper_Newspaper` | 0x55598EDC |
| `Newspaper_Propaganda` | 0x56D38916 |
| `Quests_Quests` | 0x579E0D1E |
| `Quests_Questtracker` | 0x5D7659E8 |
| `Expeditions_Expeditions` | 0x50EAD43D |
| `Expeditions_Preparation` | 0x5FE4451A |
| `Expeditions_Events` | 0x54261320 |
| `WorldsFair_WorldsFair` | 0x5C602C21 |
| `Statistics_Production` | 0x524041F7 |
| `Statistics_Storage` | 0x573A2F73 |
| `Statistics_Finance` | 0x545B1D31 |
| `Statistics_Population` | 0x5C34F6BF |
| `Statistics_Items` | 0x5B8ACEDB |
| `Misc_Archive` | 0x515EC199 |
| `NWRising_Electricity` | 0x5DC2F035 |
| `NWRising_AdvCityInstitutions` | 0x51B69EDF |
| `NWRising_Stadium` | 0x5F78739A |
| `NWRising_SambaCinema` | 0x5F49DE3A |
| `NWRising_Beach` | 0x53241918 |
| `PrideAndPeddlers_Intro` | 0x55F2244A |
| `PrideAndPeddlers_Trading` | 0x5CBF4093 |
| `PrideAndPeddlers_HighsLows` | 0x5AAC476C |
| `PrideAndPeddlers_BlackMarket` | 0x543C5E2D |

### halo.StatisticsTendencyState

| Value | Number |
| --- | ---: |
| `Invalid` | 0x586D9506 |
| `Positive` | 0x52865B5C |
| `Neutral` | 0x5C3E1928 |
| `Negative` | 0x51764032 |

### halo.Style_DS

| Value | Number |
| --- | ---: |
| `S1` | 0x56E2BA85 |
| `S2` | 0x58C1E0FF |
| `S3` | 0x5CB5BC27 |

### halo.SubtitlesColors

| Value | Number |
| --- | ---: |
| `Blue` | 0x579DFA10 |
| `Red` | 0x55C39FA1 |
| `PastelGreen` | 0x530DFBA8 |
| `Yellow` | 0x53C77F10 |
| `Teal` | 0x51481409 |
| `Orange` | 0x553EE1C7 |
| `Purple` | 0x5B3489DB |
| `Lime` | 0x526EDA69 |
| `Cyan` | 0x5C338DC3 |
| `Pink` | 0x5536FA44 |
| `Beige` | 0x53967F6F |

### halo.SubtitlesSize

| Value | Number |
| --- | ---: |
| `SizeMinus1` | 0x540CFD7F |
| `Default` | 0x5C00B7BA |
| `Size1` | 0x51CCE15B |
| `Size2` | 0x523B2A74 |

### halo.TabLayout

| Value | Number |
| --- | ---: |
| `Horizontal` | 0x56F81F9B |
| `Vertical` | 0x5F310CAA |

### halo.TabStyle

| Value | Number |
| --- | ---: |
| `Tabs` | 0x53AFE7F6 |
| `Filters` | 0x5B1DD7CD |

### halo.TechCategoryType

| Value | Number |
| --- | ---: |
| `Default` | 0x5FADE3A7 |
| `Economic` | 0x570BF930 |
| `Civic` | 0x5B5A1C58 |
| `Military` | 0x5E48FFD5 |
| `RepeatableTech` | 0x56AF08E5 |
| `DLC01` | 0x5A5DF441 |
| `DLC02` | 0x5B81C3DD |
| `DLC03` | 0x54FD36D5 |

### halo.TechItemButtonStates

| Value | Number |
| --- | ---: |
| `IsHidden` | 0x5EA6E692 |
| `IsLocked` | 0x598E8A9B |
| `IsResearchable` | 0x572275CA |
| `IsResearched` | 0x5D43D7F4 |
| `InResearchProgress` | 0x574F6204 |
| `ResearchProgressStopped` | 0x5E8A045C |

### halo.TechItemCategoryColor

| Value | Number |
| --- | ---: |
| `NoColor` | 0x5CD32652 |
| `Blue` | 0x52ABCCA9 |
| `Purple` | 0x5F06EF49 |
| `Green` | 0x5B7D23AD |
| `RustRed` | 0x5CE5B0E5 |
| `Brown` | 0x57F55B8F |
| `Yellow` | 0x5693AD06 |

### halo.TechItemConnectionType

| Value | Number |
| --- | ---: |
| `IsHidden` | 0x59F45AFF |
| `IsVisible` | 0x545C7511 |
| `IsLocked` | 0x516AD7F0 |
| `FullConnection` | 0x5AB45527 |
| `InResearchProgress` | 0x5F97D280 |
| `InQueue` | 0x55A2AC91 |

### halo.TechItemGateStates

| Value | Number |
| --- | ---: |
| `IsHidden` | 0x5E42BE3E |
| `IsLocked` | 0x53FFA435 |
| `IsUnlocked` | 0x5AB7C9A5 |

### halo.TechtreeItemType

| Value | Number |
| --- | ---: |
| `TechItem` | 0x5D7DE2BD |
| `SubGroupLabel` | 0x55CD7FA2 |
| `TechItemGate` | 0x55223A7E |
| `Unloaded` | 0x554125FC |

### halo.TextAlignment

| Value | Number |
| --- | ---: |
| `LeftAligned` | 0x574DDD5F |
| `CentreAligned` | 0x51C3FE2F |
| `RightAligned` | 0x51CC4550 |

### halo.TextInput_Interaction

| Value | Number |
| --- | ---: |
| `None` | 0x544830EA |
| `IconOnly` | 0x507B176D |
| `Icon_ClearButton` | 0x50131B33 |

### halo.TextPopupType

| Value | Number |
| --- | ---: |
| `Invalid` | 0x55B54CC6 |
| `Image` | 0x5B1D9DDD |
| `ImageFullscreen` | 0x542C9D4B |
| `ManxMap` | 0x53F68373 |
| `Letter01` | 0x57A7B68F |
| `ScrollHorizontal01` | 0x5EBE6ABA |
| `ScrollVertical01` | 0x5D2E647D |
| `ScrollVertical02` | 0x5A2C18F8 |

### halo.TextStyle_DS

| Value | Number |
| --- | ---: |
| `H01` | 0x509A268B |
| `H02` | 0x597AD296 |
| `H03` | 0x5DB56101 |
| `H1` | 0x548FA103 |
| `H2` | 0x5776A110 |
| `H3` | 0x5F16C35B |
| `H4` | 0x54489C6E |
| `H5` | 0x5D2A222D |
| `H6` | 0x58A84E3C |
| `H7` | 0x51C0F313 |
| `H8` | 0x51AB8FCA |
| `H9` | 0x5C375C8A |
| `B0` | 0x583E0E6A |
| `B1` | 0x5B0D4153 |
| `B2` | 0x58F3E45C |
| `B3` | 0x5E81E14A |
| `B4` | 0x5A69C5AD |
| `B5` | 0x52D82A54 |
| `B6` | 0x50895429 |
| `F1` | 0x5DD56F5A |

### halo.Textures_BtnCircle

| Value | Number |
| --- | ---: |
| `Circle_40` | 0x52474957 |
| `CIrcle_60` | 0x51FFACDD |
| `CIrcle_80` | 0x52346AB7 |
| `CIrcle_100` | 0x5C5E188A |

### halo.TitleNewsState

| Value | Number |
| --- | ---: |
| `Invalid` | 0x53C3E6A0 |
| `Loading` | 0x5506F95A |
| `Failed` | 0x5A5A87F4 |
| `NoEntry` | 0x5FE8F863 |
| `Visible` | 0x5D620C84 |

### halo.TO_BE_DELETED_Decoration_Corners

| Value | Number |
| --- | ---: |
| `Top_Left` | 0x563EA030 |
| `Top_Right` | 0x597DE68A |
| `Bottom_Left` | 0x54C91FE9 |
| `Bottom_Right` | 0x59FF03A5 |

### halo.TradeRouteSectorProjectPhaseState

| Value | Number |
| --- | ---: |
| `Invalid` | 0x51236ECD |
| `InProgress` | 0x51C5D341 |
| `HasCooldown` | 0x55C3BBE8 |

### halo.TradeRouteShipState

| Value | Number |
| --- | ---: |
| `None` | 0x5B5174DB |
| `HasWarning` | 0x5DA80277 |
| `LostShip` | 0x56CDA29C |
| `IsPaused` | 0x521B0C4F |
| `HasError` | 0x5575E31E |

### halo.TradeRouteType

| Value | Number |
| --- | ---: |
| `Invalid` | 0x51A76351 |
| `SectorProject` | 0x587FDD30 |
| `TimeChallenge` | 0x57AFAD8C |

### halo.TradeRouteWarningState

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5DA18E99 |
| `Procced` | 0x546F4F60 |
| `Error` | 0x5ACAC1AA |
| `Warning` | 0x5D425ACD |
| `Hint` | 0x589AFEEC |

### halo.TutorialComponentMode

| Value | Number |
| --- | ---: |
| `AutoDetectEvents` | 0x52917CE8 |
| `Manual` | 0x58544A0D |

### halo.TutorialUiCategory

| Value | Number |
| --- | ---: |
| `Invalid` | 0x597D764A |
| `ActiveTrade` | 0x55469BF3 |
| `ConstructionMenu` | 0x5CF336BD |
| `ConstructionMenuPins` | 0x52329F95 |
| `Diplomacy` | 0x51CA7FE1 |
| `FeatureBar` | 0x57AA7B69 |
| `HUDGovernorBar` | 0x52788A4E |
| `HUDMinimap` | 0x5834B681 |
| `InfoTip` | 0x58BB9C4C |
| `OMBlueprint` | 0x5D2D002F |
| `OMCityInstitution` | 0x5DDC1DD7 |
| `OMGovernorVilla` | 0x57EDEC20 |
| `OMKontor` | 0x51992EA7 |
| `OMMonumentEvent` | 0x560FD7FC |
| `OMProduction` | 0x5D6FD31C |
| `OMResidence` | 0x547681D3 |
| `OMRecruitment` | 0x57FFCBFD |
| `OMSettleIsland` | 0x5A282215 |
| `OMShip` | 0x55965DE4 |
| `OMWarehouse` | 0x56AA9A89 |
| `OMRuin` | 0x599D1B30 |
| `Prestige` | 0x5360359C |
| `QuickMenu` | 0x5DB18CE4 |
| `QuickNavigationMap` | 0x5244EAC0 |
| `SessionButtonPrompt` | 0x579770C0 |
| `Religion` | 0x5B1DBA86 |
| `Reputation` | 0x5A745B2D |
| `TechTree` | 0x5630C01A |
| `TradeRoutes` | 0x5BF09911 |
| `TransferGoods` | 0x5AEDEB0D |
| `UIPlayground` | 0x5D87EE85 |

### halo.UIPG_Ben_HealthStates

| Value | Number |
| --- | ---: |
| `Healthy` | 0x5F3414A5 |
| `Wounded` | 0x56BF216B |
| `Dying` | 0x50AD8038 |
| `Dead` | 0x576CCDA9 |

### halo.UIPG_Ben_ShipTypes

| Value | Number |
| --- | ---: |
| `Flagship` | 0x5050F649 |
| `Schooner` | 0x547CE018 |
| `Gunboat` | 0x58F044BA |
| `Liner` | 0x5767E468 |
| `Frigate` | 0x5754BCF6 |
| `Clipper` | 0x5FB5BDCF |
| `GreatEastern` | 0x5E5F77DD |
| `Collier` | 0x5256B70F |
| `Submarine` | 0x5A6F74C3 |

### halo.UIScaling_Input

| Value | Number |
| --- | ---: |
| `Scale_1` | 0x59387D3B |
| `Base0` | 0x5875E9BB |
| `Scale1` | 0x5E4C778D |
| `Scale4` | 0x5400FAF6 |
| `Scale5` | 0x51DAF644 |
| `Scale6` | 0x533C251C |

### halo.UnitBannerType

| Value | Number |
| --- | ---: |
| `Stationary` | 0x5F7B78F1 |
| `Dynamic` | 0x5F65170E |
| `CaptureBuilding` | 0x58408C61 |

### halo.UnitStates

| Value | Number |
| --- | ---: |
| `Invalid` | 0x546830E1 |
| `Idle` | 0x5DEB3C0B |
| `Move` | 0x51CB9462 |
| `MoveFormation` | 0x5D0B901D |
| `Escourt` | 0x5A739184 |
| `Patrol` | 0x5F003EE8 |
| `OnShip` | 0x5550A78A |
| `Encamped` | 0x5D1F9C1D |

### halo.UnitType

| Value | Number |
| --- | ---: |
| `Ship_OM` | 0x58199562 |
| `Ship_Generic` | 0x5D84D3B7 |
| `LandUnit_OM` | 0x5BE83D11 |
| `LandUnit_OM_Camp` | 0x5F9053C4 |
| `LandUnit_OM_RestingCamp` | 0x5D1D7887 |
| `Group_OM` | 0x5DE652EF |

### halo.UplayPresence

| Value | Number |
| --- | ---: |
| `Ingame` | 0x5F5F727E |
| `Online` | 0x53CB4E03 |
| `Away` | 0x509A44CB |
| `Offline` | 0x591B611B |
| `OnlineAnno` | 0x5897545A |

### halo.VisualHierarchy

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5A4BA4DC |
| `Parent` | 0x5447E503 |
| `Child` | 0x51E26045 |

### halo.WarDeclarationStrengthComparison

| Value | Number |
| --- | ---: |
| `Better` | 0x53217ECC |
| `Same` | 0x5E1F5136 |
| `Worse` | 0x5F8EDD31 |

### halo.WarDeclarationWarTypes

| Value | Number |
| --- | ---: |
| `Default` | 0x541A7D02 |
| `Feud` | 0x5BA0AAF5 |
| `War` | 0x5F42CFC3 |

### halo.WarningStates

| Value | Number |
| --- | ---: |
| `Default` | 0x5C107F2A |
| `Warning` | 0x564075D6 |
| `Error` | 0x5D14F595 |
| `Complete` | 0x52E26940 |

### halo.WarningStateSettlementRights

| Value | Number |
| --- | ---: |
| `NoWarning` | 0x57F745E8 |
| `BancruptcyWarning` | 0x55DD73FD |
| `RebellionActive` | 0x52C63C38 |
| `Campaign` | 0x5FB017C1 |

### halo.WarningType

| Value | Number |
| --- | ---: |
| `None` | 0x5BCA79DF |
| `Minor` | 0x535366AF |
| `Major` | 0x540C3899 |

### halo.WaterConsumptionStatus

| Value | Number |
| --- | ---: |
| `Invalid` | 0x5B076CD5 |
| `Active` | 0x5055A6EC |
| `Paused` | 0x555AD1ED |
| `WaterMissing` | 0x55627120 |
| `NotConnected` | 0x58D5CB4B |

### halo.WaterConsumptionType

| Value | Number |
| --- | ---: |
| `None` | 0x5B0F8346 |
| `Optional` | 0x5687ABF8 |
| `Mandatory` | 0x542976C0 |

### halo.ZoomControllerCameraMovement

| Value | Number |
| --- | ---: |
| `RelativeToZoom` | 0x51DE973C |
| `Centered` | 0x59C83AAB |

### halo.ZoomControllerGamepadStyle

| Value | Number |
| --- | ---: |
| `Default` | 0x5F4BB77C |
| `Minimap` | 0x546FFE7B |

See also: [Anno 117 Lua interface](lua-api.md), [File formats](README.md).
