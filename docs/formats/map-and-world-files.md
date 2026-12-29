# Map and world files of the games

This page covers the files that hold a game's session maps and worlds, and how each game loads and mods them. They are
Anno 117's and Anno 1800's map templates, Anno 2205's session maps, and the worlds and random-map templates of Anno 2070,
Anno 1404 and Anno 1701. [The Maps app](../apps/map-editor.md) works on them.

## The files per game

### Anno 117 and Anno 1800: map templates

A session's map is a **map template**: three files side by side.
They are read from the 51 templates of 117 and the 93 of 1800.
[`filedb.md`](filedb.md) describes FileDB.

| File | What | Layout |
|---|---|---|
| `<name>.a7tinfo` | the template: size, playable areas, the elements | FileDB (117: v3; 1800: v1 75, v2 1, v3 17) |
| `<name>.a7t` | the empty session the template starts from: terrain, grids, camera, objects | an RDA V2.2 archive with one `gamedata.data` (FileDB); 1.5 MB for an empty 2048-tile frame, 70 to 134 MB for 117's templates (two height maps of 4097 x 4097) |
| `<name>.a7te` | the editor's level header | XML text: `Dimensions` (X, Z), `ChunkSize` (64), one `Chunk` per 64-tile chunk; 1800 ships one with every template, 117 with 50 of 51 |

The `.a7tinfo`'s root `MapTemplate`:

| Field | What |
|---|---|
| `Size` | two int32, the map's edge in tiles (117: 2048, 2688 the DLC's enlarged maps, 2560 Aegyptus; 1800: 1408 to 2560) |
| `PlayableArea` | four int32: x0, z0, x1, z1 in tiles; outside it the camera and ships stop (the margin: 117 20/28 tiles on the pool maps, 10 on the campaign's; 1800 100 to 434) |
| `InitialPlayableArea` | the same, the area before an enlargement (117's enlarged maps, 1800's 13 enlarged maps); zero when unused |
| `EnlargementOffset`, `IslandShift`, `IsEnlargedTemplate` | 117: where the base map lies inside the enlarged one (always 0, 0 in vanilla), a shift (always 0), the enlarged map's mark |
| `RandomlyPlacedThirdParties` | a list (empty in every vanilla template but one of 1800's) |
| `ElementCount` | the number of `TemplateElement`s |
| `TemplateElement` | one per element: `ElementType` (absent 0, 1, 2) and `Element` |

The three kinds of element:

| `ElementType` | Kind | `Element` holds | Vanilla 117 / 1800 |
|---|---|---|---|
| absent (0) | a **fixed island**: one island file at one place | `Position` (two int32, the grid's corner, on 8 tiles), `MapFilePath` (UTF-16), `Rotation90` (0..3), `IslandLabel`, `FertilityGuids`, `RandomizeFertilities`, `MineSlotActivation` (117) / `MineSlotMapping` (1800), `RandomIslandConfig/value/Type/id` and `Difficulty/id`; 117 also `FertilitiesPerAreaIndex`, `FertilitySetGUIDs`, `IslandSize` | 120 / 176 |
| 1 | a **random slot**: the map generator puts a pool island there | `Position`, `Size` (absent Small, 1 Medium, 2 Large, 3 XL), `Difficulty`, `Config/Type/id` (absent Normal), 117 `Locked` | 1,024 / 1,498 |
| 2 | a **start position**: where a player's ships start | `Position` only (117 `Locked`) | 87 / 234 |

Island types (`IslandType`, the same IDs in both games, [`enums-117.md`](enums-117.md)): 0 Normal, 1 Starter, 2 Decoration, 3 Third party, 4 Pirate, 5 Cliff island, 6 Reserved for a player, 7 Volcanic (117).

The size classes and their largest island come from the game's `MapGenerator` asset (2002538).
117 has Small 256, Medium 320, Large and XL 432, and Continental 2048.
1800 has Small 192, Medium 272 and Large 384.

The pool is the `RandomIsland` assets (117: 74, 1800: 187).
They carry `FilePath`, `IslandRegion`, `IslandDifficulty`, `IslandType` and, in 117, `IslandPlaceholderSize` (an untagged island counts as Small).
A placed island's own size is its `.a7minfo`'s `MapSize`.
Its pictures are the `_gamedata/<name>/` PNGs beside the `.a7m` (`mapimage.png`, `gamemapimage.png`, `activemapimage.png`, 117's `provincemapimage.png`).

Third parties and pirates are islands of their type: a fixed island with its file, or a slot of type 3 or 4.
The characters who own them are the `MapTemplate` asset's `FixedPreplacedParticipants` (117) or the session's setup (1800).
The `MapTemplate` asset ties it together. Its fields are:

- `TemplateFilename` (the `.a7t`; the other two are found beside it)
- `EnlargedTemplateFilename` with `EnlargeDLC`
- `IsUsedByMapGenerator`
- `MapTemplateType` (117) or `TemplateMapType` (1800)
- `TemplateRegion`, `TemplateSize` and `IslandSize`
- in 117, the `HorizonIslands` (models on the horizon, each at a world `Position` X, Y, Z: outside the map)

### Anno 2205: session maps

A 2205 session is one baked map (`<name>.a6m`, [`anno2205-map-format.md`](anno2205-map-format.md)).
The islands are part of its terrain. A template doesn't place them, and the session asset lists its areas by name.
There is nothing to place, so the Maps app shows 2205 sessions read only (the session's picture, its areas).
The Islands app edits them.

### Anno 2070, 1404 and 1701: world files

A map is a world file (`.www`). It is the tagged text of [`anno1404-world-format.md`](anno1404-world-format.md) and
[`anno1701-world-format.md`](anno1701-world-format.md), and `isd2070` reads and writes it byte for byte. The root is
`WorldConfig`:

| Game | Size | Islands | Start places |
|---|---|---|---|
| 2070 | `Width`, `Height` | `Islands`: `v` / `IslandConfig` with `Name`, `Filename`, `PositionX`, `PositionZ` (the top-left corner), `Width`, `Height`, `Direction` (0..3), `Type` (0 normal, 1 underwater build, 2 starter, 3 third party, 5 decoration) | `ArkSlots` (`x`, `y`) |
| 1404 | `Width`, `Height` | the same `IslandConfig` (types 0 regular, 1 main, 2 start harbor, 3 corsair, 4 decoration, 5 Venetian, 6 volcano) | none in the world; the setup places the players |
| 1701 | `m_Width`, `m_Height` | `IslandConfig` with `m_Name`, `m_GOPFilename`, `m_XPosition`, `m_ZPosition`, `m_Width`, `m_Height`, `m_IslandDirection` | `PlayerPositions` (`x`, `y`) |

The playable area is the whole world (no margin field).
The island's picture is `<island>.png` or `<island>_minimap.png` beside its `.isd`.
A world entry's `Width` and `Height` are its island's (every vanilla entry is square).
An island added or swapped takes the file's own `Width`.

### Anno 2070, 1404 and 1701: random-map templates

The random maps of these games are `.tww` files.
They use the same tagged text, which the Toolbox reads and writes byte for byte: 54 files of 2070, 72 of 1404 and 170 of
1701. The root is `RandomMapTemplate`. Its fields are:

- `Name`, `Width`, `Height`
- `IslandTemplates` (`k` / `v` / `Island`)
- `ResourceProfiles`
- `PlayerPositions` and `PlayerPositionsEasymode` (`i` with `x`, `y`; empty in 2070 and 1404, four places in 108 of 1701's)
- 2070's and 1404's `WorldLightProfiles`
- 1701's `Islands` (empty) and `HIDObjectConfigs`

An `Island` is a placeholder the game fills with an island of its size and climate:

| Field | What | Values |
|---|---|---|
| `Rect` | `left`, `top`, `right`, `bottom` in tiles; `top` is the smaller z | always square; edges 2070: 96, 128, 144, 160, 208, 256; 1404: 112, 160, 208; 1701: 64, 96, 128, 160 |
| `Type` | 2070 and 1404 | 2070: 0 to 4, 1404: 0, 1, 2, 3, 5 (the world entries' types: 2 a start island) |
| `Climes` | the climates the island may come from, bits | 1, 2 (1701 also 3; eight 1701 islands write `Clime`) |
| `Cultures`, `Fertilities`, `Resources` | 1701 only, bits | edited as numbers; a new placeholder takes the ones of the entry it copies |

The Maps app shows each placeholder as a random slot whose size is one of the game's edges.
The panel edits its edge, type and climate bits. For 1701 it also edits the culture, fertility and resource bits. I
haven't read what each bit stands for.
Start places are 1701's `PlayerPositions`. The Toolbox keeps the easy mode's list as it read it.

## How a map is loaded and modded

- **117 and 1800.**
  A new game takes a session's `MapTemplate`.
  That is a random one of those with `IsUsedByMapGenerator` of the session's region, size and type, or the one a session
  names.
  The generator puts the fixed islands where the template says.
  It fills each random slot with a pool island of its size and type that isn't used yet.
  It starts the ships at the start positions.
  A mod can change a map in two ways, and the mod loader reads both.
  **A file at the vanilla path** replaces the template for every new game (the way TAMPER and the Community Map Editor
  work).
  **A new path plus a `MapTemplate` asset** added by ModOps adds a map beside the vanilla ones.
  Savegames keep their islands, and only a new game reads the template.
- **2070, 1404 and 1701.**
  The game reads the world file when the scenario or map starts.
  There is no mod loader.
  A changed world goes into an archive that wins over the game's own. The Toolbox's project build does this
  ([`../start/suite.md`](../start/suite.md), "Build and install").

See also: [The Maps app: a user's guide and the files behind it](../apps/map-editor.md), [FileDB, the tree format of the new engine's level files](filedb.md), [Anno 2205 session maps (`.a6m`)](anno2205-map-format.md).
