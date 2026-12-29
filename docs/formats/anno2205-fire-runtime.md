# Fire runtime: how Anno 2205 plays its interface

This page describes how the game starts, loads and drives the Flash movies of its interface. It is read from the
ActionScript of the 82 code blocks (`feuabcread`, `feuabcops`, `feuabcsim`, `feuscreens`). Where a mark says so, it
states the game's rules. The format is [`anno2205-fire-movie-format.md`](anno2205-fire-movie-format.md).

Marks: **[R]** the game's rule, not yet seen in a run; **[I]** inferred; **[open]** not known yet. Unmarked statements
were read from the movies. Counts of calls and listeners are **per class of the menu controller's movie**
(`ui_release.feu` carries every screen class once: 394 classes, 496 `ExternalInterface.call` sites of which 97 are
`GetData`). The 82 movies repeat the library, so a count over all movies is much larger (5,982 `GetData` call sites,
30,869 call sites in all).

None of this is seen running in the game yet.

## The pieces

- **The game** (the program) hosts the movies in Fire, its Flash player. It owns the data (what the interface shows),
  the text database, the sounds, the pictures and the input, and it answers the movies' calls.
- **`ui_release.feu`** is the one movie that runs the interface. Its document class `Main` (over `player.PlayerSkeleton`)
  owns the `MenuController`, which loads every other movie and creates the screens from them.
- **A screen** is a class (`menu.TitleScreen`) wrapped around the loaded movie's content. It is also a **frame**, a name
  the game knows it by: the screen class's name without its package, and for a generated one without `Frame`
  (`TitleScreenFrameBase` is the base of `TitleScreen`, and the frame is `TitleScreen`) [R].
- **The component library** (`fire.core`, `fire.ui`, `components`, `utils`): `Component`, `InteractiveComponent`,
  `FocusableComponent`, buttons, sliders, lists, text areas, combo boxes, video player and image loader. Every movie
  carries its own copy.

## Boot

1. The game starts with `ui_epilepsy_warning.feu`. When that movie reports `TitleLoaded`, the game loads
   `ui_release.feu` [R].
2. `Main` waits for `ADDED_TO_STAGE`. It then creates the keyboard focus controller, the `MenuController`, the colour
   manager and the drag-and-drop manager, listens to the engine's events (below) and loads the layout movie
   (`LAYOUT_MOVIE`) with a `Loader`. The layout and layout configuration are on the ActionScript side [R]. When the
   layouts are in, `Main` calls `Common.LayoutsLoaded` (after `OnScreenViewLoaded` [I]). The game answers with the engine
   event `InitLayout {loadAllMenus}` [R].
3. `MenuController.Init` gets the layouts and the root movie, builds the list of every screen's name from its own table
   (80 rows, 103 screen classes; the table is below) and calls `PlayerFrameList` with the names. **A movie must call
   `PlayerFrameList` with its frames' names before the game can bind them** [R]. With `loadAllMenus`, all 80 rows are
   queued. Otherwise only rows 0, 1 and 6 (`icon_library.feu`, `icon_library2.feu`, `dark_overlay.feu`) are queued, and
   the rest later, on demand (a `Load` event for a screen that isn't loaded queues its row).
4. `LoadNextMenu` takes a row from the queue and loads the movie named in it with a `Loader`, one at a time. The
   application domain is the current one, so the library classes are shared. When the movie is loaded (`OnSubMenuLoaded`,
   `OnMenuLoaded`), the controller constructs every screen class of the row with the loaded content
   (`new ScreenClass(content)`), keeps it in the row, places it by its layout, and calls the game: `Loaded` with its
   frame name.
5. `Common.initialized`: the game answers with `SetGlobalVar {varKey "version", varValue}` with a version value [R].

## A screen's life

| Step | Who | What |
|---|---|---|
| `Load` | game | the screen is shown for the first time: `OnLoadMenu` finds the screen of that frame name. If it exists, the controller calls `Loaded`. If not, its row is queued |
| `Create` | game | after `Loaded`: `OnCreateMenu` calls the screen's `Create()` (the generated base sets every field to its default) and then calls `ASInit` |
| `InvalidateData` | game | data changed: the screen's `Invalidate()` runs. It calls `GetData` and hands the answer to `UpdateGameData` |
| `Visibility {visibility}` | game | show or hide (`OnSetMenuVisibility` sets the screen's `Visibility`, which calls `OnShow` / `OnHide` [I]); only the last pending value is kept [R] |
| `Extent {x, y}`, `Position3D {PositionX, PositionY}` | game | the screen's size and the 3D anchor of a menu that follows an object |
| clicks, selections | movie | the screen calls its callback (below) |

Every frame accepts `ASInit`, `Loaded`, `Show`, `Hide` and `OnVisiblityComplete` (sic: the game's spelling), plus three
more that no movie calls, and its own [R]. The events carry `menu`, the frame name. The game queues events sent before
the movie has loaded [R].

## The three channels

All traffic between the movies and the game is one of three kinds. The first two start in the movie, the third in the
game.

### 1. `GetData`: the game's data in

`ExternalInterface.call(<frame name>, "GetData")` returns an object [R]:

- It carries **only the fields that changed since the last call**, and the movie merges them into what it has [R].
- Fixed-point numbers travel as the stored integer over 4096 [R]. Texts arrive already resolved to strings (the game
  looked up the text ID) [R]. Lists arrive as arrays of objects, **only the changed elements**, with the removed ones
  reported [R]. Objects may nest.
- Some names are 3D portrait render targets, not pictures [I].

The movie reads it in the screen's `UpdateGameData(data)`. A **generated frame** (`toolone.GeneratedFrames.<Frame>FrameBase`)
reads each field by its name, converts it and passes it to its own `Set_<Field>`. Its `Create` first sets a default for
each. The screen class then overrides `UpdateGameData` to read further fields straight off the object and lay out.
The library has 18 generated frames (16 with a field list). The table lists their fields (name, then the conversion the
frame applies; `Object` fields are nested objects or arrays):

| Frame | Screen class | Fields | `GetData` fields set by the generated frame (name: conversion) |
|---|---|---|---|
| `DifficultyUpgrade` | `menu.CorporationCreation.DifficultyUpgrade` | 11 | `NewSettings`: Object, `UpgradeableSettings`: Object, `DescriptionTexts`: Object, `DifficultyThresholds`: Object, `StaticConfiguration`: Object, `CanConfirm`: Boolean, `DifficultyPointPercentage`: Number, `ShowVeteranDetails`: Boolean, `ShowBigFiveDetails`: Boolean, `ShowFrontiersDetails`: Boolean, `CorporationLogo`: String |
| `EconomicDominance` | `menu.EconomicDominance` | 2 | `DominanceComponents`: Object, `DominanceThresholdInfotip`: int |
| `EconomicEspionage` | `menu.EconomicEspionage` | 10 | `CorporationInfos`: Object, `ActionInfos`: Object, `SelectedCorporationInfo`: Object, `CreditsIcon`: String, `BalanceIcon`: String, `InfluenceIcon`: String, `EconomyStateIcon`: String, `SelectedIndex`: int, `LastActionSuccess`: Boolean, `EconomyInfoTipGUID`: int |
| `EconomicShares` | `menu.EconomicShares` | 1 | `CorporationInfos`: Object |
| `EconomicWarfare` | `menu.EconomicWarfare` | 4 | `SelectedPage`: int, `ShareMarketTitle`: String, `EspionageTitle`: String, `IndustryDominanceTitle`: String |
| `EndgameActivation` | `menu.EndgameActivation` | 2 | `SlideShowType`: int, `AcceptButtonText`: String |
| `GameOverScreen` | `menu.GameOverScreen` | 2 | `SubHeadline`: String, `Content`: String |
| `Globalbar` | `menu.Globalbar` | 23 | `StaticConfiguration`: Object, `IsSessionReady`: Boolean, `TitleVisibility`: int, `IsLoading`: Boolean, `IsLoadingFinished`: Boolean, `LoadingTitle`: String, `LoadedTitle`: String, `StrategicViewUnlocked`: Boolean, `IsNotificationAvailable`: Boolean, `IsNotificationHightlighted`: Boolean, `CorporationLevel`: int, `CorporationLogo`: String, `CorporationDifficultyLogo`: String, `EconomicWarfareTooltip`: int, `EconomicWarfareEnabled`: Boolean, `IsOrbitDLCOwned`: Boolean, `IsScienceAvailable`: Boolean, `IsScienceIntervalActive`: Boolean, `ScienceIntervalProgress`: Number, `TechTreeTooltipGUID`: int, `RocketTimerTooltipGUID`: int, `IsNextRocketSupplyInsufficient`: Boolean, `IsAnyScienceInactive`: Boolean |
| `NewsPopup` | `menu.NewsPopup` | 2 | `HideDontShowAgainCb`: Boolean, `LoadingComplete`: Boolean |
| `NonModalConfirmationPopup` | `menu.NonModalConfirmationPopup` | 4 | `ConfirmationDescription`: String, `PositiveButtonText`: String, `NegativeButtonText`: String, `WarningHeadlineText`: String |
| `ObjectmenuCentralTechUnit` | `menu.objectMenus.ObjectmenuCentralTechUnit` | 5 | `FrameConfiguration`: Object, `CanBeRevived`: Boolean, `IsRevived`: Boolean, `CurrentStage`: int, `ReactorsActiveInStage`: int |
| `ObjectmenuCentralTechUnitReactor` | `menu.objectMenus.ObjectmenuCentralTechUnitReactor` | 5 | `SpecialistsNeeded`: Object, `RepairCosts`: Object, `FrameConfiguration`: Object, `CanBeRepaired`: Boolean, `IsRepaired`: Boolean |
| `ObjectmenuSoldFactory` | `menu.objectMenus.ObjectmenuSoldFactory` | 15 | `CorporationName`: String, `CorporationColor`: int, `CorporationLogoID`: String, `ProductIcon`: String, `FactoryName`: String, `FactoryProductionCategory`: String, `OutputValue`: String, `StartPriceValue`: String, `InfluenceValue`: String, `OutputText`: String, `StartingBidText`: String, `InfluenceText`: String, `CreditsIconID`: String, `InfluenceIconID`: String, `AuctionState`: int |
| `ObjectmenuTrader` | `menu.objectMenus.ObjectmenuTrader` | 3 | `StaticConfiguration`: Object, `TradeEntryCount`: int, `RefreshTime`: String |
| `PopupSharesResult` | `menu.PopupSharesResult` | 6 | `HeadlineText`: String, `ContentText`: String, `ContentIcon`: String, `FooterIcon`: String, `FooterText`: String, `FooterColor`: int |
| `ScienceTree` | `menu.ScienceTree` | 5 | `ResearchAreaInfos`: Object, `TierInfos`: Object, `ResearchLinks`: Object, `StaticTreeConfiguration`: Object, `InfotipConfiguration`: Object |
| `SessionVehicleBar` | `menu.SessionVehicleBar` | 0 | (read in the screen's own `UpdateGameData`, below) |
| `TitleScreen` | `menu.TitleScreen` | 0 | (read in the screen's own `UpdateGameData`, below) |

The fields a screen's own `UpdateGameData` reads off the data directly (the frames that have no generated field list
read all their data this way):

| Screen class | Fields | Fields its own `UpdateGameData` reads off the data |
|---|---|---|
| `menu.CorporationCreation.DifficultyUpgrade` | 2 | `DifficultyPointPercentage`, `DifficultyThresholds` |
| `menu.EconomicWarfare` | 1 | `SelectedPage` |
| `menu.Globalbar` | 20 | `ConstructionWarning`, `CorporationDifficultyLogo`, `CorporationLevel`, `CorporationLogo`, `CreditsAdded`, `CurrentSelected`, `GlobalPopulationCount`, `GoodsWarning`, `IsDifficultyUpgradeSelected`, `IsLoading`, `LoadedTitle`, `LoadingFinished`, `LoadingProgress`, `LoadingTitle`, `MaintenanceWarning`, `Materials`, `MetaButtonToolTipGUID`, `PlayerResources`, `PublicBuildingWarning`, `StrategicViewUnlocked` |
| `menu.TitleScreen` | 16 | `CanContinue`, `CorporationDifficulty`, `CorporationIcon`, `CorporationLevel`, `CorporationName`, `CorporationTitle`, `DLCGUIDs`, `DLCIcons`, `DLCRequiredGUIDs`, `DLCRequiredIcons`, `DLCUnlocks`, `HasCorporation`, `HasLastCorporation`, `IsOnline`, `LogoVideoPathIntro`, `NewsItems` |

The defaults a generated frame sets in `Create` include text IDs (`Set_ProfileSelectionTooltip(7808)`). They are IDs of
the game's text database, resolved by the localisation below.

### 2. Callbacks and services: the movie's calls out

`ExternalInterface.call(<target>, <method>, <arguments...>)`. The first argument is either a **frame name**
(`this.Name` at 312 of the 496 call sites, `Name` at 36, and the variants `this.name`, `this.m_ParentName`,
`this.m_MessageTarget`, `this.m_ParentFrameName` for a component that reports to its screen's frame) or a **literal
name** (a service, or another frame called by its name: `Common` 51, `CursorManager` 6, `TooltipManager` 3, ...).
Facts from the game [R]:

- A callback is **queued** and runs on the game's side after the Flash call returns. It doesn't run during the call, and
  it returns nothing to the movie.
- Arguments are plain values, mostly none or one integer (a GUID or an index).
- The game has 101 frames, 315 registrations and 279 distinct names. 234 of them are frame callbacks (228 of a frame's
  own, 6 shared by all), matching the movies, and 17 registered names are called by no movie.
- `Common`, `CursorManager` (`setCursor`) and `TooltipManager` are **services**, not frames. The fullscreen-movie frame
  is `FullScreenMovie` (a frame of its own).
- `Common.playSound(guid)` takes a sound asset's GUID, which the game maps to a sound event on its interface sound
  object [R]. `Common.initColors()` returns the 45 ARGB integers of the interface colour table, in the order of the
  game's `GUIBalancing/Colors/TextColors` [I: the order].

The stack follower found what the movies call (the call sites per class of `ui_release.feu`). It left out `local2`-style
expressions it couldn't resolve.

**Frame callbacks** (the method name through a frame name). The movies' code calls 237 names through a frame name:
`ASInit`, `Loaded`, `OnVisiblityComplete` of the six shared ones, and the screens' own:

`Build`, `Button1`, `Button2`, `CheckCorporationName`, `CloseFrame`, `DeleteProfile`, `Demolish`, `DynamicTextureInit`, `EntryHighlighted`, `EntryOver`, `Eyedrop`, `LoadProfile`, `MouseOverBuilding`, `MouseOverGood`, `Move`, `MovieFinished`, `OnAbortQuest`, `OnAccept`, `OnAcceptClicked`, `OnAcceptQuest`, `OnActPageSelected`, `OnActionButtonClicked`, `OnActionClicked`, `OnActivate`, `OnAlignMap`, `OnAnimationEnded`, `OnApplyButtonClicked`, `OnBackButtonClicked`, `OnBackClicked`, `OnBuildMenuClicked`, `OnBuildingOverviewButtonClicked`, `OnButtonPressed`, `OnCallFleetClicked`, `OnCameraControl0`, `OnCameraControl1`, `OnCameraControl2`, `OnCameraControl3`, `OnCameraControl4`, `OnCameraControl5`, `OnCancel`, `OnCancelButtonClicked`, `OnCancelClicked`, `OnCentralStorageClicked`, `OnChangeAmount`, `OnCheckBoxChanged`, `OnClaimArea`, `OnClose`, `OnCloseAuctionEnder`, `OnCloseButtonClicked`, `OnCloseClicked`, `OnCollectClicked`, `OnCollectResources`, `OnComboBoxChanged`, `OnConfirm`, `OnConfirmButtonClicked`, `OnConfirmation`, `OnConstructionWarningClicked`, `OnContinue`, `OnContinueClicked`, `OnCorporationClicked`, `OnCreateCorporationClicked`, `OnCreditsClicked`, `OnCrowdsChanged`, `OnCustomizeClicked`, `OnDLCOverview`, `OnDecline`, `OnDecreaseAmt`, `OnDefaultsClicked`, `OnDelete`, `OnDeleteRoute`, `OnDeselectSession`, `OnDistanceQualityChanged`, `OnDominanceShareBonus`, `OnEconomicWarfareClicked`, `OnEditRoute`, `OnEnterSession`, `OnEntryButtonClicked`, `OnEspionage`, `OnFactoryToggle`, `OnGammaChanged`, `OnGoodSelected`, `OnGoodsWarningClicked`, `OnGraphicsQualityChanged`, `OnHighBid`, `OnHoverGoodSelected`, `OnHoverOverVehicleSlot`, `OnIncreaseAmt`, `OnIndexChanged`, `OnInputButtonClicked`, `OnInteract`, `OnInteractionButtonClicked`, `OnJumpControl`, `OnLightingChanged`, `OnListUpdate`, `OnLoad`, `OnLoadSession`, `OnLogoSelected`, `OnLogout`, `OnLowBid`, `OnMaintenanceWarningClicked`, `OnMasterVolumeChanged`, `OnMaxAmt`, `OnMinimapButtonClicked`, `OnModeChanged`, `OnMouseLeftSession`, `OnMouseOut`, `OnMouseOver`, `OnMouseOverSession`, `OnMultiSamplingChanged`, `OnMusicVolumeChanged`, `OnNameChanged`, `OnNewRoute`, `OnNewsChanged`, `OnNewsClicked`, `OnNewsTweenFinished`, `OnNextButtonClicked`, `OnNextClicked`, `OnNotificationClicked`, `OnObjectLODChanged`, `OnOvertakeButtonClicked`, `OnPickup`, `OnPopulationLevelButtonClicked`, `OnPopulationUpgrade`, `OnPostEffectsChanged`, `OnPromotionButtonClicked`, `OnPublicWarningClicked`, `OnQuestPageSelected`, `OnQuitClicked`, `OnQuitGameClicked`, `OnRedeemClicked`, `OnRepair`, `OnRerollClicked`, `OnRerollSectorEffectClicked`, `OnResolutionChanged`, `OnResourceCollectSelected`, `OnReturn`, `OnRevive`, `OnRouteEntered`, `OnRouteLeft`, `OnSFXVolumeChanged`, `OnSatisfactionInfluencesTaxes`, `OnScienceClicked`, `OnScoreBarClicked`, `OnScroll`, `OnSelectAllClicked`, `OnSelectAudioLanguage`, `OnSelectConstructionCostRefunds`, `OnSelectConsumption`, `OnSelectCorporationClicked`, `OnSelectDifficulty`, `OnSelectDistributionCenterOutput`, `OnSelectGood`, `OnSelectLossCondition`, `OnSelectMilitaryEnemyStrength`, `OnSelectMilitaryInvasions`, `OnSelectMilitaryProgress`, `OnSelectNpcLevelSpeed`, `OnSelectOptionalQuestFrequency`, `OnSelectOptionalQuestRewards`, `OnSelectOptionalQuestTimeout`, `OnSelectProduct`, `OnSelectRelocateBuildings`, `OnSelectRevenue`, `OnSelectSession`, `OnSelectStartCredits`, `OnSelectTemporarySectorEffects`, `OnSelectTextLanguage`, `OnSelectTraderPrices`, `OnSelectTraderRefillRate`, `OnSelectWorkforce`, `OnSessionSelected`, `OnSetCamera`, `OnSetDestructibleShips`, `OnSetFilter`, `OnSetInactiveCosts`, `OnSetIndustryBoost`, `OnSetPickupQuests`, `OnSetRightClickMenu`, `OnSetState`, `OnSetTutorialMode`, `OnSettingsButtonClicked`, `OnSettingsClicked`, `OnShaderQualityChanged`, `OnShadowChanged`, `OnShipSelect`, `OnStartAuction`, `OnStartStopButtonClicked`, `OnStepButtonClicked`, `OnStrategicButtonClicked`, `OnSwitchMode`, `OnSwitchSelected`, `OnTabClicked`, `OnTerrainQualityChanged`, `OnTextureQualityChanged`, `OnTitleScreenFadedIn`, `OnToggleAutoSave`, `OnToggleCameraSetting`, `OnToggleCameraZoom`, `OnToggleDaytime`, `OnToggleEdgeScrolling`, `OnToggleNeedLock`, `OnToggleNewsTicker`, `OnToggleReflections`, `OnToggleRevegetation`, `OnToggleRightclickmenu`, `OnToggleShowSlotGhosts`, `OnToggleSubtitles`, `OnToggleTutorialMode`, `OnToggleUpgrade`, `OnToggleVSync`, `OnUIVolumeChanged`, `OnUPlayItemClicked`, `OnUnitClicked`, `OnUpdateProfile`, `OnUpgrade`, `OnUplayClicked`, `OnVehicleButtonClicked`, `OnVisibilityChanged`, `OnVoiceVolumeChanged`, `OnVoteClicked`, `OnVotingSelected`, `OnWaterChanged`, `OnWindowModeChanged`, `OnWorldMarketSelected`, `SelectGood`, `SelectProfile`, `SendTransformMatrix`, `Skip`, `SwitchToGame`, `Tab`, `TooltipSize`, `Upgrade`, `UpgradeMode`, `Visibility`

The movies' code names 237 methods through a frame name, against the game's 234. The two lists aren't compared name
by name, so the difference of three is unexplained: **[open]**.

**Services and literal targets** (first argument a literal name):

| Target (first argument) | Call sites | Methods |
|---|---|---|
| `Common` | 51 | `ASSERT`, `DEBUGLAYOUT`, `DEBUGMENU`, `LayoutsLoaded`, `SetKeyboardFocus`, `initColors`, `initialized`, `menuCreated`, `movieClipStack`, `playSound` |
| `CursorManager` | 6 | `setCursor` |
| `BuildingsOverview` | 5 | `OnBuildingTypeSelected`, `OnListLostFocus`, `OnListReceivedFocus`, `OnMainCategoryClicked` |
| `QuestTracker` | 5 | `OnButtonAbortDeleteClicked`, `OnButtonCollectClicked`, `OnButtonConfirmClicked`, `OnForfeit`, `ShowAssignmentCenter` |
| `ObjectmenuTrader` | 5 | `OnAmountButtonClicked`, `OnBuyTabClicked`, `OnProductButtonClicked`, `OnSellTabClicked` |
| `TooltipManager` | 3 | `enter`, `exit` |
| `ObjectMenuProduction` | 3 | `OnModuleConstructionButtonClicked`, `ToggleProduction` |
| `Input` | 2 | `text` |
| `DynText` | 2 | `add`, `remove` |
| `Clipboard` | 2 | `SendCopy` |
| `ObjectmenuSoldFactory` | 2 | `onAuctionBtnClicked`, `onRemoveBtnClicked` |
| `PlayerFrameList` | 1 |  |
| `EconomicShares` | 1 | `onShareItemClicked` |
| `ObjectmenuAstronautCamp` | 1 | `OnStartSpecialDelivery` |
| `ScienceTree` | 1 | `OnStartResearch` |

`Input`, `DynText`, `Clipboard` and the other literal targets are called by name like a frame. Which of them the game
registers as a frame and which as a service is **[open]** (`Common`, `CursorManager` and `TooltipManager` are services
[R]).

### 3. Engine events: the game's calls in

The game doesn't call a movie's functions directly. It **dispatches events** on `Engine.eventDispatcher`, and the
library listens by a string name [R: the game queues them until the movie is loaded]. The library listens to 42 names:

| Event name | Listened to by |
|---|---|
| `ActivateMouse` | TitleScreen |
| `AddMinimapPing` | Minimap |
| `ChangeZOrdering` | MenuController |
| `CleanupFrameOnDestruction` | MenuController |
| `ClearMinimapPings` | Minimap |
| `Copy` | KeyboardFocusController |
| `Create` | MenuController |
| `DynTextRemove` | PlayerSkeleton |
| `DynTextUpdate` | PlayerSkeleton |
| `EndDrag` | Main |
| `Extent` | MenuController |
| `InitLayout` | OnInitLayout |
| `InvalidateData` | MenuController |
| `Load` | MenuController |
| `LogMovieStack` | MenuController |
| `OnAddNews` | WorldMarketNews |
| `OnKeyPressReceived` | OptionsInput |
| `OnRouteConfirmed` | StrategicView |
| `OpenRightClickAt` | RightClickMenu |
| `Paste` | KeyboardFocusController |
| `PlayScreenShotEffect` | ForegroundOverlay |
| `Position3D` | MenuController |
| `ReleaseKeyboardFocus` | KeyboardFocusController |
| `RestoreZOrdering` | MenuController |
| `SCREEN_RESIZE_EVENT` | Layout |
| `ScreenInit` | GUIScreen |
| `SetBackgroundLayoutZ` | MenuController |
| `SetGlobalVar` | Main |
| `SetIsGameSessionUIActive` | MenuController |
| `SetupPopup` | DarkOverlay, NewsPopup |
| `ShowEntryBriefly` | QuestTracker |
| `ShowQuestBriefly` | QuestTracker |
| `StartDrag` | Main |
| `TutorialHighlight` | HighlightManager |
| `UpdateLocaTexts` | MenuController |
| `Visibility` | MenuController |
| `WEB_VIEW_LOADING_EVENT_NAME` | WorldMarket |
| `changeBuildTab` | Buildmenu |
| `changeStorageTab` | CentralStorage |
| `highlightBuildElement` | Buildmenu |
| `highlightStorageElement` | CentralStorage |
| `screenResize` | GUIScreen, Main, MenuController |

The shapes of the arguments [R]:

- per screen (they carry `menu`, the frame name): `Load`, `Create`, `Visibility {visibility}`, `InvalidateData`,
  `Extent {x, y}`, `Position3D {PositionX, PositionY}`, `OnKeyPressReceived {FeedbackTextGUID}`,
  `TutorialHighlight [{Type, Menu, Path[], GUID}]`;
- player-wide: `screenResize {screenWidth, screenHeight, screenXOffset, screenYOffset, virtualFixedRatioOffsetX,
  virtualFixedRatioOffsetY}`, `UpdateLocaTexts`, `DynTextUpdate` and `DynTextRemove {texts}`, `SetGlobalVar {varKey,
  varValue}`, `InitLayout {loadAllMenus}`, `StartDrag`, `EndDrag`, `PlayScreenShotEffect`.

The ordinary Flash display events (mouse, keyboard, focus, timer) aren't engine events; the movie gets them from Fire
like any Flash movie.

## The table of screens

The menu controller's constructor holds the table. Each row gives the movie file, the screen classes made from it and
the layout each is placed by. There are 80 rows and 103 classes. The layouts: `layoutBackground` (1), `layoutBackgroundOverlay` (2), `layoutConstructionMenu` (3), `layoutCredits` (1), `layoutEventDebriefing` (1), `layoutEventObjectMenu` (1), `layoutEventTimer` (1), `layoutGameOver` (1), `layoutGlobalBar` (1), `layoutGlobalBarRight` (1), `layoutInfobar` (1), `layoutInfobarRight` (1), `layoutMainFeedback` (1), `layoutMenuContent` (15), `layoutMeta` (3), `layoutMinimap` (4), `layoutMouseblocker` (1), `layoutMovie` (1), `layoutObjectMenu` (3), `layoutOnScreenText` (1), `layoutOverlay` (2), `layoutPopup` (7), `layoutPortraitVideo` (1), `layoutQuestTracker` (1), `layoutRouteContent` (1), `layoutScreenshot` (2), `layoutSideToastFeedback` (1), `layoutStrategicView` (1), `layoutStrategicViewButtons` (2), `layoutSubMenuContent` (12), `layoutSubtitles` (2), `layoutThirdpartyMenu` (1), `layoutTooltip` (1), `layoutUplayAction` (1), `layoutVehicleBar` (1), `layoutWorldMarketNews` (1).

| Movie | Screen classes | Layout |
|---|---|---|
| `icon_library.feu` |  |  |
| `icon_library2.feu` |  |  |
| `fullscreenmovie.feu` | `menu.FullscreenMovie` | `layoutMovie` |
| `thirdparty_video.feu` | `menu.ThirdPartyVideo` | `layoutPortraitVideo` |
| `fullscreensubtitles.feu` | `menu.FullscreenSubtitles` | `layoutSubtitles` |
| `background_black.feu` | `menu.BackgroundBlack` | `layoutBackground` |
| `dark_overlay.feu` | `menu.DarkOverlay` | `layoutOverlay` |
| `background_overlay.feu` | `menu.BackgroundOverlay` | `layoutBackgroundOverlay` |
| `background_title_overlay.feu` | `menu.BackgroundTitleOverlay` | `layoutBackgroundOverlay` |
| `background_mouseblocker.feu` | `menu.BackgroundMouseblocker` | `layoutMouseblocker` |
| `session_title.feu` | `menu.SessionTitle` | `layoutOverlay` |
| `objectmenu_eventvehicle.feu` | `menu.EventSession.EventObjectmenuPlayerVehicle` | `layoutEventObjectMenu` |
| `bar_eventvehicle.feu` | `menu.EventSession.EventVehicleBar` | `layoutVehicleBar` |
| `event_debriefing.feu` | `menu.EventSession.EventDebriefing` | `layoutEventDebriefing` |
| `corporation_creation.feu` | `menu.CorporationCreation.CorporationCreationFrame`, `menu.CorporationCreation.CorporationDifficultySelection`, `menu.CorporationCreation.CorporationLogoSelection`, `menu.CorporationCreation.CorporationNameInput`, `menu.CorporationCreation.CorporationSessionSelection` | `layoutMeta` |
| `loading.feu` | `menu.CorporationCreation.SessionLoadingFrame` | `layoutMeta` |
| `title_screen.feu` | `menu.TitleScreen` | `layoutMeta` |
| `strategic_view.feu`, `null` | `menu.StrategicView` | `layoutStrategicView`, `layoutStrategicViewButtons` |
| `event_briefing.feu` | `menu.StrategicView.EventBriefing` | `layoutMenuContent` |
| `route_overview.feu` | `menu.StrategicView.Routes` | `layoutRouteContent` |
| `session_overtake.feu` | `menu.SessionOvertake` | `layoutMenuContent` |
| `session_overtake_popup.feu` | `menu.SessionOvertakePopup` | `layoutPopup` |
| `session_choice.feu` | `menu.SessionSelection` | `layoutMenuContent` |
| `difficulty_upgrade.feu` | `menu.CorporationCreation.DifficultyUpgrade` | `layoutMenuContent` |
| `docks.feu` | `menu.Docks` | `layoutMenuContent` |
| `ceo_profile_selection.feu` | `menu.ProfileSelection` | `layoutMenuContent` |
| `assignment_center.feu` | `menu.AssignmentCenter` | `layoutMenuContent` |
| `voting.feu` | `menu.Voting` | `layoutMenuContent` |
| `world_market.feu` | `menu.WorldMarket` | `layoutMenuContent` |
| `bar_info_left.feu`, `bar_info_right.feu` | `menu.Infobar` | `layoutInfobar`, `layoutInfobarRight` |
| `bar_sessionvehicle.feu` | `menu.SessionVehicleBar` | `layoutConstructionMenu` |
| `objectmenus.feu` | `menu.objectMenus.ObjectMenuMinimal`, `menu.objectMenus.ObjectMenuBridge`, `menu.objectMenus.ObjectMenuDistribution`, `menu.objectMenus.ObjectMenuProduction`, `menu.objectMenus.ObjectMenuResidence`, `menu.objectMenus.ObjectMenuModule`, `menu.objectMenus.ObjectMenuGhost`, `menu.objectMenus.ObjectMenuQuest`, `menu.objectMenus.ObjectMenuInteraction`, `menu.objectMenus.ObjectMenuQuestObject`, `menu.objectMenus.ObjectMenuThirdParty`, `menu.objectMenus.ObjectMenuProject`, `menu.objectMenus.ObjectMenuOrnament`, `menu.objectMenus.ObjectmenuTrader`, `menu.objectMenus.ObjectMenuHQ`, `menu.objectMenus.ObjectmenuSoldFactory`, `menu.objectMenus.ObjectmenuStockmarket`, `menu.objectMenus.ObjectmenuAstronautCamp`, `menu.objectMenus.ObjectmenuLaboratory`, `menu.objectMenus.ObjectmenuCentralTechUnitReactor`, `menu.objectMenus.ObjectmenuCentralTechUnit` | `layoutObjectMenu` |
| `onscreen_dcm.feu` | `menu.objectMenus.OnScreenDCM` | `layoutObjectMenu` |
| `central_storage.feu` | `menu.CentralStorage` | `layoutConstructionMenu` |
| `news_popup.feu` | `menu.NewsPopup` | `layoutPopup` |
| `construction_menu.feu` | `menu.Buildmenu` | `layoutConstructionMenu` |
| `minimap.feu` | `menu.Minimap` | `layoutMinimap` |
| `buildings_overview.feu` | `menu.BuildingsOverview` | `layoutMinimap` |
| `promotion.feu` | `menu.PopulationPromotion` | `layoutMinimap` |
| `rerollconfirmation.feu` | `menu.RerollConfirmation` | `layoutMinimap` |
| `bar_global_left.feu`, `bar_global_right.feu` | `menu.Globalbar` | `layoutGlobalBar`, `layoutGlobalBarRight` |
| `feedback_maintoast.feu` | `menu.NotificationMain` | `layoutMainFeedback` |
| `feedback_sidetoast.feu` | `menu.NotificationSide` | `layoutSideToastFeedback` |
| `thirdparty_menu.feu` | `menu.NotificationCharacter` | `layoutThirdpartyMenu` |
| `popup.feu` | `menu.Popup` | `layoutPopup` |
| `popup.feu` | `menu.CorporationCreation.CorporationSummaryPopup` | `layoutPopup` |
| `quest_tracker.feu` | `menu.QuestTracker` | `layoutQuestTracker` |
| `onscreentext.feu` | `menu.OnScreenText` | `layoutOnScreenText` |
| `options.feu` | `menu.options.Options` | `layoutMenuContent` |
| `options_video.feu` | `menu.options.OptionsVideo` | `layoutSubMenuContent` |
| `options_audio.feu` | `menu.options.OptionsAudio` | `layoutSubMenuContent` |
| `options_gameplay.feu` | `menu.options.OptionsGameplay` | `layoutSubMenuContent` |
| `options_input.feu` | `menu.options.OptionsInput`, `menu.options.OptionsInputCapture` | `layoutSubMenuContent` |
| `rightclick_menu.feu` | `menu.RightClickMenu` | `layoutStrategicViewButtons` |
| `event_timer.feu` | `menu.EventSession.EventTimer` | `layoutEventTimer` |
| `game_over.feu` | `menu.GameOverScreen` | `layoutGameOver` |
| `subtitles.feu` | `menu.Subtitles` | `layoutSubtitles` |
| `resourcecollection_popup.feu` | `menu.ResourceCollectionPopup` | `layoutPopup` |
| `corporation_profile.feu` | `menu.Corporation` | `layoutMenuContent` |
| `corporation_corporate_progress.feu` | `menu.corporation.CorporationProgress` | `layoutSubMenuContent` |
| `corporation_corporate_score.feu` | `menu.corporation.CorporationScore` | `layoutSubMenuContent` |
| `corporation_unlock_tree.feu` | `menu.CorporationUnlockTree` | `layoutSubMenuContent` |
| `corporation_achievements.feu` | `menu.corporation.Achievements` | `layoutSubMenuContent` |
| `corporation_customize.feu` | `menu.corporation.CorporationCustomize` | `layoutSubMenuContent` |
| `infotip.feu` | `menu.InfoTip` | `layoutTooltip` |
| `uplay_action.feu` | `menu.UplayAction` | `layoutUplayAction` |
| `world_market_news.feu` | `menu.WorldMarketNews` | `layoutWorldMarketNews` |
| `science_tree.feu` | `menu.ScienceTree` | `layoutMenuContent` |
| `non_modal_confirmation_popup.feu` | `menu.NonModalConfirmationPopup` | `layoutObjectMenu` |
| `credits_screen.feu` | `menu.Credits` | `layoutCredits` |
| `pause_overlay.feu` | `menu.PauseOverlay` | `layoutScreenshot` |
| `font_designer.feu` | `menu.FontDesigner` | `layoutMenuContent` |
| `dev_playground.feu` | `menu.DevPlayground` | `layoutMenuContent` |
| `economic_warfare.feu` | `menu.EconomicWarfare` | `layoutMenuContent` |
| `economic_shares.feu` | `menu.EconomicShares` | `layoutSubMenuContent` |
| `economic_dominance.feu` | `menu.EconomicDominance` | `layoutSubMenuContent` |
| `economic_espionage.feu` | `menu.EconomicEspionage` | `layoutSubMenuContent` |
| `popup_sharesresult.feu` | `menu.PopupSharesResult` | `layoutPopup` |
| `endgame_activate_menu.feu` | `menu.EndgameActivation` | `layoutPopup` |
| `foreground_overlay.feu` | `menu.ForegroundOverlay` | `layoutScreenshot` |

## Layout and the screen frame

- `utils.GUIScreen` keeps the virtual frame (1920 x 1080), the screen frame, the screen offset and the offset that keeps
  a fixed ratio. The game tells the movies the screen with `screenResize`. `Layout.SCREEN_RESIZE_EVENT` is the same
  string.
- A **layout** (`fire.ui.Layout`, one per layout name above) anchors a screen: `horizontalAnchor` and `verticalAnchor`
  (`none`, `left`, `right`, `top`, `bottom`, `center`), each with a mode (`ratio` or `pixel`), and the config bits
  keep-aspect (1), clamp (2), horizontal resize (4), vertical resize (8). A component with these as parameters (38
  instances) is placed against its `parentFrame` [I].
- A screen (`menu.BaseMenu`) has `Extent`, `StageExtent`, `Scale` and `Visibility`, `GetContent()` (its clip) and
  `GetInfo()`. `OnScreenResize` re-places it.
- The stage of every movie is 1920 x 1080 pixels or smaller. The movies are drawn at pixel size in the virtual frame,
  and the game scales the virtual frame to the screen [I].

## States

A component's states are **frame labels** of its sprite (the format sheet lists the 34 labels).
`fire.core.StateHandler` chooses the label that fits the component:

- There are five **groups** of states: focus (`focused`, `childfocused`, `unfocused`), up (`up`, `down`), over (`over`,
  `out`), enable (`enabled`, `disabled`) and check (`checked`, `unchecked`). A label is split into its words, and each
  word names a state of a group: `checked_focused_over` is check checked, focus focused, over over (`parseLabelState`).
- **`getBestLabel`** scores each label of the sprite against the component's current states. A label scores one point
  for every group in which the label and the component name the same state. A label that names a different state in a
  group scores 0 as a whole. The highest score wins.
- **Ties** go by priority: the groups in the order focus, up, over, enable, check (`priorityList`). The label that
  agrees in the earlier group wins.
- Code plays sprites with other label words (`start`/`end`, `ongoing`/`finished`, `happy`, ...) with `gotoAndStop` /
  `gotoAndPlay`. Only three library classes do this (`VoteElement`, `CircularProgess` (sic), `GoodsElement`; 6 jumps
  with a literal label). No screen class jumps labels itself. The component library drives a movie's states, not the
  screens.

## Invalidation

`Component.invalidate(type)` marks a component dirty for a kind of change. The kinds are the constants of
`InvalidationType`: `all`, `size`, `state`, `data`, `datarange`, `firstvisible`, `selection`, `focus`, `enable`,
`target`, `group`, `scroll`, `caret`. The component keeps a hash of what is invalid and what update is pending
(`m_invalidHash`, `m_pendingUpdateHash`) and validates later. `ActionManager.addNextRenderAction` queues a call for the
next render, and `registerValidateCallBack` lets another object join the validation. `PendingUpdateType` has two values
(`carettoend`, `carettobegin`): a text caret move deferred until the text is laid out. That these run on the next frame,
not at once, is read from the names **[I]**.

## Tweens

`TweenEx(target, seconds, properties, options)` is the library's animation (180 constructions in the library):

- properties seen (count): `alpha` (133), `x` (34), `addR` / `addG` / `addB` (17 / 16 / 16: colour offsets),
  `y` (5), `width` (4), `scaleX` (4), `scaleY` (3), `rotation` (4), `progress` (2), `multR` (1), `rotationX` (1);
- options: `ease` (151), `delay` (51), `repeat` (16), `yoyo` (14), `bezierPoints` (3), `dease` (1);
- `play()`, `pause()`, `stop()` and the `displayObjects` it drives; it is an `EventDispatcher`, so it can report
  completion as an event [I].

**`EaseType`** (14 values): `NONE` 0, `REGULAR_IN` 1, `REGULAR_OUT` 2, `REGULAR_IN_OUT` 3, `STRONG_IN` 4, `STRONG_OUT` 5,
`STRONG_IN_OUT` 6, `BACK_IN` 7, `BACK_OUT` 8, `BACK_IN_OUT` 9, `BOUNCE_IN` 10, `BOUNCE_OUT` 11, `BOUNCE_IN_OUT` 12, `BEZIER` 13.
Used: `REGULAR_OUT` 96, `STRONG_IN` 22, `REGULAR_IN` 21, `REGULAR_IN_OUT` 4, `BOUNCE_OUT` 3, `BEZIER` 3, `BACK_IN_OUT` 1,
`NONE` 1. The screen fades are tweens of `alpha` on the screen's content (0.7 and 0.3 seconds, `REGULAR_OUT`).
The easing curves themselves belong to the player, and their formulas are **[open]** (the Flash `fl.motion.easing`
family is the likely model [I]).

## Input, pad and focus

- **Mouse and keyboard:** the library listens to `MouseEvent` (`CLICK` is the main one, with `MOUSE_UP`, `MOUSE_OVER`,
  `MOUSE_OUT`, `ROLL_OVER`, `ROLL_OUT`, `MOUSE_DOWN`, `MOUSE_MOVE`, `MOUSE_WHEEL`), `KeyboardEvent` (`KEY_UP`,
  `KEY_DOWN`) and `FocusEvent`. Fire adds `MouseEventEx` and `KeyboardEventEx`. The screens' click handlers act only
  when the event's `mouseButton` is 0 (the left button [I]).
- **The pad** has its own events: `PadButtonEvent` (buttons 1 to 4, select, home, start, the two stick presses, accept,
  forward, back, decline, the four directions, the four shoulders; `PRESS` and `RELEASE`), `PadStickEvent` (left and
  right stick, `CHANGE`) and `NavigationEvent` (`UP`, `DOWN`, `LEFT`, `RIGHT`, `NAVIGATE`, `ACCEPT`), `PadNavigationEvent`.
- **The focus graph** is the component parameter `neighbors` (138 instances): an object that names, per direction, the
  instance to focus. `FocusableComponent` handles the navigation (`handleNavigate`, `getNextNeighbor`, `setFocusByName`),
  accepts with `handleAccept`, and takes focus with `focused`; `focusableWhenDisabled` lets a disabled component keep
  focus. A focused component takes the `focused_` states.
- **Text input** (`InputText`, `FocusableTextArea`) keeps the keyboard focus in `KeyboardFocusController`. It copies and
  pastes through the engine events `Copy` and `Paste`, and `Common.SetKeyboardFocus` hands the focus to the game's side
  [I].
- **Drag and drop** (`DragAndDropManager`) uses the engine events `StartDrag` and `EndDrag`. The pointer pan is
  `GestureManager`.

## Localisation

- Texts are IDs of the game's text database. `fire.utils.Localizer.getText(id)` parses the ID as an integer text GUID
  and looks it up in `texts_<language>.xml`, through the text redirect when that is on. A non-numeric ID gives the empty
  text, and an unknown number gives a placeholder text [R]. 227 of 228 numeric `localizationId` values of the movies'
  parameters resolve in the English table.
- `utils.TextUtils` keeps the registered texts (`RegisterLocalizedText`, `UnregisterLocalizedText`,
  `UpdateLocalizedText`). The engine events `DynTextUpdate {texts}` and `DynTextRemove {texts}` add and drop dynamic
  ones, and `UpdateLocaTexts` re-applies every text after a language change. `ConvertToString` and
  `ConvertTimeToString` are the number and time formatters.
- `toolone.SpecialGUIDs` holds 8,338 constants: the text IDs the code itself needs (storage names, trade slot labels,
  session overtake texts ...) and other GUIDs.
- [`anno2205-ui-format.md`](anno2205-ui-format.md), "Texts, text tags and a screen's data", covers the text files, how a
  movie names a text ID and the tags in square brackets that the game replaces before a text reaches a movie. The code
  of the movies replaces no tag (no string constant has the shape of one), and `GetData` hands a movie the finished text
  ("`GetData`: the game's data in", above). Whether `Localizer.getText` returns a text with its tags replaced is
  **[open]**.

## The colour manager

`components.ColorManager` holds a vector of 45 colours, filled by `Common.initColors()` [R]; `GetColor(index)` returns
one. The index is `toolone.GUIColors`: `ORANGE_HIGHLIGHT` 0, `RED` 1, `GREEN` 2, `GREEN_LIGHT1` 3, `GREEN_LIGHT2` 4,
`GREY_BASE` 5, `GREY_LIGHT1` to `GREY_LIGHT5` 6 to 10, `GREY_DARK1` to `GREY_DARK3` 11 to 13, the `TORQUOISE_COMPLEMENTARY`
family 14 to 21, `RED_DARK1` 22, `MAGENTA_TINT` 23, `ORANGE_HIGHLIGHT_LIGHT1` 24, `_DARK1` 25, `_DARK2` 26,
`TORQUOISE_GREEN` 27, `VIOLET` 28, `YELLOW` 29, `BLUE_LIGHT` 30, `WHITE` 31, `NONE` 32, `TORQUOISE_IBARRA` 33,
`BLUE_LEI_SHENG` 34, the six `CORPORATION_COLOR_*` 35 to 40 and `SECURITY_STATE_COLOR1` to `4` 41 to 44 (`COUNT` 45,
`INVALID` -1). The tweens that move `addR`, `addG`, `addB` change a clip's colour offset (the Flash colour transform);
how a component names a table colour is **[open]**.

## Text and the distance field

- Text is drawn from the font's glyph pictures with a signed distance field (the format sheet, "Font descriptors").
- `utils.DistanceFieldUtils` sets up each text field: `textureFontSize` 60, `defaultThickness` 0.5, `defaultGradient`
  0.125, three fonts (`roboto`, `roboto light`, `roboto medium`) with a `thickness` and a `gradient` that
  `InterpolatePredefinedFontProperty` interpolates by the text's height. It listens to `DistanceFieldEvent`
  (`TEXTFIELD_CREATE`, `TEXT_CHANGE`, `FORMAT_CHANGE`) and passes the result to the renderer with
  `CustomRenderOptions.set(field, name, value)`.
- The game's settings object for a field holds `isDistanceField` (true), `isWorldPos` (false), `thickness` 0.5,
  `gradient` 0.1 and the inner and outer size, gradient, offset and colour. Edges lie at the thickness plus or minus
  half the gradient, and the inner and outer parts apply only when their size is above 0 [R]. The movie's default
  gradient (0.125) and the game's (0.1) differ. Which one draws the picture is **[open]**.
- A text in world space (`SetWorldPositionRenderOptions`) is drawn by the same path.

## Video and pictures

- `components.VideoPlayerEx` over `fire.ui.loaders.VideoPlayer` over the native player (`init`, `play`, `pause`, `stop`,
  `resume`, `seek`, `unload`; `videoWidth`, `videoHeight`, `videoFrameRate`, `videoDuration`, `currentPosition`); events
  `VideoPlayerEvent.LOAD`, `LOOP`, `COMPLETE`. Its parameters are `videoId`, `autoStart`, `autoSize`, `enable`.
- `fire.ui.loaders.ImageLoader` shows a picture by its `imageId`, a string the game resolves to a picture. The movie
  never holds the pixels. `IconComponent` shows an atlas entry by `iconID` with `resizeMode` fit (0) or none (1).
  Some `GetData` names are render targets of 3D portraits [I].

## Open questions

- **[open]** The two lists of callback names (the movies' 237, the game's 234). They aren't compared name by name.
- **[open]** Which literal targets other than `Common`, `CursorManager` and `TooltipManager` the game registers as frames.
- **[open]** The movie's distance-field default (gradient 0.125) against the game's settings object (0.1).
- **[open]** Which `GetData` names are 3D portrait render targets, and how a screen asks for one.
- **[open]** What the player does with the scaling grids, the cache-as-bitmap bit and the blend modes at draw time.
- **[open]** The order of `GUIBalancing/Colors/TextColors` against the 45 `GUIColors` names (read as file order [I]).
  The data set `GUIColors` of `data/config/game/datasets.xml` lists the same 45 names in the order of the movies'
  constants (`OrangeHighlight` first, `SecurityStateColor4` last).

See also: [Fire movies (`.feu`): the format sheet](anno2205-fire-movie-format.md), [The Flash UI app for Anno 2205](../apps/flash-ui-editor.md).
