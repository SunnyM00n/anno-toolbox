# Islands app: islands and modes

This page explains how the Islands app works for each game and each mode: the islands it opens, the slots, herd areas,
map pictures and session settings, the ground edits of vanilla islands, and what is built for each other game. The
guide to the app is [the Islands app](island-editor.md).

## Islands and modes

In the code, each game's own part sits in `islandkit/formats/`, with one package for each island format family:

- `a7m/` for the new engine's FileDB islands and maps (117, 1800: `.a7m`; 2205: `.a6m`)
- `isd/` for the `.isd` of 2070 and 1404
- `isc/` for 1701 (its `.isd` and the `.isc` header beside it)

Each package's `__init__.py` names its modules and where to start. What every game shares (the edit document, the
brushes, the lists, the build jobs) stays in `editor/`.

Each game's tab has three lists:

- **Native**: the game's own islands. "Edit" opens one, and saving starts an edit of it: an edit file in the
  workspace's `island-edits/` (`117_<island>.json`, `2070_<island>.json`, `1404_`, `1701_`, `1800_`, `2205_`). The
  game's own file never changes. The edits are applied when the island is built.
- **Edited**: native islands with an edit file: edit again, build, build and install.
  - 117 islands build into the mod `anno117-islands`.
  - 2070 islands build into 2070's `patch9.rda`.
  - 1800 islands build into the mod `anno1800-islands` (Anno 1800 editing below).
  - 2205 sessions build into an archive and the game's file index (Anno 2205 editing below).
  - 1404 and 1701 islands build into an archive of the game ("Other games" below).

**Groups**: the three lists show their islands in collapsible groups. A click on a header folds it. The search looks
through every group, and unfolds the ones it finds something in. An island with no known group is under "Other", and a
list whose islands all fall under "Other" stays flat. Grouping is a step of its own over whatever rows a list holds
(`editlists.group_rows`, `desktopislands.CIslandList(group_of=...)`). `islandgroups` decides where each island belongs.
It reads this from the game's own data and not from a list of names:

| Game | Group | Read from |
|---|---|---|
| 117 | Latium, Albion | the province folder in the island's path (`provinces/roman`, `provinces/celtic`) |
| 1800 | Old World, New World, Arctic, Enbesa | the `IslandRegion` of the island's `RandomIsland` asset in `assets.xml` (Moderate, Colony01, Arctic, Africa); an island with no such asset (rivers, campaign, scenarios) takes the region its file name or folders say (`colony02_`, `campaign/moderate`) as those assets pair them; else `Scenario NN` from the path |
| 2205 | Earth, Arctic, Moon, Tundra, Orbit | the session's name (`[event_]session_<region>_NN`); the meta maps are Other |
| 1404 | Occident, Orient, Campaign, Scenarios, Test Islands | the folders under `islands/` (`north` is the Occident, `south` the Orient) |
| 1701 | North, South, Campaign, Scenarios, Natives, ... | the same folders, an add-on's `addon01` level folder skipped |
| 2070 | Normal, Underwater, Campaign, Scenarios, World events, Deep Ocean, ... | every `.isd` of the archives (below): the folders, and for a scenario island the scenario's name from the game's own data |

Only the display names of a game's own keys are a table (`islandgroups.LABELS`). The groups of 117, 1800 and 1404 come
in the game's order, and the rest alphabetically. A built island is grouped by the group of its 2070 source. Anno 1800's
Cape Trelawney has no island region in the game's data, because it is a session of the Sunken Treasures DLC. So it isn't
a group. The editor doesn't guess what the data can't say.

**2070's list** holds every island the archives have: the base game, patches and the Deep Ocean add-on (`addondata/`).
There are 384 in all. The editor finds them through `overlay.CSourceTree` (`islandkit/formats/isd/islandlist`). The pool's
islands (`islands/normal` and its `ecomod` variants) are listed by their stem. Every other island is listed by its path,
because stems repeat (a campaign's `n_s01` isn't the pool's). The groups come from the folders and the game's data. The
`ScenarioMission` assets give each scenario its name and its `.www` world, whose `IslandConfig` entries name the islands
it places. An island that no world names takes its folder's scenario:

| Group | Islands |
|---|---|
| Normal / Normal · Ecomod | 79 / 54 (the pool the random maps and the continuous game draw on) |
| Underwater / Third Parties | 37 / 6 |
| Campaign · Chapter 01, 02, 03 | 16 / 12 / 21 |
| Scenarios · Scenario07, Scenario08, Sudoku, Scenario05 / Scenario03 (multiplayer), DLC 01 Scenario01, DLC 01 Scenario02 | 1, 1, 1, 1, 1, 2 |
| World events (and World Event 01, 02, 04, 05) | 1 (23, 23, 5, 4) |
| Deep Ocean · Underwater, Third Parties, Scenarios · Mission 01 - Tsunami Disaster, Mission 03 - Electricity Transmission, Mission 04 - `Hostile Takeover`, Mission 05 - Story Conclusion | 46, 3, 3, 3, 1, 2 |
| Test worlds · four folders, Benchmark | 28, 10 |

The data has no North / South split for 2070 (those are 1404's folders), and no archive but the add-on's brings islands
of its own. An island opens in Anno 2070 editing through the reader that the pool's islands use
(`islandkit/formats/isd/edit`). The edit file of a non-pool island is named by its folders
(`2070_data-islands-campaign-chapter-01-n_s01.json`), and the pool's keep their stem names.

Which tools an island offers follows its kind (`desktopeditor.modes`):

- A built island or an island file: every tool but the path blocker brush (only 2070-format islands have path blockers)
  and the two sea and grid brushes of a vanilla island (the active map and the surf).
- A vanilla 117 island: every tool but the path blockers. The editor writes its ground edits with its render data
  ([Ground edits of vanilla islands](#ground-edits-of-vanilla-islands)).
- An 1800 island: every tool but the forest and the path blockers.
- A 2070 island: every tool but the active map and the surf.
- A 1404 island: all but the forest, the active map and the surf (objects and Place, the spray, heights, paint, rivers,
  lakes, coast lines, path blockers).
- A 1701 island: everything but forest, blockers and the active and surf maps.
- A 2205 session: objects, heights, paint, water and the spray.
- A view-only island: only Select.

The label in the status bar says which game the island is for and whose rules draw it.

**Anno 117 editing**: "Edit" on a 117 island opens the vanilla island itself. The edit file records it as `"source"`
and records how it is saved as `"target"`:

- `replace`: the mod carries the island at its own path, so every game that rolls it gets the edited one.
- `new`: a copy as `data/anno2070/islands117/<island>_edit/`, with the original's `_gamedata` and a `RandomIsland` asset
  copied from the original's, so it joins the pool next to it.

The island of a `new` target gets a GUID. Unless a numbering is handed to the build, "Build & install" gives it a number
derived from the island's path, so the same island gets the same number at every build. A numbering that is handed to
the build, such as a project's own range or a port's, keeps its numbers.

`islandkit/formats/a7m/edit117.CIslandFile` opens the `.a7m` and offers what `islandedits` works on. So objects, effects,
editor-only objects and forest edit as on a built island. The editor writes heights, paint, rivers and lakes into the
island and its render data (below). It opens the island as `islandkit/formats/a7m/edit117.CVanillaEditor`. Its water tool
edits the island's own rivers and lakes, and its palette is the island's own material set. "Build & install" writes
every 117 island with an edit file into `anno117-islands`, with the `_gamedata` files a ground edit changed beside it.

**Anno 2070 editing** (islands for Anno 2070 itself): "Edit" on a 2070 island opens its `.isd` directly
(`islandkit/formats/isd/edit`).

- The terrain comes from the chunks' heightmaps, and the ground from their texture layers.
- The editor reads every object of the island, trees included (6,858 on n_l03), with the model its asset names. It reads
  the models from the game's own files (`models/modelread`, drawn by `islandkit/othergames/modelviewer`). Each `.rdm` becomes one part
  for each material. The editor leaves the terrain cut-outs out, draws water on the water shader, and draws leaves as
  banners as the game does. A model that doesn't read is a marker, listed in the Log.
- A library model is placed as it is.
- An object is named by its `m_ID` (`"2070:<id>"`), which the `.isd` keeps.
- Objects move, turn, scale, go and come from the library (trees, rocks, vegetation and props: the `Nature` and `Simple`
  groups). Resources, mines and herds only move.
- The Height brush changes the chunks' heightmaps and the logic grid `m_HeightMap_v2` (1404: `m_HeightMap`). A tile's
  value is its mean corner height x 1024. A chunk out at sea has no heights, and an edit that reaches it turns it on (in
  `UsedChunks` too).
- The Paint brush paints 2070's ground textures into the chunks' layers. The painted layer gains the stroke's cover, and
  the layers above it lose it. A chunk without the layer gets it on top.
- The Forest brush plants tiles that the build turns into tree objects, one for each tile. The trees are of the
  island's six commonest trees, chosen and turned for each tile as the view drew them (`forest_kinds`, `tile_pick`).
  Clearing deletes the tree objects under the brush.
- A prop carries its transform twice, in its object and in `PropertyMesh/m_RenderParameters` (header, position,
  orientation, scale, tint). The editor writes both.
- "Build & install into 2070" writes every edited island into a `patch9.rda` with the game's own files of that archive
  (24 credits texts), and puts it in place of the game's.
- After height edits, the editor redraws the island's far-view texture (`<island>_2070_0.dds`: A8R8G8B8 with mips, the
  island stretched over a power-of-two square, rows from the far edge). A (the land) and G (a band along the coast) come
  from the edited heights, by tables read off the vanilla islands. A matches at r 0.99, and G at 0.78-0.90. R and B are
  a grey picture of the ground with shading of its own (a mix of the ground textures explains only R² 0.6 of it). They
  stay the vanilla island's.

The water tool (`islandkit/formats/isd/water`, `sessionpath`) edits what the `.isd` keeps of the water.

- **Rivers**: the points move and their widths change. 2070 names a point `p` / `w`, and 1404 `position` / `width`. The
  edit file's `rivers` index counts the rivers that have two points or more. A river the edits don't touch keeps every
  byte. An edited one gets its build blocking outline (one bank forward, the other back, half a width either side of the
  points: vanilla's within 0.02 tiles on average) and its path blocking cells redrawn. The vanilla cells follow no
  outline rule that was found. In 2070, 27 % of the cells differ either way from any half-width tried. 1404's lie in the
  outline plus 0.25 tiles to within 3 %. So the redrawn cells are every half-tile cell within 0.25 tiles of the outline.
  There are never fewer than vanilla's: a quarter more in 2070 and 3 % more in 1404.
- **Lakes**: you edit the level (`m_WaterHeight`), not the outline.
- **Coast building lines**: a point moves over the ground (`coast`, x and z). The directions for each segment stay, and
  with a hand-added point each segment takes the nearest old one's. On a built island the coast lines are the island's
  own: the numbered building lines first, then the shore lines (`<island>.water.json` `coasts`).
- **Path blockers**: the Block / Free brush (B) paints cells of half a tile into `path_blockers` (`"cx,cz"` ->
  1 or 0, only what differs from the island).
  - 2070's `m_HeightPathBlockerLayer` is the layer shown and written. It has 2 cells for each tile, and marks ground
    above about 7 to 10.5 units (F1 0.86-0.91 for a height threshold). n_s02 matches nothing, so part of it is
    hand-painted.
  - 1404 has only `m_PathBlockerLayer`, which it edits.
  - The editor leaves 2070's general `m_PathBlockerLayer` alone. 44 of the 285 islands have height-layer cells outside
    it, and the game combines the two.
  - Without a stroke, the editor writes the vanilla layers back as they were. The height brush doesn't recompute them.

Older edit files have shore line numbers that point one block too far, because area lines used to come between the
building lines and the shore lines of a built island. The current order was checked by moving a building, an area and a
shore line of `n_l03` through the session and building with the saved file: those three lines moved and no other
changed.

**Construction area.** `AreaIDs` (`GameSessionManager`) is a sparse grid of 16-bit area IDs, one value for each tile.
0x2001 is the construction area (the island flag 0x2000 with area 1), and 1 marks the tiles outside every area. A
continental donor holds more IDs (0x4001 and others). The edit file keeps `area` = `{"x,z": 1 or 0}` (1 the
construction area, 0 none), only what differs from the island.

- Active map's Add area and Remove area options (on the cell tool's brush) draws it as an outline of the
  area.
- The brush isn't offered a tile of another area ID (`allowed` of the island JSON's `area_grid` holds the tiles with
  0x2001 or 1).
- The editor lists a hand-written edit for such a tile, for a tile off the island or for an island with no grid as
  unmatched and leaves it out.
- The 117 editing path (`groundedit`) and the island build for a 2070 island (`islandedits.apply`, after the island's
  own area is written) both set the tiles through `islandedits.apply_area`.

What the construction area is for: slots, buildings and roads can be placed on it only. A free slot's menu opens for the
player's construction area, so painting it makes a tile buildable or not. The game's size class counts the land tiles,
not these.

**Blocker shapes.** 2070 keeps two lists of polygons in the island (1404's islands weren't read for them):

- `BuildBlockerShapes`: where nothing may be built. The 285 islands of 2070 hold 1,258 shapes of 3 to 234 points.
- `CamBlockerShapes`: the camera's limits around the island (222 shapes).

Each item holds one `Polygon` of fixed-point `x, z` pairs in tiles, and nothing else (checked over all 285 islands). The
edit file keeps `blocker_shapes` = `{"build": {"k": {"points": [[x, z], ...]}}, "camera": {...}}`. `k` counts the
shapes with three points or more in file order. A shape with fewer is left alone. The editor reports an entry whose `k`
matches no shape or holds fewer than three points as unmatched. The water tool moves a point over the ground (red
polygons for build shapes, blue for camera shapes). The editor writes the points back as the polygon's pairs.

The built island holds no shape. The build keeps 2070's build shapes as the holes of the construction area it writes
(`buildable_mask`: tiles inside a shape aren't buildable, the river banks excepted). The edit file of a built island
(`a2070_<island>.json`) therefore takes the same `blocker_shapes["build"]`, and the build uses the moved polygon for
that mask. Its `<island>.water.json` lists the shapes as `blockers` (`{"points": [[x, z], ...]}` for each shape, in the
island's tiles and numbered as 2070's, before any edit), so the editor shows them on the built island. Camera shapes
have no counterpart in 117 (it reads them for the underwater mode only) and aren't part of the island's edits.

### Slots, herd areas, map pictures and session settings

Each part below says where its code is, what its tests cover and what no game has seen yet.

**The slot list** (`islands/slotlist`). `ObjectMetaInfo/RandomSlotObjects` of the `.a7minfo` lists the slot objects of
the island, for each slot asset. It holds an attribute `#32768` with the asset's GUID, then a node `#1` whose children
`#1` each hold `ObjectId` (the object's `ID`, eight bytes) and `Position` (three floats). The map generator reads it to
decide which slots an island offers (island-slots "117's slots"). Vanilla lists every slot object of the island, in
asset order. On `roman_island_medium_03` there are three slot assets with 3, 2 and 3 entries, and each position is the
object's own.

The island build used to write the list once, when it placed the slots. So when you moved, deleted or added a slot by
hand, the list stayed as it was. The build now brings it in line after the edits (`islandedits.refresh_slot_list`,
`slotlist.refresh`):

- The assets the list names keep their order, and their slots keep theirs.
- A slot whose object is gone is dropped.
- A slot that moved takes its object's position.
- An object of a listed asset that isn't listed yet is added at the end.

The report says how many (`slot list`), and a vanilla island's `.a7minfo` is written when it changed. The Checks tab
reads the standing slots against the listed ones for each asset (`CEditSession.slot_rows`; island JSON `slot_list`). A
difference is a readout, since the build lists what stands.

**Area tiles** follow the area grid. An edit of the area grid (the area brush) changes how many tiles each area holds,
and an island of 448 tiles or more stores those counts in its `.a7minfo` (`AreaTiles`, one count for each area kind). The
build recounts them from the saved grid and writes the `.a7minfo` with them (`areatiles.refresh`; the report says
`AreaTiles recounted`), and the island port writes them the same way after it sets the area ids. An island that stores
no counts gets none. The Checks tab's file checks name a count that disagrees with the grid.

**Deposits** aren't part of an island's files. The map generator draws the island's stock of a resource from the slot
list and the settings (island-slots "2070's rules", "117's slots"). So there is nothing on the island to edit but the
slots themselves, and the editor shows what stands.

Edit > Slot list (`desktopslots`) lists the slots by asset:

- what the file lists
- what stands after the edits
- what the build will list
- what the map generator reads of the asset: `MapGeneratorSlotCount` of them, or all with `ActivateAll`

The generator's numbers are the island JSON's `slot_generator`. The editor reads them from the mod's asset first, then
the game's, following base assets (`CAssetModels.value_of`).

**The Slots tab** (`desktopslotstab`, `slotkinds`). The objects list has two tabs, objects and slots. Slots lists the
island's standing slot objects (not deleted ones) with kind (the asset's `SlotType`, else its name), name, GUID and
position. The search takes any part of kind, name, GUID or template. The kind list narrows to one kind. A click selects
the slot and flies there, as a click in the objects list does.

A slot is an object whose asset has the template `Slot`, `Slot_Marsh`, `WorkAreaSlot` or `WorkAreaRiverSlot`
(`slotkinds.read_assets`, the mod's assets over the game's; `IslandEditor.slot_assets`, once for each island). Anno 117
and Anno 1800 islands have the tab. 2070, 1404 and 1701 islands (an `.isd` / `.isc` file) keep their slots as objects
of resource templates, which the editor's baseline doesn't read. The editor doesn't read a 2205 session map's slots
(`CSlotManager`) yet. So for those games the tab says the editor lists no slots.

Beside the list sits the button Slot links, the slot linker of the port between 117 and 1800 (island-regions "Slots
between the games"). It opens a dialog with a row for each slot asset of the open island. Each row has the target
game's asset to select, with the rules' suggestion preselected and "left out" among the choices. The project keeps the
choices.

It isn't opened in the game's window yet, and its tests use a synthetic asset list and a fake window.

**Herd areas** (`islands/herdareas`). `AnimalManager/HerdGrid` is a bit for each tile where herds may walk. `HerdAreas`
holds one entry for each connected region of it (four-neighbour), carrying the region's tile count (`CellsCount`). The
rest of an entry, `BBox` and `RandomPoint`, is run-time state and zero in the shipped islands.

The edit file keeps `herd` (`"x,z"` -> 1 or 0, only what differs from the island). The build sets the tiles on land
that isn't a river. This is the island build's own rule, from `WorldManager/Water` and `RiverGrid`. It reports other
tiles as `unmatched`. The build draws the entries again from the grid (`herdareas.entries`). The island build shares
that function, so a built island's areas and an edited one's follow one rule. The build drops a patch under 40 tiles,
and says how many tiles it dropped. An island with no entry to copy takes the island build's `herd_template`, else the
edit is unmatched.

Active map's herd options (`cellbrush.CHerdEdits`, the active map's cell brush) paints the grid. The grid doesn't
store which animal walks where. The areas are the island's one roaming ground.

**Map pictures** (`islands/mappictures`). An island has four pictures: `mapimage`, `gamemapimage`, `provincemapimage`
and `activemapimage`. Each is a PNG with a BC7 `_0.dds` beside it. The editor redraws them after a height or a paint
edit of a vanilla 117 or 1800 island (`groundedit.apply`, the `pictures` of its report). A built island draws them from
its final heights and strokes in any case.

- It reads each at its own size and lays it over its tiles: `mapimage` over the grid, the others over the active
  rectangle. It doesn't model the margin pixels of vanilla's, one or three. The picture is stretched over the
  rectangle, an offset of under a tile.
- The province picture is data (slope, height and coast distance of the heights). The editor makes it again by the
  formula the island build uses.
- The colour pictures keep their colours:
  - The hill shade of the old heights is divided out.
  - The strokes are laid over what is left.
  - The new hill shade is multiplied in.
  - The alpha and the sea follow the new land.
  - Land that grew out of the sea takes the colour of the nearest land one pixel inside the old coast.
- A stroke is laid as the island build lays it (`islandground.stroke_cover`: the stroke's round soft brush times its
  strength, the colour blended by that cover). Its colour is the mean colour of the material's diffuse map
  (`terrain2070.material_color`, decoded in process). The colour of a material comes from the island's material set
  (`materialorder.set_files`: ID to the material file). For a 117 material the palette added, it comes from the edit
  file's `materials`.
- A stroke whose material has no colour (a set entry with no diffuse map) is left out of the pictures, and only the
  ground shows it.
- An underwater island (its highest ground under the sea) is redrawn in 2070's underwater look. Its land is counted
  from below its plateau (`mappictures.underwater_floor`).
- Not redrawn: the pictures of an island with none.
- The `_0.dds` needs the texture island build. Without it, the editor writes the PNG and the stale `_0.dds` stays, with
  a warning.

**Session settings** (`islands/sessionsettings`). `GameSessionManager/SessionSettings` holds three values:

- `GlobalAmbientName` (UTF-16): the ambient light preset, such as `amb_roman_01` and `amb_celtic_01`
- `VegetationPropSetName` (plain text): the set the vegetation props are drawn from
- `PlayableArea`: four int32 tiles x0, z0, x1, z1

The edit file keeps `session` (`ambient`, `vegetation`, `playable_area`). The build writes the values in the
attribute's own form. A value the game wouldn't take is `unmatched`, and so is a setting the island has no attribute
for. The game wouldn't take an empty name, or an area outside the grid or with its corners out of order.
`CEditSession.session_value` and `set_session` are what a form calls. `set_session` is one undo step, and a value equal
to the island's own takes the edit away. The Checks tab names a bad value. Light objects themselves place from the
library as models.

Edit > Island properties has a Session tab (`islandprops._session_section`). It uses the same `Section` / `Field` form
as the island's other settings, and `islandprops.set_values` writes it into `edits["session"]`.

- The ambient light is one of the game's ambient settings. These are the stems of `config/engine/ambientsettings/*.xml`,
  the mod's own included (`sessionsettings.ambient_names`). The game has 101 files, with the 46 `amb_` ones first, and
  the sampled pool islands use 6 of them.
- The vegetation set is one of the `PropSet` names of `prop_sets.xml` (`vegetation_names`).
- The playable area is four whole tiles.

The form keeps a name that the lists don't hold as you typed it (a mod's set the editor can't see). Nothing is checked
to load. In all 80 pool islands sampled, the area is the whole grid, so the form starts from the island's own numbers.

**Area kinds** (`islandedits.apply_area`). Besides 1 (the construction area) and 0 (none), the `area` edit takes the ID
of another area the island has (a continental island's 0x4001 and the like).

- A tile of the construction area, of no area or of another of the island's areas takes it.
- The editor never makes up an ID the island doesn't have.
- 0 and 1 still leave a tile of another area alone.
- The brush paints 0 and 1. The session reads an edit that names another ID as no construction area
  (`CAreaEdits._cast`).

145 shipped islands carry, besides 0 (outside), 1 (none) and 0x2001 (construction), the IDs 0x4001, 0x6001 ... 0xE001.
The DLC's continental island and the Egyptian quadrants and valley layers hold one to six of them, from a few to
118,000 tiles.

Active map's area options paint them. The island JSON's `area_grid` lists the kinds the island has and
their cells (`kinds`: `ids`, and `map` the zlib-packed index grid). The Area ID box names the ID the brush paints, and
`CAreaEdits.begin` takes a number above 1 as that ID. A tile takes a kind when it is none, construction or another
kind. A tile that is a kind in the island can't become none or construction (the build leaves it alone,
`apply_area`). A tile the edits painted gets its own state back when you paint that state again. The view outlines each
kind in a colour of its own.

The 117 build applies the `area` edits once, in the objects step. The ground step doesn't take them, so what matches
nothing is listed once.

**Tint pages** (`islands/tintpages`). A page is `_gamedata/<island>/tintmaps/<level>/<x>x<z>.dds`: BC1, 512 x 512, one
mip. The node of level L covers `16 << L` tiles. `roman_island_medium_03` has 320 tiles, with levels 0 to 5 of 20, 10,
5, 3, 2 and 1 nodes a side. That makes 233 + 66 + 20 + 7 + 3 + 1 pages, and the `Flags` of `TintMapLevels` name the
nodes that have one.

The page layout was measured on that island, with probes that weren't kept:

- The pages tile the island without overlap. The step across a page border (0.88 levels) is that between neighbouring
  texels inside a page (0.2 to 0.4), and no border texels repeat in the neighbour.
- Row r of a page is z = z0 + (r + 0.5) / 512 x span. The page's green channel correlates 0.26 with the coarse land
  mask this way round, against 0.18 to 0.23 any other way round. This is a fit, not the shader's word.
- A coarser level isn't the downsampled finer one. The mean difference is 3 to 5 levels on pages whose texels vary by 3
  to 9. So the pages of every level are independent images, and a stroke is laid into every level it reaches.

A texel is stored as YCC (`r` Cb, `g` Y, `b` Cr). The shader multiplies the albedo by `(2 x rgb)^2.2` of the decoded
colour. A stroke names the factor it multiplies the albedo with: 1 leaves it, and below 1 darkens it. The page's texel
takes `rgb x factor^(1/2.2)`, with the factor blended in by the stroke's cover (`islandground.stroke_cover`: the round
soft brush times its strength). The colour then goes back to YCC (the inverse of the signed square is
`u = sign(v) sqrt|v|`). The editor encodes again only the 4 x 4 blocks a stroke changes (`models/textures/bc1encode`),
and the rest of a page keeps its bytes.

The edit file keeps `tint`: `[{"color": [fr, fg, fb], "radius", "strength", "points": [[x, z], ...]}]`. The vanilla
island build (`groundedit.apply`) and the built island's build lay the strokes on the pages that exist. A stroke that
reaches none is `unmatched`, because a node without a page has no tint at all.

Active map's Tint option holds the brush (`tintbrush.CTintEdits`, the cell tool's grid `tint`, one undo step for
each stroke). The Tint box offers six factors: darker, lighter, warmer, cooler, greener and drier. The Brush group's
radius and strength apply. The 3D view shows the dabs as points in the stroke's colour, not the tinted ground. The look
of the game's own shaders reads the pages the build writes, so the tint shows after a build. A live preview in that look
is still open.

**An own material set.** A vanilla island names a material set shared with many islands
(`Terrain/MaterialSetFileName`). So the editor can't write a material the palette added (`edits["materials"]`: ID ->
`file`, `set`) into that set. The set is shared, and the game wouldn't draw an ID the island's set lacks.

The vanilla build (`islandkit/formats/a7m/edit117.ground`, also the 1800 build) therefore writes a set of the island's own
beside the island, `<name>_materialset.cfg` (`own_set_path`).

- It's made from the island's set text, with the added materials' entries put in at their IDs. Each entry goes in its
  family's place of the draw order (`terrain2070.compose_set`). The built island's set `island_material_set` shares that
  one writer.
- It's named in the island's `MaterialSetFileName`, with the slashes as the file had them.
- The paint step then orders its layers by that set. The map pictures take the added materials' colours from it.
- The island's other files and every other island keep the shared set.
- The report says `material set`.

**The other game's materials**: a vanilla 117 island's palette lists 1800's ground materials, and an 1800 island's
lists 117's, when the other installation is set. The build brings a selected one in as files of the island's own game
below `data/imported/` (`othermaterials`, island-regions "The other game's materials in a palette"). Their swatches and
their look in the editor's view come from the entries, which name their textures at those paths. The two editors read
them through the other game's files (`othermaterials.COtherMaterials`). The gallery groups them under their game. Their
look in the game-shader view is left (island-regions lists what it needs).

**The donor ground of a blank 1404 or 1701 island.** A new island of these games is one of the game's own, cleared.
Without a further step, it would keep the donor island's painting. `App.open_blank` lays one material over it: the
donor's most common (`blankisland.dominant_material`, from the ground's weight layers). Checked on `n_l01` of 1404
(texture 2) and `n_g01` of 1701 (texture 82).

- The material goes on by an ordinary paint stroke in the edit file (`blankisland.plain_ground`). The stroke is a
  serpentine line of dabs of 32 tiles' radius a quarter radius apart, which covers every tile at least nine tenths with
  the soft brush.
- 1404 blends that texture over every chunk layer (`Island2070.apply_paint`).
- 1701 gives each tile the texture where the stroke covers at least `PAINT_COVER`.
- This happens on a first open only. An edit file that has paint keeps it.
- 1800's blank islands keep their ground, because their vanilla ground is the game's own look.
- The mapper changes the plain ground with the paint tool from there.
- The result of the paint is the same as one by hand. It hasn't been looked at in the game.

### Ground edits of vanilla islands

**The rule: one height field, pages generated last.** Every writer of an island's terrain shapes only the heights and
their protected areas. The writers are the island build of a built island (hand edits included, a new blank island too)
and these ground edits. The height pages are then encoded once from that field through one encoder
(`islands/terrainbuild.py`: `build_terrain` for a whole island, `encode_page` for a page).

A brush never edits a page. It changes the coarse map, and each page the edit reaches is re-encoded from the page's own
surface plus the edit. The page's own surface is the coarse map with the island's detail, the residual
(`terrainbuild.page_field`, each level answered with the page's own rebuilt level there). Ground the edit leaves alone
keeps its codes. Edited ground lands within one height code of the old surface plus the edit. For a built island, the
same heights give the same page bytes either way (`tests/islands/test_terrainbuild.py`). The stored LOD meshes and the
node bounds of a vanilla island are still incremental: the editor raises them in place (below).

A vanilla island (117, 1800) carries render data the island build writes for its own islands. `groundedit` puts an edit
into it with the island build's writers and rewrites only what the edit reaches. So an island without a ground edit
keeps every byte, and the game reads its own files for everything else.

- **Heights** (the corner deltas, in world units): the editor adds them to rd3d's `CoarseHeightMap` (1/256 unit) and the
  game's `TerrainManager/HeightMap` (1/128 unit), bilinear between the corners.
  - It re-encodes every height page (`normalmaps/<level>/<x>x<z>.ctt`, 16 x 2^level tiles, border included) under the
    edit through the island build's encoder (`terrainbuild.encode_page`). The game's rebuild then lands on the page's
    old surface plus the edit. Vanilla's detail stays (the rule above).
  - The stored meshes (`meshes/<level>/`, LOD 2 and up; 32 x 32 nodes a file) keep their vertices. The edit raises each
    at its place, and the new slope lights it, so neighbouring nodes still meet. A new hill between the vertices of a
    coarse level is flattened there.
  - `MinYArray` / `MaxYArray` of the nodes under the edit only widen.
  - A tile the edit lifts out of the sea or sinks into it changes its land bit (`WorldManager/Water`, the island
    build's rule: the mean corner over 0.0625).
  - The editor writes the sea's depth byte (`WaterInfos`) of the cells under the edit as the island build writes it.
  - Not changed: the island area (`AreaIDs`), the coarse displacement, tint pages and the far map pictures. Objects keep
    their own heights.
- **Paint** (strokes of the island's own materials; the editor lists a stroke of another material as unmatched): the
  editor reads every material map the island has as the game lays it. These are 117's four levels in
  `_gamedata/<name>/materialmaps/` and rd3d's copy, and 1800's in rd3d. A material's alphas are summed over the slots,
  and the materials are taken in the set's list order (`paintlayers.layered_weights`, over `islandground.slot_weights`).
  The editor's own ground look reads the maps this way too (`CIslandView.weights`). The strokes are painted over the
  result (`islandground.paint_strokes`). The island build's encoder (`CGroundMixin.encode_materials`) writes the ID
  blocks the strokes touch, and the rest keep their bits. The painted materials' bits are set in the used-material
  masks (rd3d and the mesh nodes under the strokes).
- **Rivers and lakes**: the water tool edits the island's own River and Lake editor objects, numbered in the island's
  order (`groundedit.water_network`). The editor writes an edited river's curve through the island build's
  `islandwater.fill_spline`: its points, widths, the handles between them, each point flowing as the old point nearest
  to it. A lake's level moves every point of its outline. The gameplay `RiverGrid` stays the island's. On
  roman_island_medium_03 it holds 126 tiles where the ribbons cover 373, and on moderate_3rdparty06_01 it holds none.
  The ground under a moved river isn't carved: shape it with the height brush.

An earlier version read the maps in slot order and showed painted ground wrongly: the dominant material differed on 31 %
of the texels of roman_island_medium_03 and 39 % of moderate_3rdparty06_01.

### Other games

The settings also hold Anno 1404, 1701, 1800 and 2205 (each optional; `othergames.installs.GAMES` tells an installation
by its executable). Each game carries its engine generation, its own numbering: 1701 `anno3`, 1404 `anno4`, 2070
`Anno5`, 2205 `Anno6`, 1800 `Anno7` and 117 8. With the generation goes its family:

- the old engine (3-5): RDA up to V2.0, islands as tagged text
- the new one (6-8): RDA V2.2, level data in FileDB (`../formats/filedb.md`)

The files say which they are too (the RDA magic, the FileDB tail). The readers are split along that line. A game whose
islands no editor reads yet is still listed, so the start page can say so.

The editor reads archives in each game's own order (`SourceTree.from_archives`):

- 1404: its base game, then the add-on, then the History Edition's archive
- 1800 and 2205: `data0..N` in number order
- 1701: by its own rule (the newer copy of a file wins)

You edit their islands into edit files of their own and build them back (below).

**1404 and 1701 builds** (`oldenginebuild`): 1404 has no patch archive. So "Build & install" rewrites the last `data`
archive of the folder the island comes from (`maindata/data5.rda` or `addon/data5.rda`) with its own files and the
islands. Before it does, it copies the game's archive into the workspace's `old-engine-originals/`. It copies it again
whenever the game's file isn't the editor's own, which means an update replaced it. 1701 gets a new `data<n>.rda` (the
next number the game would mount) whose files are stamped past the originals'. The editor always reads the game's own
files (the editor's own archive stays out of its tree), so a second build never applies the heights twice. "Restore the
game's own archives" puts 1404's back and removes 1701's. "Build" alone writes into the workspace's `anno1404-archives/`
and `anno1701-archives/`.

- **1404** (`gameviewers.CIsdViewer`): 2070's `.isd` reader reads its islands as they are. The view has the terrain, the
  ground in `SplatID` order, rivers and lakes, and every object with the model its asset's variation names. The model
  is a `.cfg` in 2070's format whose meshes are Granny `.gr2` files (`formats/grannyread`,
  [`../formats/granny.md`](../formats/granny.md); `islandkit.othergames.grannyviewer` over `models.modelread`, which reads 2070's and
  1404's configs alike). A model's parts are its models, instancing models (tinted: grass, trunks) and cloths. There is
  one part for each material group of the `.gr2`, with the textures the config gives that material (`<stem>_0.dds` for
  the `.png` it names). The parts also include its nested configs and its trees' leaf cards, drawn as 2070's banner
  leaves. The view leaves out what a VISIBILITY_TRANSFORM shows only in a state. It decodes each mesh once into the
  workspace cache (0.05 to 1.2 s a file in Python). A config whose `.gr2` can't be read (missing, an unknown magic or
  compression) is a marker. The view leaves a mesh that can't be read out of a model that draws. Both are listed in the
  Log. 35 islands (campaign, test and audio islands) stop on objects without a position in Anno 2070 editing's object
  list. The note below lists the checked islands.
- **1800** (`a7mviewer.CA7mViewer` over `islandkit.formats.a7m.reader`): the view draws:
  - heights, and the ground from the island's material maps
  - the sea
  - the island's rivers and lakes: the Bezier splines of its editor objects, as ribbons. They are also what the water
    tool edits (`groundedit.water_network`).
  - its props (`PropGrid`: 1,848 on moderate_3rdparty06_01 - trees, bushes, underwater plants, lamps, crates). Each is a
    `.prp` file naming a mesh and its maps, read as a model config by `islandkit/formats/a7m/reader.prop_parts`. Those
    placed more than 200 times are the grass layer.
  - its objects with the model their asset names (1,208 objects, 3,056 entries with the props, 185 models in the view)

  The object list shows an object by its asset's `Name` (`assetmodels.CAssetModels` with `ASSETS_1800`). A Prop asset
  placed as an object (lamps, furniture: 90 there) draws its `.prp`. The rest without a model (audio spots, position
  markers, rivers, the coast: 18 there) are markers. An 1800 island's own trees are props (its `TreeMap` of 293 tiles is
  regrowth, not drawn), so there is no forest tool. 117's rules for the game's look (`game_*` under View > Rendering)
  aren't 1800's and stay off: the editor look draws it.

  1800's islands are 117's island format one engine generation earlier. They have the same managers, object schema, bit
  grids and material packing, in any of the three FileDB layouts. There are three differences:
  - The ground material maps sit in `rd3d.data` (`MaterialIDs2`, `MaterialAlphas2`) instead of
    `_gamedata/<name>/materialmaps/`.
  - An Old World island names no material set (the engine's default `terra_01.xml` applies).
  - The material map has 2 texels for each tile.

  `Island1800` is an `islandview.CIslandView` with those handled, so the view's material, weight and render methods work
  unchanged, and it opens a 117 island the same way.

  **Editing and the build** (`islandkit/formats/a7m/edit1800`):
  - Objects move, turn, scale, are deleted and copied. You copy with Ctrl+D, or with Place from the library "Anno
    1800". That library holds the models the island carries and the game's own decoration: the asset list's rows of the
    templates in `ASSETS_1800.library` (`placeables`), which are 540 `VisualObject` and 220 `Prop` assets, each with its
    first model. A placed one is an `added_objects` entry with its `guid`, `cfg` and `template`. The build writes it as
    a clone of an object of the same asset, else of the same template, else (for that decoration) of a plain placed
    object of the island, with an ID of its own.
  - Props move, turn, scale and are deleted or copied.
  - Objects of the `NaturePreset` and `Prop` groups edit as the others (`object_groups`). A `Prop`-group object (54 of
    the 301 islands carry them: fences, lamps) keeps its position, turn and a scale for each axis in its `Prop` block.
    The editor reads that block and the build writes it (`islandedits.set_object`).
  - The editor writes heights, paint, rivers and lakes as on a 117 island ([Ground edits of vanilla
    islands](#ground-edits-of-vanilla-islands)), into rd3d's material maps. The palette is the island's own set (an Old
    World island's `terra_01.xml`, IDs over 31 left out: the maps store 5 bits).
  - **A new blank island** ("New blank island" on a Native island) is the vanilla island cleared, not a new shape. Its
    edit file says `"clear": true`. Before the edits, the build takes every object of the `GameObject`, `NaturePreset`
    and `Prop` groups and every prop off (`islandkit/formats/a7m/edit117.clear`; the coast lines, rivers and markers
    stay). The editor shows the island so. Its terrain, ground and water are the vanilla island's, for the ground tools
    to reshape. The route of 117's new islands (`isd2070.blank_island`, made from 2070's island form) builds a 117
    island, not an 1800 one.
  - The edit file names an object as 117's are (`guid:<asset>` and its position, `islandedits.key`; 1800's objects
    carry no model config of their own). It names a prop by its `.prp` path.
  - "Build" writes every island with an edit file (`1800_<island>.json`, `source` and `game: anno1800`) through
    `CIslandFile1800`. It writes it in the layout it was read in, into the workspace's `anno1800-islands/data/<the
    island's path>` with a `modinfo.json`.
  - "Build & install" copies that mod into the folder the setting "Anno 1800 mods folder" names. The editor guesses
    nothing, and writes nothing into the game's own folder unless the setting points there.
  - The Log lists an edit whose object the island no longer has as unmatched. The editor doesn't drop it.
  - An object that stores no `Mesh/Scale` or `Mesh/Orientation` (1800's at their defaults) gets one when an edit sets
    another value (`islandedits.set_object`).
- **1701** (`gameviewers.CIsd1701Viewer` over `othergames.isd1701`): the view draws:
  - heights
  - the ground from the palette's textures (one for each tile, blended where tiles meet; a texture is assumed to cover
    one tile)
  - coast lines and rivers
  - the objects with their models

  An object's GUID names an `.ocf` (one `.mcf` for each variation). The `.mcf` is a tree of mesh configs (Granny `.gr2`
  meshes, nested `.mcf`, vegetation, cloth) with offsets, turns, scales and its materials' `.tga` textures by name
  ([`../formats/granny.md`](../formats/granny.md) "Model configs"; `othergames.grannymodels.read_1701`). The view draws
  the nearest level of detail. It doesn't draw what a condition turns on (damaged). 1701 counts 32 world units a tile,
  so heights and models are scaled to the view's one unit a tile.
- **2205** (`a7mviewer.CA6mViewer` over `islandkit.formats.a7m.session`): the view draws a whole session map (1024 tiles,
  read at one height sample for each tile):
  - its heights
  - the ground from its material maps, composited in the material set's order as the game bakes it (the set's
    ground-object layers are left out)
  - the sea, a plane at 0, not drawn when the session's `HasWater` is off (the Moon maps, the portrait scene)
  - its rivers and lakes: the Bezier paths of its `River` and `Lake` editor objects, ribbons as 1800's
    (`session_earth_02` has one river and two lakes)
  - its props (`PropGrid`: 53,515 on `session_earth_02`'s map, 124,347 on `session_earth_06`). Each is a `.prp` file
    read as 1800's by `islandkit/formats/a7m/reader.prop_parts`, and those placed more than 200 times are the grass layer.
  - the objects of its `GameObject`, `EditorObject` and `NaturePreset` lists, with the model of their asset's variation
    (`assetmodels.CAssetModels.read` with `ASSETS_2205` reads `assets.xml` and the files it includes, the DLCs' too)

  The object list ("On the island") names the editor folder each object sits in (`folder 1 / 7`: the IDs from the top of
  the folder tree, `ObjectGroupFilterCollection`; the file stores no folder name). Markers are left for objects whose
  model is the developers' placeholder (not shipped) or whose variation is past the asset's list. A few configs draw
  only decals, particles or lights. 117's rules for the game's look (`game_*`) aren't 2205's and stay off.
  `portrait_bot` is a 64-tile scene without render heights, water or the material set it names. It opens flat with the
  shipped `moon_01` ground, and its one object is a marker.

  Compared with 1800 (same engine family, one generation earlier):
  - The objects are one flat list for each group in `gamedata.data` with fixed-point positions, a `Direction` and a
    `Variation` index into the asset's model list. 1800 has per-area documents with float positions and
    `Mesh/Orientation` instead (`../formats/anno2205-map-format.md`).
  - Props are items with a `FileName` each, not `FileNames` plus an index.
  - The ground IDs sit for each 4 x 4 material texels, not 2 x 2.
  - `CoarseHeightMap` is the same.

  **Editing and the build** (`islandkit/formats/a7m/edit2205`, `othergames.index2205`):
  - Objects and props move, turn, scale and are deleted.
  - You copy an object (Ctrl+D, or Place from "Anno 2205" in Object groups). The copy is a clone of the first object of
    its asset with an ID of its own, `<serial><kind>` with the next serial of that kind. A prop is copied too.
  - The edit file is `2205_<session>.json` (`source`, `game: anno2205`). It names an object by `guid:<asset>` and its
    position, and a second one at the same position gets `#2`.
  - The editor edits and writes heights, paint, rivers and lakes (below). Forest, blockers and the active and surf maps
    are off.

  The question was whether 2205 can load a changed session at all. It has **no mod folder, and a loose `.a6m` isn't
  read** for a session the game knows. The game finds every file through the archive index `maindata/file.db`, a map's
  members (`<map>.a6m|gamedata.data`) included. A path that names a member never goes to a loose file, with or without
  `PreferLocalFiles` (`../formats/anno2205-map-format.md`, "How the game finds a map"). What the format allows is an
  archive of the editor's own, added to the index's list, with the entries of the changed members pointing into it.

  "Build" does that into the workspace's `anno2205-islands/maindata/`:
  - `anno-toolbox-sessions.rda`, holding the changed `gamedata.data` / `rd3d.data` of every session with an edit file
    (level 1 zlib, as the game's archives hold them)
  - the patched `file.db`

  "Build & install" puts the archive into the folder the setting "Anno 2205 folder to patch" names. That setting stays
  empty until you set it, and the editor guesses nothing. It also points that installation's index at the archive,
  through the delivery the UI app shares (`othergames/delivery2205`, island-editor-tools "Build, install and restore").
  The game's own `file.db` is kept outside the workspace first, so a rebuild always starts from it. "Restore the game's
  own file.db" (shown on the 2205 tab while the editor's archive is installed) removes the archive. It leaves the index
  pointing at the UI's archive only when that is installed, and at the game's own otherwise.

  The Log lists an edit whose object the session no longer has as unmatched. It lists a deleted object that a label,
  object group or snap pair still names as "still referenced", and deletes it all the same.

  **Ground edits** (`islandkit/formats/a7m/sessionground`, formats/anno2205-map-format "Writing a map"):
  - heights: the coarse map, the game's own heights, the tile heights, land bits, the sea's depth byte and the nine
    stored mesh levels
  - paint: the 4 x 4 material IDs and the alphas, and the used-material bits of the nodes
  - rivers and lakes: fixed-point object positions

  The editor rewrites the normal-map pages of an edited hill from the slope of the edit
  (`islandkit/formats/a7m/sessionpages`). The shading follows, and the detail a page had stays. There are no forest edits,
  because trees are props. The game's own assets place from the Buildings dock ([Placing from the
  list](island-editor-spec.md#placing-from-the-list)).

  Not done: nobody has started the game with it. So whether it reads the extra archive and the repointed members comes
  from reading its code, not from seeing it.

**Checked against the installs** (note on the rows above):

- 1404: `scripts/editor_shots.py`, offscreen. `n_l01` (20,026 objects, 58 models, all drawn: firs, leaf trees, bushes,
  grass, rocks, cliffs). `bm_occident_large01` (a whole city: 8,862 entries, 180 models). Every model of the 436 islands
  that open: 1,180,633 of 1,186,531 objects with a model, 694 models, 1,319 parts, none failed. Markers stay for 5
  configs that name no mesh (effects).
- 1800: looked at `moderate_3rdparty06_01`.
- 1701: offscreen on `mis01_aztec_01`, `aztec_m01` (the Aztec village, animals, rocks) and `n_g01`. Every model of
  all 407 islands was read: 57,955 of 64,961 objects with a model, 562 models (1,505 parts), all drawn. Markers stay for objects
  without a config (6,262 collision-test dummies, 508 waterfalls, the plateaus) and for 5 configs of effects only
  (waterfall particles, volcano smoke).
- 2205: looked at `session_moon_01`, `session_earth_02`, `session_arctic_01`, `session_earth_06` and `portrait_bot`,
  and every one of the 24 maps was read. Drawn:
  - `session_moon_01`: 1,067 objects (1,057 with a model) and 1,323 props, 2,390 entries in 91 models
  - `session_earth_02`: 1,842 objects (1,818) and 53,515 props, 55,357 entries in 166 models, 131 folders
  - `session_arctic_01`: 1,547 objects (1,511) and 3,209 props, 4,756 entries in 147 models
  - `session_earth_06`: 126,318 entries in 156 models, 28 s from start to a drawn picture
- 2205 build: all 24 maps give both members back byte for byte (`filedb.read` and `write` with the file's own name IDs).
  The real `file.db` (82.9 MB) comes back byte for byte. On the installed game, `session_moon_01` was built with one
  object moved, one deleted, one copied, and a prop moved and one deleted in 9 s. Its new `gamedata.data` (6.3 MB) and
  `rd3d.data` read back at the positions the new index gives (seek, inflate: 10,967,592 and 249,298,222 bytes), with
  1,067 objects with unique IDs and 1,322 props. The other entries of the index are unchanged
  (`tests/islandkit/formats/a7m/test_island2205edit.py`).
- 2205 ground edits: on `session_earth_02` a hill, a pit, a painted stroke and a lake level wrote in 0.7 s and read back
  with exactly those attributes changed (`tests/islandkit/formats/a7m/test_session2205ground.py`, synthetic and on the
  installed game).

### What the other games' editing covers, and what is still open

**Built and tested:**

- 2205: heights, paint, rivers and lakes (`islandkit/formats/a7m/sessionground`), and the normal-map pages after a height
  edit (`islandkit/formats/a7m/sessionpages`, `models/textures/bc1encode`). There are no blank 2205 islands: its sessions
  are baked maps.
- 1701: rivers, coast lines and properties (`islandkit/formats/isc/water`, `.isc` written by the build), and the river
  blocking lists redrawn (`islandkit/formats/isc/blockings`).
- Blank 1404 and 1701 islands (`App.open_blank`), with one plain ground, and the spray for 1404 and 1701.
- The tool table.
- The rows that needed no game: coast lines of 117, 1800 and 2205 (the window's coast gizmo works on them), lake
  outlines and the ford cells (see the rows above).
- The window's ford brush and overlay (Active map's ford options, on the active map's cell tool: `cellbrush`,
  `desktopgrids`), and point handles for the lake outlines (the water tool, `CEditSession.move_lake_outline_point`).
- The environment grid. Its values are the game's `EnvironmentType` (the Environment grid note above carries the
  evidence), so Active map's zone option paints a zone (`cellbrush.CValueEdits`,
  `islandgrids.apply_environment`). The active map, ford, surf and environment brushes are one shared brush.
- The blocker shapes and the construction area (see the Blocker shapes and Construction area paragraphs of "Anno 2070
  editing").
- The slot list, the herd areas, the map pictures after a height edit, the session settings and the area IDs ("Slots,
  herd areas, map pictures and session settings").
- The Slot list dialog, the Session tab with the game's ambient and vegetation names, the brush for the other area IDs,
  the map pictures after a paint edit, tint pages, and an own material set for a vanilla island (each documented
  above).

The pictures of this work (the editor's look, offscreen):

- `2205-before` and `2205-after` of `session_earth_02`, with a hill, a pit, a painted stroke and a lake level raised
- `blank-1404` of `n_l01` and `blank-1701` of `n_g01`, with their objects, rivers and lakes taken off

**Still open**, in the order of value:

- the river grid (the rule isn't found: it doesn't follow the ribbon, see the row above)
- the air blocker grid (absent from the shipped islands checked, so there is nothing to read or name)
- fog (3 h; the scales aren't settled)
- the flow brush (3 h; the vector scale isn't settled: it is a byte pair whose scale no file or shader read
  gives)
- the picker of the other games' materials
- a live preview of the tint in the look of the game's own shaders
- the unnamed rules (they can't be settled without the game)

**In-game checks:**

- A ford laid with Active map's Lay ford can be crossed, and an erased one can't.
- A zone painted with Paint zone changes the ambience there (the ambience may need a new game).
- A dragged lake outline point loads as the new shore (the ground isn't carved).
- A 2205 session with a hill, a pit, a painted stroke and a lake level loads and shows them, and the ground of the hill
  is shaded by its slope (the pages go into the editor's archive: the index must point at them).
- A blank 1404 and a blank 1701 island load and can be built on. They have one plain ground, not the donor's painting.
- A moved 1701 river and a changed clime load, and units cross or are held by the river as its new course says (the
  blocking lists are a fit, not the game's rule).
- A moved coast line and a ford on a 117 island load.
- An island built with a moved build blocker shape or with Construction area strokes lets you build on exactly the
  tiles the build mode outlines (the outline follows `AreaIDs`; no game run yet).
- A moved coast line of a built island (`a2070_<island>.json` with `coast`) puts the harbor where the line was moved to.
- A vanilla 117 island with a slot moved, deleted or added lets the generator offer the slots where they stand (the
  `.a7minfo` list follows the objects).
- A herd area painted with the Active map tool is roamed by the herds, and a removed one isn't.
- A vanilla island with a hill or a pit shows it on the minimap, the island browser and the strategy map's picture (the
  `_0.dds` needs the texture island build).
- An island with another `GlobalAmbientName` is lit by that ambient. An island with another ambient light or vegetation
  set selected in Edit > Island properties > Session loads with it.
- A painted stroke on a vanilla island shows in its minimap and strategy-map picture in the material's colour.
- A tint stroke (Active map, Tint) tints the ground in the island's tint pages after a build. The levels are written
  alike, so it should hold at every distance; the page orientation is a fit.
- A material that the palette added is drawn on a vanilla island from the set of its own (`<name>_materialset.cfg`).
- The Build area's Area ID brush on an island with other area IDs (a continental island, an Egyptian quadrant) lets you
  build on the tiles it paints.

Next: [The Maps app: a user's guide and the files behind it](map-editor.md). See also: [Islands app: the full spec and its status](island-editor-spec.md), [Anno 1404 world and random-map template files](../formats/anno1404-world-format.md), [Anno 1701 world and island files](../formats/anno1701-world-format.md), [Anno 2205 session maps (`.a6m`)](../formats/anno2205-map-format.md).
