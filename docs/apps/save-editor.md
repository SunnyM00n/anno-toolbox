# The Saves app: a savegame viewer and editor

The Toolbox's **Saves** app finds the savegames of every Anno game on the computer. It shows what a save holds: the
game's version, the mods it was saved with, the players, the sessions and their islands, money, population and quests.
It shows this as a summary, as a tree of every part, and as forms.

It lets you change the values whose layout is fully known, and writes the result as a **new file next to the
original**. It never writes over a save.

The app is based on the author's own saves (read-only copies) and the formats this repository already reads. 

**Nothing the app writes has been loaded by a game yet.** The 117 edits are the ones the `save` command makes, and
those were tried in the game ([`../formats/save-format.md`](../formats/save-format.md)). A save written by the app itself was
not loaded. The 2070 edit was never tried. The list of what to check is at the end.

Note: the `save` command's edits were tried in the game for name, colour, logo and portrait, and for
money.

## Where each game keeps its saves

All saves are under the user's Documents folder (a moved Documents folder is followed). "Seen" means that saves of
that kind were on the author's machine and the reader was run over them.

| Game | Folder under Documents | Files | Seen |
|---|---|---|---|
| Anno 117 | `Anno 117 - Pax Romana/accounts/<account id>/<profile>/` | `*.a8s` (manual saves, `Autosave <n>`, `Session Backup`, `Campaign Backup`); `accountdata.a8s` beside the profile folders is account state, not a save, and is not listed | yes: 33 saves of two profiles |
| Anno 1800 | `Anno 1800/accounts/<account id>/<profile>/` | `*.a7s` | no |
| Anno 2205 | `Anno 2205/accounts/...` | `*.a6s` | no (the folder holds only `config`, `fx`, `log`) |
| Anno 2070 | `ANNO 2070/Accounts/<account>/Savegames/` | `*.sww` | yes: 15 saves |
| Anno 1404 | `Anno 1404 History Edition/`, `Anno 1404 HE/`, `Anno 1404/` (each searched, below them any `Savegames` folder) | `*.sww` | no |
| Anno 1701 | `Anno 1701 History Edition/`, `Anno 1701 HE/`, `Anno 1701/` (as 1404; also `Savegames_mp`) | `*.sww` | no |

Seen: 117 (33 saves of two profiles) and 2070 (15 saves).

The 1800, 2205, 1404 and 1701 rows are where the games are expected to write. The app searches those folders, and the
**Open a file...** button takes a save from anywhere. A 117 save group's profile is its folder.

The load list of 117 is built from these folders each time, with no index ([`../formats/save-format.md`](../formats/save-format.md),
"The load list"), so a new file in a profile folder is a new entry. The app writes next to the original, so a written
117 save appears in the game's list under its new file name.

Two places keep copies that the app does not touch:

- Ubisoft Connect's cloud slots (117 syncs `Session Backup.a8s` and `accountdata.a8s`);
- 2070's `AppData/Roaming/Ubisoft/ANNO 2070/Config` (`SavegamePreview.jpg`, the last save's picture).

## The containers

Every save of these games is an RDA archive ([`../formats/rda-format.md`](../formats/rda-format.md)) of a few parts. What differs is how a
part is packed and which tree format it holds.

| Game | Archive | Parts | A part is | The document is |
|---|---|---|---|---|
| 117 | V2.2, nothing compressed at the archive level | `meta.a7s`, `header.a7s`, `gamesetup.a7s`, `data.a7s` | a zlib stream with the 12-byte tail (empty stream, inflated size) | FileDB v3 ([`../formats/filedb.md`](../formats/filedb.md)) |
| 1800 | V2.2 expected | the same four names expected | zlib; the tail is not checked (no sample) | FileDB, the version told by its tail |
| 2205 | an RDA archive expected | not known | zlib expected | FileDB expected |
| 2070 | V2.0, nothing compressed at the archive level | `game2.xml`, `save.sww`, `stats.xml`, `preview.jpg`, `minimap.jpg` | `ZZZZ`, u32 inflated size, a zlib stream that ends in a sync flush (no final block) | the binary tag tree (below) |
| 1404 | V2.0 expected (the same engine as 2070) | as 2070 expected | as 2070 expected | the binary tag tree expected |
| 1701 | a save may be an archive or a bare tree | - | `ZZZZ` packed or plain | the tag tree of the islands (`isd2070.parse`) or the binary one |

The app's reader does not trust the expectations. It opens any RDA archive and unpacks each part by what its first
bytes say (the 117 tail, a bare zlib stream, `ZZZZ`, stored). It reads a document by what it is (a FileDB tail, `BIN `,
a `<` tag tree, a JPEG). A part it cannot read is shown as bytes.

A 1800, 2205, 1404 or 1701 save therefore opens as a tree even though no sample pinned its layout. Only the games whose
layout is pinned get a summary and forms.

### Anno 117 in detail

The container, the parts, the player's three places and the money are described in
[`../formats/save-format.md`](../formats/save-format.md). The list below is what the summary reads beyond that. It was read
from the author's saves. All of it is read-only unless the section "What can be written, and how" lists it.

- **Version**: `meta.a7s` `CorporationFileVersion` (80; the game refuses a version above its own),
  `CorporationVersionName` and `LastModTime`. `header.a7s` `SavegameHistory` (one entry per game build that saved this
  game: `Timestamp`, `Changelist`), `CreationTimeStamp`, `WallTimeOnSave`, `SavedActivePlaytime` and `CorporationTime`
  (milliseconds).
- **Mods**: `header.a7s` `CorporationProfile/ModActivationInfo`.
  - `Mods` holds one `#1` per mod with `ModID` and `ModVersion` (UTF-8).
  - `Options` holds one `#1` per option with `Option` and `Value`.
  - `WasModded` is 1 once a mod was ever on.
  - On load, the game compares the list with the active mods and asks ("Conflicting Mods") when they differ.
- **DLCs**: `ActiveDLCs` (`count`, then `DLC` GUIDs), `RequiredAccountUnlocks`.
- **Game setup**: `DifficultyPreset`, `GameSeed`, `DefaultStartProvince`, and one `Setup...` tag per option holding
  `value/id` (an enum index, u16); shown as numbers, the enum names are not resolved.
- **Players**: `SetupSlots/Slot` (slot 0 the human: company name, colour, logo, portrait, banner, start session; the
  rivals by their `SecondPartyProfile`), and in `data.a7s` every `MetaObjectMap` entry with a `MetaParticipant` (its
  `guid` is the participant's GUID). Money per participant from `EconomyManager/Pair` (the last word of `StrgLrg`).
- **Load-list numbers**: `header.a7s` `TotalMoney` and `TotalPopulation` (20 bytes: the first i32 is the value the list
  shows; the four others were -1 in every sample and are not decoded).
- **Population**: `PopulationManager/MaxReachedPopulationCount/Data`: per participant (its GUID, then a `#1`) pairs
  of a population level's GUID (u32) and the highest count reached (f32); the summary shows their sum.
- **Quests**: `QuestManager`: per participant `QuestEntryHandler/QuestEntries` (the quest log), `StoryLines`
  (`CreatedComponents`, `EndedComponents`), `CampaignHandler` (`ActiveChapter`, `CampaignProgress` as a float 0..1,
  `SolvedComponentGUIDs`).
- **Sessions**: `data.a7s` `MetaGameManager/GameSessions`: per session a GUID and a `#1` with `SessionDesc`
  (`SessionGUID`, `MapGeneratorSettings/MapTemplateType`, `RandomSeed`) and `SessionData/BinaryData`.
  - `SessionData/BinaryData` is **a FileDB v3 document of its own** (`SessionFileVersion`, `GameSessionManager`). It is
    33 MB for the largest province of a 97 MB `data.a7s`.
  - In it: `MapTemplate` (`Size`, `PlayableArea`, `Filename` of the template, one `TemplateElement` per island).
  - In it: `AreaInfo` (per island area, keyed by its area id: `CityNameGuid`, `OwnerProfile`, `WasEverOwned`,
    `AreaEconomy/StorageTrends` per good GUID, `TradeStorage`).
  - In it: `IslandManager` (`Island<n>` per island).
  - A session's document is read when its node is opened in the tree or the summary asks for it. A whole read of the
    largest takes about two seconds, off the window's thread.
- **Goods per island**: `AreaEconomy/StorageTrends` lists each good the island tracks, with a ring of 120 points.
  - The **stock** is `AreaEconomy/StrgLrg` or `StrgSmll`, a sorted map from a good's GUID to its amount.
  - Some areas also hold a second one in `AreaEconomy/TradeStorage` ("trade storage"; the role is inferred from the
    name).
  - The layout, the examples and the evidence are in [`../formats/save-format.md`](../formats/save-format.md), "Storages".
  - The summary's Islands table has a **Stock** and a **Trade storage** column (the goods with an amount, named).
  - A participant's meta storage holds the money and other goods (permits), shown as **Other goods held**.

Note: the goods per island were decoded. The 117 update read was 3.0 (file version 80).

### Anno 2070 in detail

This was read from the author's 15 saves (a new endless game, a long play with its autosaves, and campaign saves;
330 KB to 800 KB). The archive is a V2.0 RDA with one file per block, nothing compressed or encrypted at the archive
level, and every time stamp 0.

The archive's preamble (the 1,008 bytes after the magic that RDA readers skip) is not empty. At offset 520 it holds a
u32 20 and a 20-byte SHA-1. The SHA-1 covers every byte after the 1,048-byte header, followed by a fixed 16-character
text that the game appends. The game writes a save part by part (game2.xml, save.sww, stats.xml, preview.jpg,
minimap.jpg). It computes the value after preview.jpg and does not update it for minimap.jpg, so even an untouched save
does not match its own value. Apart from those 24 bytes, a repack of the five parts with `rda.write_v20` (flags 0)
reproduces the file byte for byte (checked on all 15 saves), and the app copies the 24 bytes from the original into what
it writes.

**What the game checks.** Neither the load list nor loading a save checks the value, and there is no checksum per part.
A part that cannot be unpacked or parsed fails to read; a broken game2.xml leaves the save out of the list.
stats.xml's `SyncCheckSum` is used only when a save is sent to the other players of a multiplayer game. A save is not
tied to the account or the computer: it belongs to the account whose Savegames folder it sits in. game2.xml names the
profile it was started with, and that is shown, not compared.

**What the load list reads.** Only game2.xml and stats.xml; save.sww is opened only to load. A save is left out of the
list when game2.xml cannot be read, when its `BuildCounter` names a newer game version than the installed one, or when
it is an endless game made with the add-on and the add-on is not owned and installed. From stats.xml the list shows
`PlayingTimeMilliSec`, `Inhabitants`, `GoldAmount` and `SaveGameType`; the date is the file's. An edit therefore keeps
`GoldAmount` in step with the human's money and leaves `BuildCounter` and the add-on flag alone.

A packed part is `ZZZZ`, the inflated size as u32, then a zlib stream (header `78 5E`) flushed with a sync flush. It
ends in `00 00 FF FF` and has no final block, so a reader must inflate without expecting the stream's end. Python's
zlib does not reproduce the game's bytes at any level. An unchanged part therefore keeps its stored bytes, and a
changed part is a fresh stream of the same shape.

The **binary tag tree** (`BIN `) is laid out as follows:

- After the magic come the nodes. A node is an int32 tag number (from 1) and an int32 length.
  - A length of -1 means a NUL-terminated text follows.
  - A positive length means that many bytes follow.
  - A length of 0 means no value.
  - The node's children follow, and every node is closed by an int32 -1 (a leaf too).
- After the last node come `MAP `, the tag count, and per tag a uint8 length (with the NUL), the name with its NUL and
  the int32 number. `END ` and the u32 offset of `MAP ` close the file.
- Values are the tag tree's text values
  ([`../formats/anno1404-world-format.md`](../formats/anno1404-world-format.md), "Container"): integers in decimal text, wide
  strings and lists as bytes.

`formats/bintree.py` reads and writes it byte for byte.

| Part | Root | What the summary reads |
|---|---|---|
| `game2.xml` | first the game's setup node, then the network fields | `FactionInfos/i` per player: `PlayerId`, `Type/PlayerType` (Human, Computer), `Profile` GUID, `Difficulty`, `Name` (UTF-16), `Team`, `Color` (ARGB as a signed int), `PortraitGUID`, `ArkGUID`; the game setup (`Seed`, `WorldSize`, `IslandSize`, `Fertilities`, `Resources`, `StartCredit`, `DifficultyPoints`, the victory conditions `VC...`), `BuildCounter` |
| `save.sww` | `SaveGame` | `WorldConfig` (`Width`, `Height`, `Islands`: per island `IslandConfig` with `IslandID`, `Name`, `Filename`, position and size); `m_GameEngine/m_Players/i` (`m_PlayerID`, `m_Name`, `m_ProfileGUID`, `m_Resource/Credits`); per island `ResidentLevels` (`m_ResidentCountPerLevel<faction><level>`: eight int32, one per player) and `Warehouse<player>` (`m_storage`, `m_productsMap`, `m_Items`); `WorldManagerPreObjects/m_ItemManager` (`m_ItemMap`); the player's `m_Resource/Licences`, `m_UsedItems`, `m_FinishedItems`, `m_GlobalUpgrades`; `m_GameEngine/m_GameSpeed`, `m_CurPlayerID`, `m_QuestLog`; `m_GOPManager/m_GameTickCounter` |
| `stats.xml` | `GameStats` | `Version` (UTF-16, `1.00.00`), `PlayingTimeMilliSec`, `GameType`, `Inhabitants`, `SaveGameType`, `GoldAmount`, `SyncCheckSum` (not understood) |
| `preview.jpg`, `minimap.jpg` | pictures | shown |

**What the interface preview reads** as well (`formats/savegame2070`, seen in an installed game's saves):

- The residents per level of the whole game: the islands' `ResidentLevels` tables added up, without the ruins' and the
  total's.
- The player's `m_IntermediateLevels`: one entry per unlock, `1` when reached.
- `m_GOPManager/Objects/Handle/Objects/Object`: `m_GUID`, `m_PlayerID` (a record without it is player 0's [I]) and one
  node per component: `Ship` marks a ship, `Factory` or `Farm` a producer, `m_ProductionStopped` `1` a stopped one (a
  producer without the field runs [I]).
- `m_GameEngine/m_activationManager/m_diplomacymenuButtonActive`: whether the menu bar's diplomacy button is on.

**Money and licences** are `m_Resource/Credits` and `m_Resource/Licences` of a player record, in fixed point with ten
fraction bits: `81913862` is 79,994.006 credits. Every player record that has a `m_Resource` holds them, the rivals'
too (every rival record with a `m_Resource` has credits, and licences in all saves but one, a new game whose rivals hold
credits only). Licences are one number per player: the save has no licence per faction.

- A value lives in one place. The human's credits are also in `stats.xml` `GoldAmount` (whole credits) for the load list;
  no rival's money is.
- The app writes whole credits and licences and keeps the stored fraction.
- Licences stop at 9,999, the game's cap; the saves hold up to 9,274 (`Licences` 9496576 = 9,274).
- The start amounts confirm the unit: 512000 is the 500 licences of the "plenty" start setting, 25600 the 25 of a
  campaign map.

### Warehouses, items, research in a 2070 save

**The goods of a warehouse.** An island's record holds one `Warehouse<player>` node per player that has a store there.
The sea (island 0) holds the rivals' start stock. The node holds:

- `m_storage`, the capacity: the sum of the values of `m_storageBuildings` (one `k`, `v` pair per warehouse building)
  plus 999 (255 of 255 stores).
- `m_productsMap`: one node per good, named by the product tag (`BuildingModules`, `Tools`, `Wood` ...), its text the
  amount in thousandths of a ton (`40000` is 40 t).
  - A good with no stock has no node (no zero in 1,972 stocks). The nodes follow the order of the save's tag numbers
    (no violation among them).
  - The amount is not capped at `m_storage`: 755 of the 1,972 stocks of 15 saves are above it, by at most 10,000, so a
    store holds its capacity and 10 t more.
  - A store of a ship or an unplayed start has no `m_productsMap`, or an empty one.
- `m_Items`, the items in stock ("Items" below), and trade data (`m_TradeData`, `m_tradeLog`, `m_Tendency`: prices and
  the trade log, not the stock).

The amount lives in one place: a stock that was searched for in the whole document (as text and as 32-bit words) appeared
in its node only. A change to a good is therefore one node. The app:

- writes whole tons and keeps the stored fraction (`40999` edited to 50 t is `50999`);
- removes the node for 0 and inserts one for a good the store lacks, at the place the tag numbers give;
- refuses an amount above the store's capacity plus the 10 t (the cap is measured, not read from the game: an open
  question below), a good no store of the save holds (it would need a tag the save never wrote), and a store without a
  goods list.

The Values tab offers a row for every good a store holds, and for the human's stores every good any store of the save holds
(so a good can be added there). The names of the goods come from the installed game: the goods table's icon GUID of
the product, which also keys the good's name text.

**Items.** The game keeps every item in one map (`WorldManagerPreObjects/m_ItemManager/m_ItemMap`: the item's id and the
asset GUID of its kind, and a `m_QuestId` for a quest item) and counts the ids (`m_ItemIdCounter`). Where an item is
held is another place:

- a warehouse's `m_Items` (one stack of ids per `obj`),
- the sockets of an island (`m_ItemSocketContainer`: an id per socket),
- the item containers of ships and buildings.

Used items are listed in the player's record: `m_UsedItems` and `m_FinishedItems` (one-shot items) as lists of GUIDs,
`m_GlobalUpgrades` (the upgrades a council or an item gave) and `m_playerProfileEffects`. The GUIDs are the game's items
and features; their names are the game's texts under the same GUID (2070 keeps them outside the asset files).

The Summary lists the items in each store, and the used items, finished items, upgrades and profile effects of each
player. **They stay read-only.** An item has places that are all known for a store (the map, the counter, the stack),
but a new item's id also lies in the lists of the places that hold items, and a search by id cannot tell an item id
from the other small numbers of the document, so "every place" was not proven. Creating or deleting an item would risk
a save the game reads with an item it counts twice.

**Research.** None of the 15 saves holds a research project: no item of the academy's kind (`ResearchDummyItem` in the
game's data) is in the item map or in a used list, so the layout of a running or finished research was never seen. What
the game data says: a basic research project pays its licences when it finishes. The app shows and writes nothing for
research.

**What stays read-only, and why** (2070):

- The intermediate levels (`m_IntermediateLevels`), the residents and the buildings: the game derives them from the
  houses on the islands, and a change would disagree with them.
- The items, the used and finished items and the upgrades (above).
- Research (above) and the trade data.

## Names for GUIDs and options

Where the save has a number (a GUID, a `Setup...` option's value, a city's text id), the summary stores it as a
`records.CRef` cell. The cell reads as the number, and `names.apply` gives it a label once the installed game's data is
open.

The labels come from what the Assets app already reads (`gamedata.assets.assetgame`: the asset index, the schema and the
texts). The index is the Assets app's own, kept in the game build's folder of the cache root (`assetgame.open_installed`), so a game
that was indexed there opens at once here. The first time it takes about 15 s for 117, off the window's thread.

The table shows the reading with the author's 117 install:

| Cell | Rule | Example (117) |
|---|---|---|
| a GUID | the asset's name from its text id (first of `Text/OasisId`, `Text/LineID`, `Portrait/PortraitName`, `MapTemplateType/Name`, then the asset's text under its own GUID, which is how 2070 keeps it), else the asset's internal name; shown as `name (guid)`, the bare number when the game has no such asset | 91304: "Lapiz Lazuli" style names where the asset has a text, else the internal name ("ParticipantColor01 Lapiz Lazuli (BLUE)"); 38962: "Marcia (38962)"; 41: "Profile_Human_00 (41)" |
| a setup option | the option's value is an id of the data set the schema gives the `DifficultySetup` property of that name (`SetupTaxes` -> `DCTaxes`: Spare 2, Medium 1, Plenty 0); shown as `item (id)` | `SetupTaxes` 1: "Medium (1)" |
| a text id | the line of the game's texts in the interface language (`assetgame.interface_language`: German for a German interface, else English; a line the German table lacks in English); the asset names above too | a city's `CityNameGuid` (an 8-byte text id, read as an i64) |
| a stock | each good named, with its amount | "Good Oats 186, Good Lavender 5" |
| a 2070 good or item | a good is stored by its product tag; its name is the text of the goods table's icon GUID. An item or feature GUID has no asset in the index: its name is the text under its own GUID. A tag or GUID the game has no text for shows as it is | "Tools 40" for `Tools` 40,000; 60840: "Wanted Person (60840)" |

The numbers named are the DLCs, the difficulty preset, the start province, the players' colour, logo, portrait and rival
profile, the participants, the quests' participants, the sessions and their map template type, the islands' owner, city
name and goods, and 2070's players' profiles.

Without an install folder in the settings, or for a game the Assets app does not open, the numbers stay as they are.

The window shows the summary first, then opens the names (a job off its thread) and fills in the labels. It fills
them in again when the sessions' islands arrive.

Two things are **not** named: a population level or a quest's GUID inside the tree (the tree shows bytes), and 2070's
colours (stored as colour values, not GUIDs).

## The other games

This part is built from documented formats and **synthetic samples**. No save of Anno 1800, 2205, 1404 or 1701 is on the
author's machine, so none of this was run over a real file. Every row below is a theory until one is.

| Game | What is read | From |
|---|---|---|
| 1404, 1701 (`.sww`: the plain tag tree or the `ZZZZ` packed one) | `WorldConfig`: the world's name and size, each island (name, file, position, size), `CGameData/PlayerInfos` (type, profile, colour); both games' tag names (`Width`, `m_Width`, `Name`, `m_Name`, `Filename`, `m_GOPFilename`, ...) | [`../formats/anno1404-world-format.md`](../formats/anno1404-world-format.md), [`../formats/anno1701-world-format.md`](../formats/anno1701-world-format.md): a save is a world file with `m_IsSaveGame` set (the two shipped developer saves) |
| 1800 (`.a7s` archive of FileDB parts) | an outline of every FileDB document (version, the tags at its top and what they hold); when `header.a7s` has a `CorporationProfile`, 117's load-list rows (version, mods, setup) | [`../formats/filedb.md`](../formats/filedb.md); the layout is **assumed** to be 117's (117 descends from it: same part names, same load list) |
| 2205 (`.a6s`) | the outline only | [`../formats/filedb.md`](../formats/filedb.md); nothing is assumed of the layout |

All four stay read-only (no editable value), and the tree shows everything else. These summaries cannot say what a
real save would add, which is the economy of 1404 and 1701 and the sessions of 1800.

## What can be written, and how

A value is offered for editing only when its bytes and every place it lives are known, and the write changes those
bytes and nothing else. Everything else is shown and stays read-only.

| Game | Editable | Written as | Tried in the game |
|---|---|---|---|
| 117 | the save's own name; the player's company name, profile name, colour, logo and portrait (all three places at once); the money of any participant; the emperor who reigns and each reputation with him ([`../formats/save-emperor.md`](../formats/save-emperor.md): `saveedit/emperoredit.py`, `emperor117.py`, `emperorzones.py`); one ship deleted ("Ships (117)" below: `saveedit/shipdelete117.py`) | `formats/savegame117.py` (`set_save_name`, `set_participant`, `set_money`): a splice of the FileDB attribute, the tail offsets moved, every part with its 12-byte tail, unchanged parts' stored bytes kept, the written file read back before it is renamed into place | with the `save` command: yes; a save written by the app: no |
| 2070 | the credits and the licences of every player (the rivals' too); the tons of each good in each player's warehouse on each island ("Warehouses, items, research in a 2070 save") | `formats/savegame2070.py` and `savegame2070world.py`: the text value of `Credits` and `Licences` (times 1,024) or of the good's node (thousandths of a ton) and, for the human's credits, `stats.xml` `GoldAmount`, re-encoded in the binary tag tree; the changed parts are packed afresh, the other parts' bytes and the preamble's 24 bytes kept; the written file read back before it is renamed into place | no |
| 1800, 2205, 1404, 1701 | nothing | - | - |

- **Never over the original.** The app writes `<name> (edited).<ext>` beside the save it opened (`(edited 2)` and so
  on when that exists), and never replaces a file. The original is read once into memory when it is opened, so nothing
  holds it open while the game runs. A 117 file written into a profile folder is listed by the game as a new save.
- **Unchanged is byte for byte.** A save that is opened and written without a change, or with an edit to the value it
  already has, is the original's bytes.
  - 117 keeps the original file, because the game leaves stale blocks in its archives. The author's 3.4 MB
    `Session Backup` holds 2.9 MB of them, and a rebuilt archive differs.
  - 2070 keeps every part whose tree writes the document that was read.
  - A **changed** 117 save is rebuilt compact: the stale blocks are dropped, and the archive's directory points only at
    the four parts.
  - A changed 2070 part is packed anew. It is about 14 % larger than the game's own zlib output, which is valid for a
    reader. No zlib setting reproduces the game's output. The game does not check the preamble's hash, so a changed save
    keeps the original's 24 bytes and no hash is computed.
  - A 2070 edit reads the original once, changes a copy of `save.sww` (and `stats.xml` for the human's credits) and
    leaves `game2.xml` alone, so the load list's `BuildCounter` and add-on flag are the original's.
- **The name of the new file** is `<name> (edited).<ext>`, then `(edited 2)`. Editing an edited save counts on from its
  own number instead of nesting (`x (edited 2)`, not `x (edited) (edited)`). The app reserves the file with an
  exclusive create, then writes it whole or not at all (`buildcache.write_atomic`, after it read the bytes back in
  memory). Two writes therefore never meet, and a failed one leaves nothing.
- **A value the form does not have is refused**, so a mistyped key does not write an unchanged copy. Money and GUIDs in
  the form are read in decimal (leading zeros and `,` are allowed; a GUID may be `0x...`), not by Python's base-0 rule,
  which rejects `0100`.
- **The thousands separator is the interface language's** (`edits.parse_value`). In English `1,000` is a thousand and
  the form refuses a point. In German `1.000` is a thousand. A point must have exactly three digits after it (`1.5` and
  `1.0000` are refused), and the form refuses a comma with a sentence that says it is the decimal sign. So the form
  never reads the same text as two different numbers without saying so.
- **A read can be stopped and replaced.** While a save is read, **Stop** at the right of the status line gives the read
  up. The save shown before stays the open one and stays writable.
  - A save picked meanwhile takes the place of the one being read, and the status line says so ("reading B instead of
    A").
  - The read that was given up ends at its next step (the file, the summary, the values), and its result is dropped.
  - A save picked while a file is being written is not opened. The status line says to open it when the write is done.
- **The game must not be running** when you load the written file. It saves over its own files only, but a running
  117 rescans the folder only when the load screen opens.

### Ships (117): the list and the delete of one ship

The **Ships** tab lists every ship of a 117 save, per session. The layout and the evidence are in
[`../formats/save-format.md`](../formats/save-format.md), "Ships".

- **What a row shows:** the session, the name and its number, the type (the ship's asset), the owner, the position,
  the health, the installed modules, the cargo (goods with their amounts, the slots used of all), the items it holds
  and the trade route it serves.
  - The name is the game's text for `VehicleTextGuid`. The number is `VehicleTextIterator`, shown when it is above 1
    ("Eloper (2)"). How the game writes that number is not checked.
  - The health is "undamaged" without `CurrentHitPoints`, else that many hit points.
- **A ship that travels** between two sessions is in no session's document. It is not listed until it has arrived.
- `saveedit/ships117.py` reads the list. It needs no installed game: the names come from the game's texts
  ("Names for GUIDs and options") when they are open.

**Delete this ship...** removes one chosen ship. The window first shows what will be removed and what is left, and
asks. The file is written as every other edit is: `<name> (edited).a8s` beside the original, read back before it is
renamed into place. `saveedit/shipdelete117.py` plans and makes the change.

The delete does what the game does when a ship is destroyed (save-format "What the game does when a ship leaves a
session"):

| Removed | Where |
|---|---|
| the ship's object | the sea area's `GameObject/objects` of its session |
| its unit | `SessionUnitManager/UnitSystem/Units` |
| its group behaviour | `GroupBehaviorHandler/Behaviors`, when the ship is its only member |
| its module effects | `data.a7s` `MetaEffectManager/LocalEffects` (the entry keyed by its ObjectID) |
| its meta object | `data.a7s` `MetaGameObjectManager/MetaObjectMap` |
| its place on its trade route | `data.a7s` the MetaID in the route's `Ships`; the route and its stations stay |
| the items it holds | the session's `ItemSessionManager/ItemMap`, for an item with no effect running and no quest |

- **Set to none:** another object's `Health/LastAttackerID` that names the ship. "None" is 0, which every object
  without an attacker holds. The game's own saves hold no `LastAttackerID` of a missing object.
- **Left as they are:** the places where the game itself keeps references to objects that are gone.
  - These are `AttackLocationHandler/UnitData` keys, other units' `Actor/Elements` targets, other ships'
    `TradeDescription/TargetShipID` and the messages of `NotificationSystem`.
  - The window lists them.
- **Refused, with the reason:** every other reference, so a delete never leaves one the game does not leave itself.
  - The window says what to do in the game first. The cases are:
    - the ship sails in a group (give it its own order);
    - it is at a harbor (loading or waiting);
    - it is in a fight or escorted;
    - it is about to sail to another session;
    - it carries land units;
    - a quest uses it;
    - it is an AI's ship;
    - it holds an item with a running effect.

**Tried and taken out: sinking a ship by its hit points.** A "Sink this ship" button wrote a new save in
which a ship the delete refuses was dead: `Health` got `IsDead` 1 and `CurrentHitPoints` 0, the two fields the one dead
object of a checked save (a factory building) stores, and nothing else changed. In the game the ship stayed at 0
health and did not sink, and a further hit did not kill it either; only the game's removal at the next step took it
out. The game does not look at a loaded ship's hit points on its own, so the button was removed. A delete that takes a
ship out of an AI's squads (`AIUnitManager/SquadsByID`, `UnitsToSquadIDs`) is not built, so such a ship stays refused.
  - A reference in any other place is refused with its path in the document.
- **How the references are found:** the app searches the ship's ObjectID as bytes in its session's document and in
  `data.a7s`, so it finds a place no sample showed too. A whole 8-byte value or an aligned word of a list counts. It
  does not search the storages (`StrgLrg`, `StrgSmll`), as their words are amounts. The MetaID is a small number, so
  the app looks it up only in the fields that hold MetaIDs.
  - It searches the ids of the items it removes and of the ship's module effects the same way. It refuses a match
    outside what is removed, with its path.
  - It looks up the id of the group behaviour it removes in the transfers' `GroupID`. It refuses a match there as a
    ship about to sail to another session.
  - Note: checked against a copy of the author's newest save. The item and effect ids were nowhere
    else, and each of the 19 transfers' `GroupID` was the group behaviour of the ship that transfer carries.
- **The write** removes the byte ranges from the session's document and from `data.a7s`, and moves the two name-table
  offsets in each tail by the change (`filedb.splice`; tags carry no size). It splices the changed session document
  into `data.a7s` as its new `BinaryData` and packs `data.a7s` afresh. It reads the written file back and checks that
  the ship is gone before it renames the file into place. The node count in each tail stays as it was, because it is
  only a capacity hint (save-format "Container").

What the whole autosave series says (evidence in save-format "A ship that is lost or sold"):

- A ship that the human lost, and a human ship that left without a fight, leave the same traces in the documents,
  except for a fight's own records. Neither gets a `LostShips` entry, and the route stays. So the delete as built
  (a ship that is gone, no `LostShips` entry, the route kept) matches both. Whether the game treats a sale differently
  is not shown: the sample holds no sale I could tell apart.
- The game keeps `AttackLocationHandler` keys, a lost ship's message and the targets of units that were shooting at
  it. The delete keeps the same, so it stays as close to the game as it is.

Plan for the cases the delete refuses today. Each step is a change of the delete, made only after the in-game check
of the plain delete passes:

| Refused case | What the game does (series) | Plan for the delete |
|---|---|---|
| at a harbor (`CurrentTradePartnerArray`, `WaitingQueueMap`) | sets the slot to 0 and removes the queue entry | set the slot's 8 bytes to 0, remove the queue entry; no refusal left |
| in a group | the old group behaviour is gone in all 32 cases and the others sit in a new one; no shrink in place seen | remove the ship from `ActiveMemberIDs`, `PendingMemberIDs`, and clear `Command/EscortObjectID` and `TargetObjectID` that name it. Whether the group behaviour copes with a smaller `ActiveMemberIDs` is the open in-game check, so keep the refusal until it passes |
| in a fight or escorted | clears the unit targets, `Command/TargetObjectID`, `EscortObjectID`, `AttackLocationInstruction`, battle entries and projectiles; keeps the attack keys, `Actor/Elements` targets and messages | set the value to 0 (a scalar) or remove the entry (a list), keep the three kept kinds; battle entries and projectiles are lists of records, so remove the whole record |
| about to sail to another session | removes the `QueuedTransfers` entry with the ship (256, 690) | remove the entry whose `TargetGameObject` is the MetaID; its group id then names no behaviour |
| carries land units | not in the sample: no ship that carried units vanished | keep the refusal; the land units' meta objects and their carrier fields have to be read first |
| used by a quest | removes `ResultObjects`, `TaggedObjectGroups`, `InteractiveUIsPerParticipant`, `InfoLayerData`, condition lists (`VehicleObjects`, `TargetObjects`, `ObjectSettings`, `EscortShips`, `TargetIDs`); keeps 4 of 18 `StorylineLinkedObjects` | keep the refusal while a quest is running on the ship: those lists feed running conditions, and the series shows only the finished result. Allow the delete when only `StorylineLinkedObjects` names it |
| an AI's ship | removes squad entries, `Pirate/Warships`, `ConstructionAI` trade and transfer lists, `ShipHandler` entries | keep the refusal: a rival's ship is not what the Ships tab is for |
| an item with a running effect | removes four of five items of ship 172, one stays | keep the refusal |

What stays unknown:

- whether the game accepts the result (not loaded yet; the in-game list below);
- whether the counters (`GameObjectIDCounter`, `NextMetaGameObjectID`) must change. They are left: the game leaves gaps
  in both when ships are destroyed.

A read-only run over a copy of the author's newest save listed 242 ships in three sessions in about 10 seconds; 37 are
the human's. Planning a delete takes 7 to 15 seconds per ship. Of the human's 37 ships, 27 would be deleted. The 10
refused ones are 5 ships at a harbor, 2 about to sail to another session, 2 that a quest uses, and 1 that holds an
item with a running effect. A delete of one ship written from that copy read back with 241 ships, its meta object
gone and only `data.a7s` changed.

Note: researched and built, from the author's autosaves of that day (117 update 3.0).

### What stays read-only, and why

- **Anything the game derives from something else.** Examples are a good in a 117 storage without the economy that
  feeds it, a population count without the houses, or an owner without the buildings. After such a change the stored
  state would disagree with itself. The storage layouts (`StrgSmll`, `StrgLrg` beyond the balance's last word) are not
  decoded anyway.
- **Game setup and difficulty.** They are copied into the sessions when the game starts. A changed `Setup...` value in
  the header alone would only change the load list.
- **The mod list.** Removing a mod from `ModActivationInfo` does not remove the mod's objects from the sessions. The
  game's own question on load ("Conflicting Mods") is the place to change it.
- **The other games' saves.** No sample pinned their layout, so they open as trees.
- **The tree.** It shows every value with its bytes and readings (integer, float, text) but edits none. A raw edit of a
  value whose meaning is unknown is exactly what this app does not offer.

## The window

- **Left: the saves.** A game box (every game) and the saves found in its folders, grouped by profile (117, 1800) or
  account, newest first, with size and time.
  - **Open a file...** takes any other file. It is read as a save of the game shown in the box where that game writes
    the file's extension (1404 and 1701 write `.sww` as 2070 does), else as the game the extension belongs to.
  - Opening reads the file once into memory off the window's thread, and the summary is then made, also off it.
  - A save whose editable values do not read (a damaged `data.a7s`, a layout the reader does not know) still opens.
    Its summary says why, the tree shows it, and the Values tab is read-only.
- **Summary** tab: version and file version, the save's name and profile, times, the mods and DLCs, the players with
  their money (2070: and licences), the sessions with their islands (owner, goods tracked), the game setup, population
  and quests, and what the reader could not read. A 2070 save adds the warehouses (island, player, capacity, goods and
  items) and the used items, upgrades and effects of each player.
- **Tree** tab: every part of the archive and, inside, its document as a tree. The tree is made a level at a time as
  you open it (a 117 session is read when its `BinaryData` is opened). A value shows its size, its bytes and its
  readings. A filter finds nodes by name in what is read.
- **Values** tab (until a save is open, the right side shows a card with **Open a file...** instead of the tabs): the editable values of the game in a form, with the original next to each field. **Write a new save**
  writes the file next to the original (see above) and says where.
- **Ships** tab (117): every ship of the save in a table ("Ships (117)" above). The ships are read the first time the
  tab is shown for a save, which takes a few seconds per session. **Delete this ship...** asks first and lists every
  place it changes or leaves. A ship it refuses is said with the reason.
- **Mods** tab: the mods this save needs (117, 1800). It shows each mod's ID and version, and whether the installed
  mods have it: installed in the same version, in another version, or missing. The installed mods are the mod loader's
  folders of the game, as the Mods app finds them. **Show in the Mods app** opens the Mods app on that game. The app
  only reads the mods; it never switches a mod on or off.

Every read and write runs off the window's thread (`suite.background`). The window shows "reading..." and stays usable.

## What to check in the game (the list)

- [ ] 117: a save written by the app without a change loads (it is the original's bytes, so this checks only the
  listing under the new name).
- [ ] 117: a save with a changed company name, colour, logo, portrait and save name, written by the app, is listed
  and loads with them (the `save` command's result, now from the app).
- [ ] 117: a save with changed money for the human and for a rival loads with both balances.
- [ ] 2070: a save written without a change: the file is the original's bytes, so it must load (a control).
- [ ] 2070: a save with changed money is listed with the new money in the load list (`stats.xml`), loads, and the
  player has the new balance.
- [ ] 2070: a save with a rival's credits changed loads, and the rival has them (the diplomacy window or a trade shows
  them).
- [ ] 2070: a save with changed licences loads and the info bar shows them (the game's cap is 9,999).
- [ ] 2070: a save with a changed stock loads, and the island's warehouse shows the tons.
  - A good that the store lacked and the app added shows in the warehouse's list and can be traded.
  - A stock above the capacity (the app allows capacity plus 10 t, measured) is accepted without a message. If the game
    cuts it, the cap in the app's refusal is wrong.
  - A rival's changed stock on the sea (island 0) is the rival's start stock: check what a rival does with it.
- [ ] 1800, 2205, 1404, 1701: a save of each opens as a tree, its parts are read, and the summary says what its note
  says. There is no sample on the author's machine. A wrong summary here is a wrong guess about the layout, so please
  report it.
- [ ] 117: the Islands table's **Stock** of an island you know (your capital's goods) matches the in-game stock. If it
  does not, "AreaEconomy/StrgLrg is the stock" is wrong for that save.
- [ ] 117: the **Trade storage** column: what are those goods in the game (the role is only inferred)?
- [ ] 117: a save with one ship deleted by the Ships tab loads, and the ship is gone.
  - Its trade route is still there with its other ships and its stations.
  - The other ships of its session and their groups sail on as before, and no message or harbor waits for the ship.
  - Saving that game again and loading it works too.
  - The ship's name in the table is the one the game shows; a second ship of a name shows its number ("Eloper (2)").

## Status

- Built: the finder, the reader of every container above, the 117 and 2070 summaries, the 117 and 2070 edits, the mods
  list and the window.
- Also built:
  - names for GUIDs, options and text ids ("Names for GUIDs and options"), in the interface language;
  - the decoded 117 storages and the goods of every island (`formats/storage117.py`, `tests/saveedit/test_saveedit_names.py`);
  - the summaries of the other games ("The other games", synthetic only);
  - the 117 ships and the delete of one (`saveedit/ships117.py`, `shipdelete117.py`, the Ships tab `shipspanel.py`;
    `tests/saveedit/test_ships117.py`, `test_shipdelete117.py`).
- The three archive readers are one read (`CRdaArchive.read_all`), each with its own checks. 
- Tests: synthetic saves (`tests/saveedit/test_saveedit.py`), the window offscreen (`tests/saveedit/test_saveedit_window.py`), and
  read-only over the saves found on the machine when the game's variable is set (`tests/saveedit/test_saveedit_installed.py`:
  the originals are only read; the unchanged write goes from a copy into the test's own folder).
- 2070: the credits and licences of every player and the goods of each warehouse are edited (`formats/savegame2070world.py`,
  `saveedit/edits2070.py`; `tests/saveedit/test_save2070world.py`). A stock edit and a licence edit of the largest save
  read back from a copy (`test_saveedit_installed.py`); a repack of all 15 saves reproduces them. Items, used items and
  research are shown or absent, not edited.
- Run on the author's machine: 117 (31 saves found; the newest, oldest and largest read, the islands of a 97 MB
  `data.a7s`) and 2070 (15 saves) pass. 1800, 2205, 1404 and 1701 skip (no saves). `tests/saveedit/test_saveedit_installed.py`
  also decodes and names the stocks of the newest save against the installed 117 (the storage evidence is in
  `../formats/save-format.md`).
- In the game: nothing yet (see the list above).
- Not built: editing a stock (the trend rings must agree, and they are not decoded), and anything read from a real
  1800, 2205, 1404 or 1701 save.

Note: built, and run on one machine only.

Next: [The Converter app](converter-app.md). See also: [Anno 117 savegames (`.a8s`), and how to edit the player without loading one](../formats/save-format.md), [Anno 117 saves: the emperor and the reputation with him](../formats/save-emperor.md).
