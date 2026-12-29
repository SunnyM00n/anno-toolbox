# Islands app: the full spec and its status

This page lists what the Islands app covers: every piece of island data, every editing operation and every file
operation, each row with its status. [The Islands app](island-editor.md) is the guide to the app.

## Full spec

"A full Islands app" means here: every piece of island data that the supported games carry and read, every operation a
mapper needs on it, and the file operations from a new island to a mod that the game loads. Each row says **exists**
(and where), **built** (added since the first count), **partial** (what is missing) or **missing** (with an estimate of
the work in hours where it wasn't built). The island build for another game is an optional part
([Islands and modes](island-editor-modes.md)). Nothing below depends on it unless the row says so.

The table has 68 rows. For the placed objects, the remaining open work needs the game (the rules in game). A prop's tint
in the view and the preview in 1800's look wait on the renderer. Every other open row is data or window work.

The table has 27 rows that exist, 21 built, 9 partial and 10 missing (the first count was 64 rows: 27 exist, 10 built,
10 partial, 17 missing). The work area path is built.

### Island data: Anno 117, 1800 and 2205 islands

| Data the game reads | Status | Where / what is open |
|---|---|---|
| Terrain heights (`TerrainManager/HeightMap`, rd3d `CoarseHeightMap`) | exists (117, 1800); built (2205) | `groundedit`; 2205: `islandkit/formats/a7m/sessionground` writes the coarse map, the game's own heights, the tile heights, the land bits, the sea depth byte and the stored mesh levels (formats/anno2205-map-format "Writing a map"). `islandkit/formats/a7m/sessionpages` rewrites its normal-map pages by the slope of the edit |
| Height pages (`normalmaps/<level>/*.ctt`) | exists | re-encoded from the edited field (`terrainbuild.encode_page`) |
| Stored meshes of the coarse levels, node bounds (`meshes/<level>/*.tmc`, `MinY` / `MaxY`) | exists | raised in place; a hill between the vertices of a coarse level is flattened there |
| Coarse displacement, tint pages, grit map | missing | kept as the island has them; the tint brush is designed, not built (est. 4 h, "Slots, herd areas, map pictures and session settings": Designed, not built) |
| Ground paint: material IDs and alphas (117's four levels, rd3d `MaterialIDs2` / `MaterialAlphas2`) | exists | `groundedit`, `islandground.paint_strokes`; used-material masks set |
| The material set and its draw order | partial | a vanilla island paints only its own set (est. 4 h: an own set as built islands get; designed in "Designed, not built") |
| Land and sea bits (`WorldManager/Water`) | exists | follow a height edit |
| Water maps (`WaterInfos` depth byte; the coast wave byte, i.e. the surf; `WaterFlow`) | partial | the depth byte follows an edit; the coast waves are built (`cellbrush`, `islands/surfmap`: the Surf tool, Waves and Calm, key U); the flow map is kept (est. 3 h: a flow brush, the vector scale isn't settled) |
| Rivers (the `River` editor objects: points, widths, handles) | exists | `groundedit.water_network`, `islandwater.fill_spline` |
| The gameplay river grid (`RiverGrid`), the ground under a moved river | missing; the rule isn't found | kept; shape the bed with the height brush (note below) |
| Lakes (level) | exists; outline built (data) | `edits["lake_outlines"]` (`"k"` -> `points` x, z; straight sides, the level of `lakes` or the lake's own) written by `groundedit.fill_lake` on 117, 1800 and 2205; the ground under it isn't carved; the water tool shows each outline point of a new-engine island's lake as a handle at the lake's level, and the level at the lake's centre (note below) |
| Coast lines (`CoastLine` editor objects) | built (117, 1800, 2205) | `water_network` gives them as `coasts` (x, z); the water tool's gizmo moves their points as on 2070's islands; `groundedit.apply_water` writes `edits["coast"]` (`"k"` -> `points`) through `fill_spline` (note below) |
| Ford, air blocker and environment grids | ford built (data), the others missing | ford: `edits["ford"]` (`"x,z"` -> 1 or 0) into `WorldManager/FordGrid` by `islandgrids.apply_ford`; Active map's ford options lay and erases fords with the active map's cell brush (`cellbrush`, `desktopgrids`, [the tools](island-editor-tools.md)); the air blocker grid is absent from the shipped islands checked; the environment grid has a brush (note below) |
| Active map (rd3d `ActiveMap`, `.a7minfo` `ActiveMapGrid` / `ActiveMapRect`) | built | `cellbrush`, `islands/islandinfo`: the Active map tool, Draw and Erase cells (key G), written into both grids and the rectangle cut around them; the rules readout counts the cells that hold land; nothing draws a cell the island's stored geometry doesn't reach (not seen in game) |
| Area IDs and the construction area (`AreaIDs`, area kinds) | the construction area built; the data side of other area kinds built (a brush missing) | Active map's area options add and removes tiles of the construction area (`cellbrush.CAreaEdits`, `edits["area"]`, "Build area" below); a tile of any other area ID is never touched; the land tiles are still counted for the size class from the file; an edit may also name another area's ID the island has (`islandedits.apply_area`, "Area kinds") |
| Blockers (build blockers, the map-exit blocker) | shapes built (2070 and the built island; 1404's files not read); the objects partial | the objects are placed and moved as editor-only objects; the shapes (`BuildBlockerShapes`, `CamBlockerShapes`) are polygons whose points the water tool moves (`edits["blocker_shapes"]`, "Blocker shapes" below) |
| Objects with every transform (`Position`, `Orientation`, `Direction`, scale, a `Prop` block's scale per axis) | exists | `editsession`, `islandedits.set_object` |
| Placed buildings, slots, ruins, units and other objects held by asset GUID: drawn with their model | built (117, 1800: from the game's assets); exists (2070, 1404, 1701, 2205) | `assetmodels` (GUID -> asset in `assets.xml` -> its `Object/Variations` or its base asset's or its template's default -> the island's `Variation`), `islandeditor.objects`; config read from the baked `shared/` copy first (`islandeditor.model`); a pin only where nothing is to be drawn, with its reason in the Checks tab ([Placed objects](#placed-objects)) |
| The same: selected, moved, turned, tilted, scaled, copied, pasted, deleted, undone, written back in the island's own list | built (117, 1800; copies in 2070, 1404, 1701 and 2205) | the object list selects one object (`desktopeditor.CObjectsPanel`); `objectclones` writes a copy of an object of the island with its GUID, variation and blocks (117 and 1800 builds), `Island2070.add_object` 2070's and 1404's (a building into the `Handle` group with the next free `m_ID`), `islandkit/formats/isc/edit.apply_added` 1701's (a handle past `m_LastHID`), `islandkit/formats/a7m/edit2205` 2205's (`<serial><kind>`) |
| Buildings and other objects placed from the game's asset list | built (all six games) | `placeables` (the list), `desktop/desktopplace` (the Buildings dock, the Place tool's building mode), `placedrules.check_place` (the live rules); [Placing from the list](#placing-from-the-list) |
| Props (`PropGrid`: position, rotation, scale, colour) | built | the tint is read, set in Properties (a colour button), copied and pasted, kept in the edit file (`color`) and written into the `PropGrid`; the view doesn't tint a prop yet (waits on the renderer migration, est. 2 h after it) |
| Decorations (decoration objects, natural presets) | exists | 1800's natural presets untried on game data |
| Forest (`TreeMap`, `ForestChunkMap`) | exists (117) | 1800's trees are props |
| Slots (`.a7minfo` `RandomSlotObjects`, slot objects) and their directions | partial (built: the slot objects of an island draw and move like buildings) | kept; turned slots snap to eighths (`snapping.eighth`); the `.a7minfo` slot list follows the objects after every build (`slotlist`, "The slot list"); a panel for it is left |
| Deposits and resource sets, fertilities | nothing on the island to edit | the map generator draws the island's stocks from the slot list and settings ("The slot list"); the editor shows the slots |
| Fog (rd3d `Fog`) | missing | est. 3 h (a brush on the fog map; its scales aren't settled) |
| Lights and the session's ambient (`SessionSettings`) | settings built (data and session; no form yet) | light objects place from the library as models; `edits["session"]` writes the ambient, the vegetation set and the playable area (`sessionsettings`) |
| Herds (herd editor objects, `AnimalManager` herd areas) | built | the objects place and move; Active map's herd options paint the grid and the build draws the areas again (`herdareas`, "Herd areas") |
| Editor markers (position markers, audio spots, flocks, sequence dummies) | exists | the editor-only library (`editorassets`) |
| Map pictures (`mapimage`, `gamemapimage`, `provincemapimage`, `activemapimage`) | partial | the Minimap dock draws the island; the pictures are redrawn after a height edit of a vanilla island (`mappictures`, "Map pictures"); not for paint, and a built island draws them from its final heights anyway |
| Island metadata (`.a7minfo` `MapSize`, `StartCoastDirection`; `.a7me` dimensions) | built | `islandprops`, Edit > Island properties: the start coast direction and the active rectangle, written beside the island (`.a7minfo`); the grid is shown, not changed (the island's files fix it); the `.a7me` dimensions are kept |
| Pool registration (`RandomIsland`: `IslandRegion`, `IslandDifficulty`, `IslandType`, `IslandPlaceholderSize`) | built | `islandmeta`: read from the source's asset, the edit file's `registration` written into it for an island saved as a new one (`islandkit/formats/a7m/edit117.build`), checked against the values the game's assets use; the form is in Edit > Island properties, the Pool registration tab: the known values as choices, the problems named as you type |
| Several levels of detail | exists | pages and stored meshes of every level rewritten |

**Notes on the rows above.**

- **The gameplay river grid.** It was tried against the grid of `roman_island_medium_03` (126 tiles, one river of 28
  points, mean width 4.1). By the distance of a tile to the river's line, the best fit has precision 0.28 for any
  radius or share of the width. So the grid doesn't follow the ribbon, and it needs a reading of how the game fills it.
- **Lake outline handles.** You drag the handle over the ground (`CEditSession.move_lake_outline_point`, one undo step,
  built). The lake's drawn surface follows after a build, not while you drag.
- **Coast lines.** Each point keeps the height of the old point nearest to it. The normal `d` turns with the line and
  keeps its sense. A vanilla island's coast lines are short helper curves (2 of 5 and 6 points on
  roman_island_medium_03), not its shore.
- **Ford.** A ford lies on a `RiverGrid` tile in every island checked. On `roman_island_extralarge_04` (117), 130 of
  1,552 river tiles hold one, and never off the river. So a cell off the river is listed as unmatched. The Ford group
  was built.
- **Environment grid.** The grid is a byte for each 4 x 4 tiles. Its values are the game's `EnvironmentType`, the audio
  ambience zone (`../formats/enums-117.md`, the *Lua* column, not the data ID). It was read over the first 60 vanilla
  islands:
  - 20 (Sea) lies on cells with 0 % land, and 21 (SeaClose) on cells with 4 %.
  - 29 (RiverCrossing) lies on cells with 95 % river tiles.
  - 1 (CoastRock) and 2 (CoastSand) lie on cells with 70 and 57 % land.
  - 4 (Forest), 7 (Marsh), 8 (Meadow), 9 (Mountain) and 10 (MountainTop) lie on all-land cells.
  - The Egyptian valley's 31 and 32 are Desert and SeaCalm.
  - A trader island also carries 11, 13 and 24 (residence and harbor zones) on a few cells.

  Active map's zone option paints a zone with the cell brush (`cellbrush.CValueEdits`, `edits["environment"]`:
  `"x,z"` -> value). `islandgrids.apply_environment` writes it into `WorldManager/EnvironmentGrid` (built). The island
  build's own writer fits the zone to the water and the height: coast 1, river crossing 29, sea 20 and 21, and on land
  Meadow 8 below 10 world units, Mountain 9 above, and Mountain top 10 above 30. It writes those numbers under those
  names. Before that, it wrote Forest 4 for every low land cell (see island-terrain "Environment zones").

### Island data: Anno 2070, 1404 and 1701 islands

| Data | Status | Where / what is open |
|---|---|---|
| Size, clime, difficulty, sea level | built (2070, 1701) | `islandkit/formats/isd/props`, Edit > Island properties: clime, difficulty and sea level of a 2070 island, the size shown; 1404's files carry none of the three; 1701 keeps clime (north, south) and difficulty (0 to 2) in the `.isc` header, which the build writes beside the `.isd` |
| Chunk heights and the logic height map | exists (2070, 1404, 1701) | `islandkit/formats/isd/edit`, `oldenginebuild` |
| Ground texture layers | exists (2070, 1404, 1701) | |
| Objects (nature, simple, handle, feedback, grass groups) | exists (2070); partial (1404: moves only for old turns); built (1701: new objects as copies, footprints and the occupation grid) | How the game uses the grid word hasn't been seen |
| Trees | exists (2070) | |
| Rivers, lakes, coast building lines | exists (2070, 1404); built (1701: rivers and coast lines of the `.isc`, no lakes) | a lake's dam height kept; 1701: `islandkit/formats/isc/water`, the points and widths and the length along the line; what a move changes redraws a river's build and path blocking lists (`islandkit/formats/isc/blockings`; the game's own rule isn't known, the fit is in formats/anno1701-world-format "Rivers' blocking lists") |
| Path blocker layers | exists (2070's height path layer, 1404's path layer) | 2070's general layer and the submarine blocker grid kept (est. 2 h) |
| Street grid, object groups, surf lines, sandbanks, fog banks, build and camera blocker shapes, terrain normal splines, animal layer, AI points | missing | kept byte for byte (est. 2-4 h each) |
| The far-view picture (`<island>_2070_0.dds`) | partial | land and coast channels redrawn after a height edit |

### Editing operations

| Operation | Status | Where / what is open |
|---|---|---|
| Select by click; focus; go to a position | exists | `desktopview` |
| Multi-select (add, toggle, a box, every entry of a model) | built | `selection.CSelection`; in the window Shift+click and Edit > Select the same model (`desktop/desktopgroup`); a box drawn in the view est. 1 h |
| Move, turn, tilt, scale by gizmo or typed | exists | `desktopview`, Properties |
| A model of several materials drawn with each material's maps | built | `modelparts.model_parts` on `models/cfg/configtree`; the mesh cut per material (`mesh_glb(rdm, material)`) |
| The same on several objects at once, as one change | built | `selection.CSelection.move` / `turn` / `scale` / `delete` / `duplicate`; in the window the gizmo's move carries the others, Delete and Ctrl+D act on all; a group turn and scale on the gizmo est. 2 h |
| Copy and paste, also into another island | built | `selection.copy` / `paste` (a clipboard of plain data); Ctrl+C, Ctrl+V at the cursor's spot |
| Height brushes (raise, lower, flatten, smooth), paint, forest, path blockers | exists | `editsession`, `sessionpath` |
| Brush falloff (smooth, linear, sharp, constant, sphere) | built (height brush) | `brushes.falloff`, Edit > Brush falloff; paint keeps the smooth curve, as the build lays strokes with it (est. 1 h to carry a stroke's curve into the build) |
| Further terrain tools (noise, terrace, ramp, spike removal) | built | `terraintools`: Height's options; each stroke is one height edit in the edit file, with the brush falloff |
| An object brush for any model (spray with spacing and random turn) | built | `objectbrush`: the Spray model tool (key O) with the model selected in the library, a spacing, a random turn and size; a stroke is one undo step of added objects |
| Edit layers (named groups of objects, hidden or locked) | built | `editlayers`; kept in the edit file's `layers`, which the build ignores; Edit > Selection to a layer, Layers |
| Snapping to the game's grids (tile, half and quarter tile, the diagonal lattice, the 8-tile active cells, a building's own grid by its footprint, eighth and 15-degree turns, onto the ground) | built | `snapping`, `footprints`; Edit > Snap places / Snap turns / Snap onto the ground, used by Place, the gizmo's move and Paste |
| Undo and redo (200 steps, the History tab) | exists | `suite/document/undo` (`CUndoStack`, shared with the Assets app); a group operation is one step (`selection.one_change`) |
| Validation against the game's rules with clear messages | built | `islandrules.check`, Tools > Check rules on every island (grid, size class, placed objects off the grid, floating or buried, stacked copies, an edited building off its build grid, off the eighths or overlapping another's footprint, the objects drawn as pins and why, rivers, lakes, material IDs, the height range; `check_map` for the 127 islands of a map); the island file's own checks (`check_island_file`: archive compression, materials, level-of-detail meshes, height pages against the coarse heightmap, river mouths, node bounds, area ids, the area records, rivers, herds; the area records check that `AreaTiles` counts what `AreaIDs` holds by area kind, that an island of 448 tiles or more has it, and that no object names a folder its area's folder tree lacks, and note a coast line without a start coast), each as its own row with the passing ones counted in one line, read from the island as saved and run off the interface thread; the optional checks of slots and falls as before |
| Preview in the game's look | exists (117 rules, 2070 look); partial (1800, 2205: the editor look) | est. 8 h for 1800's rules |
| A free-fly camera, the game's camera steps | partial | the free-fly camera is built (`desktop/flycamera`, the viewport bar's Camera box); the game's camera steps (read from the installed camera configuration) est. 2 h |

Also built: the coast waves and the Pool registration form; the snap to a building's own grid by its footprint, and the
pins (with the reason for each) in Check rules; the slot list refresh (`slotlist`), the map pictures after a height
edit (`mappictures`), the coast lines of 117, 1800 and 2205, the lake outline handles, the Ford and Environment groups,
2205's normal-map pages (`islandkit/formats/a7m/sessionpages`) and the redrawn river blocking lists of 1701.

### Placed objects

Buildings, slots, ruins, units and other objects that an island file holds by asset GUID are placed objects. They sit in
the `GameObject` and `EditorObject` lists of the areas. Each has a GUID, an ID, a position, `Direction`,
`Mesh/Orientation`, `Variation` and the blocks the asset's template adds. The status tables have the pictures and the
counts.

- **What is drawn** (`assetmodels.CAssetModels`, `islandeditor.objects`): the editor uses the object's own model config
  first (`DynamicVariation/ConfigFilename`, decoration). Otherwise it uses the asset's config. It finds the asset by
  GUID in the game's `assets.xml`, without parsing the whole 46 MB file. It takes the `Object/Variations` item whose
  number is `Variation`. When the island names a number past the list, it takes the first item. When the asset has no
  list, it uses the base asset's list (`BaseAssetGUID`). When there is neither, it uses the template's default in
  `templates.xml`. The config comes from the baked `shared/` copy the game reads, when there is one
  (`islandeditor.model`). Two unit configs failed to parse in `data/`: the editor reads them from `shared/` or, with a
  control character in a name field, after `configtree.parse` drops it. Props use the same reader.
- **What stays a pin**: an editor-only object (position markers, audio spots) is a pin in its kind's colour. An object
  is a white pin (`marker` `NoModel`) when its asset names no model, only an editor placeholder, or when its config
  draws nothing (a ground decal, a light, an empty config). That includes the editor's `placeholder.cfg` where the game
  lacks the file: 117's is under `data/dev`, and 2205's under `test_data`. 117 ships the one under `ui`, and it is
  drawn. A white pin is also what you see for an object whose variation is past its asset's list in 2205 (the game
  draws its placeholder there). An object whose asset the game doesn't have, or whose config can't be read or isn't in
  the game's files, is a pin of the same shape (`marker` `Unresolved`). `unresolved` names the reason. A config of a
  particle effect alone draws its sprites and isn't a pin when the editor can lay one (2070 and 1404: 39 and 11 objects
  on the sampled islands). A model effect, the rainbow's, isn't laid, and the object stays a pin. The asset's blocks
  may stand before its `Standard` block (2205's do): they are the asset's own (1,614 pins fewer on 24 maps).
- **The pin's size**: a pin is 1.1 units wide and 2.45 high on an island of up to 208 tiles a side. Above that it
  grows in step with the island, up to four times (`desktopgeometry.pin_scale`; both numbers are [I], no game has such
  a marker). Before, every pin had that size: 13 px on the whole view (1,000 px high) of a 208-tile island, 5 px on a
  512-tile one (117's large islands) and 2.6 px on a 2205 map of 1,024 tiles, and 17% of the screen on a 16-tile island
  of 1701. Now it stays 13 px high on the whole view from 208 to 832 tiles, and is 10.5 px on a 2205 map. A pin
  ignores its object's scale (a decal's, 0.2 to 4.4 in the islands), which the decals keep. Selecting, the selection
  box and the framing use the pin's own size. The Checks tab (Check rules) lists one row for each kind of pin with its
  count and the reason. A defect (no asset, unreadable config) is a warning, and a missing model is information.
- **Editing**: the object list lists each object of a model that's placed up to 60 times under it, by position. A click
  selects the object and flies to it. The gizmo, Properties and the multi-select move, turn, tilt and scale. Every
  change is a key in the edit file's `objects` (`guid:<asset>` and the position name the object).
  `islandedits.set_object` writes it into `Position`, `Mesh/Orientation`, `Direction` and `Mesh/Scale` and nothing
  else, so the rest of the object's data stays as it was. A copy (Ctrl+D, Ctrl+C / V) is an `added_objects` entry with
  `guid`, `clone`, `variation` and the model it draws. The build writes it as a copy of an object of the same asset on
  the island, else of the same template (`objectclones`, 1800's too). The copy gets an ID of its own, the island's
  folder and quest links are dropped, and the `Variation` is set. If an entry finds nothing to copy (a building pasted
  onto an island with none of its asset or template), the build reports it as unmatched and doesn't drop it.
- **Grids and rules** (`footprints`, `placedrules`): a building's footprint is the `BuildBlocker` polygons of the info
  file beside its model config (`<model>.ifo`, in tiles around its origin). The building grid snap (Edit > Snap places >
  Building grid) puts the origin where the turned footprint's corners stand on whole tile corners (on an odd eighth: the
  diagonal lattice). A turn by the gizmo takes the turn setting (Snap turns) and then snaps the building again. Check
  rules warns for an edited building turned off the eighths, off its build grid or overlapping another footprint. The
  overlap test is a separating-axis test on the polygons' hulls. Two footprints that touch edge to edge don't overlap.
  Objects the edits didn't touch aren't held to the grid.
- **The old engine** (2070, 1404): the footprints are the same `BuildBlocker` polygons in fixed point (4,096 to a tile,
  `models/infofile`, through `footprints.read_footprint`), read from the game's files. The turn rule is quarters
  (`placeables.TURNS`); 117 alone builds in eighths. 1701's footprints are the `NoBuildings` cells of the model's `.info`
  file (`models/info1701`), and 154 of 163 objects equal the islands' grids. A landscape piece has no such cells there,
  so the editor reads its footprint off the shipped islands' occupation grid (`grid1701`). An asset that has neither
  places freely.
- **Template blocks**: a building written as a plain object takes the blocks of its template from the game's other
  islands (117 and 1800: `templatedonors`). An object of the same asset comes first, else one of the same template. The
  editor reads the islands one by one, at most 24, and uses the first one it finds. The island's own object, as before,
  comes before them. On the installed 117, a Harbor-warehouse-like asset that the campaign island lacks was written with
  its `Building`, `Maintenance`, `Warehouse` and `Health` blocks (1.2 s; the quest link dropped). For 1701, a footprint
  for each model comes from its `.info` file, else the editor reads it off the shipped islands' occupation grid
  (`othergames/grid1701`, [format](../formats/anno1701-world-format.md#the-occupation-grid)). The Place tool, the snap
  and the live check use it, and the grid follows a moved, new or deleted object. The live check (`buildground`) warns
  for ground that slopes more than `FLAT_STEP`. `FLAT_STEP` is 0.5 world units between the corners under the footprint:
  the editor's own limit, because the games publish none. It also warns for blocked path cells under the footprint (2070
  and 1404: the height layer, where the mountains are), and for a rock or cliff model (by its file name) whose origin is
  in the footprint. The view draws a selected building's footprint on the ground, in the selection's colour and red
  where the live check says no.
- **A work area slot's outline** (`islands/objectpath`): the `WorkAreaSlot` objects of 117 (the mountain, river and
  Egyptian slots: 669 in the 145 vanilla islands, one or two points each) keep an outline in world coordinates beside
  their position. The outline is a `BezierPath`. An edit used to leave its points, tangents (`i`, `o`) and bounds
  (`Minimum`, `Maximum`) where the slot had been. `islandedits.set_object` now moves every point by the slot's move. It
  turns the points about the slot's position by the change of its `Direction`, tangents with them. Bounds that were the
  points' own stay so. Bounds with slack keep their slack: the box that held the old outline is moved and turned (161 of
  the 669 shipped ones have some). A copy takes the outline along, as it's written through the same call. The editor
  reads the turn sense from the shipped slots. For every kind, the angle of the outline from +z towards +x plus the
  slot's `Direction` is one number: the coherence is 0.8 to 0.96 over 669 outlines, against 0.07 to 0.14 for the other
  sense. The installed test repeats it after a move and a turn (`tests/islands/test_islandedits.py`). No
  slot edited this way has been seen in the game.
- **Open**: 2070, 1404, 1701 and 2205 write a plain object without template blocks, because their objects carry none.
  The slope limit and the rock rule need checking against the games (est. 1 h in game: a building placed on 0.5 of rise
  and next to a named rock). 1701's grid word keeps its other bits as they were, and the game's own rewriting of the
  grid isn't known.

### How the models find their files

Every game's models find their meshes, textures and nested configs by the Viewer's rules (`models/fileresolve.py`;
viewer.md "How files are found" has them in full):

- A source name is taken as the `_0.dds` the game ships. A `.dds` is taken as it's named, or as a lower quality level
  `_1` to `_4` when that is all there is. 2070, 1404 and 1701 try the name as written first.
- `.fbx` is read as `.rdm`, and a plain `.rdm` as its `_lod0`.
- The baked `shared/` copy of a config is tried first.
- Source-drive `d:/.../data/` paths and doubled slashes are read as game paths.

The 117 island reads them through the mod folder first, then the game. A texture decodes in process (every DDS layout
the games ship). texconv is used only for a file the decoders don't read.

- **What doesn't draw is listed**: Check rules adds a warning for each file that a drawn model names and that doesn't
  draw. The file is either not in the game's files or not decodable. For a file not in the game's files, the reason
  comes from the game's own index: deleted by the game, in a folder it doesn't ship, a file that ships under another
  folder, or absent. The warning also names the config that names the file (`islandrules.check_files` over
  `IslandEditor.file_problems`). A missing colour map draws as a magenta and black checker, and a missing normal map as
  none. A placeholder (`default_*`) draws without a map, as the game draws its default.
- **Checked against the installs**: `anno-toolbox viewer-files <game> --islands N` opens N islands of the game the way
  the editor opens them. It draws everything they place its way (`islandkit/islandfiles.py`: each config through `model`,
  each texture through `texture_png`), beside the Viewer's files check of every config the game ships. The results are
  in viewer.md, "What the files check found".

### Placing from the list

The **Buildings** dock (tabbed with Object groups) lists what the open island's game can place. The Place tool puts a
building on its grid and checks the rules as the cursor moves. [Place buildings](island-editor-tools.md#place-buildings)
describes how you use it.

- **The list** (`placeables.scan`): every asset of the game's asset files that draws a model is listed. The asset files
  are the files the Assets app reads (`gamefiles.LAYOUTS`), 2205's assets and the files they include, and 1701's `.ocf`
  object configs (`from_object_configs`). The model can be the asset's own `Object/Variations`, its base asset's or its
  template's. The asset index's scan reads the list (`assetindex.scan_file`) without parsing it whole, and the editor
  cache keeps it (117: 8 s the first time). The developers' stand-ins (`data/dev/`, placeholders) are left out. A
  **building** is an asset or template with a `Building` block, or a template named so. Groups come from the build menu
  where the game has one (117's and 1800's `ConstructionCategory` assets). A category lists buildings and categories, so
  a building's group is the path of categories down to it. Otherwise the groups are the asset files' own groups (2070,
  1404, 2205), else the template. The search takes a name, a GUID or a template, and Buildings only is on at first. A
  row shows its icon (`IconFilename`, read as the Assets app reads it) where the game names one. In the games that keep
  icons in `icons.xml` (2070, 1404, 1701), the row shows the tile of the game's icon atlas. If the game has no icon for
  a row, its tooltip says so. The model itself is the preview under the cursor.
- **The ground** an asset may stand on comes from its values or its template's defaults:
  - 117: `Building/TerrainType2` (`NormalLand`, `Coast`, `Water`, `Marsh`)
  - 1800: `Building/TerrainType` (`Terrain`, `Coast`, `Beach`, `Water_Including_Coast`, ...)
  - 2070 and 1404: `Blocking/BlockingRules` (`CoastBuilding`) and a harbor type (`HarborType`)

  A building that names none stands on land, and anything else stands anywhere (`placeables.TERRAIN_WORDS`).
- **Placing** (`desktop/desktopplace.CPlaceTool`): a click on a row selects the asset. So does **Place this on the open
  island** in the Assets app, and File > Place on the open island in the Viewer for a model that one asset names
  (`suite/link/links` `place_asset`). The editor makes the asset's model drawable (2070's, 1404's and 1701's configs through
  the island's model readers) and reads its footprint. Under the cursor, the model stands snapped by its footprint to
  the building grid (Shift: off the grid, by the snap setting). `[` `]` turn it in the game's steps. The tool draws its
  footprint on the ground in green, or in red with the reasons in the status bar (`placedrules.check_place`):
  - off the island
  - on ground the asset doesn't allow (land: every tile under it above the sea; the coast: some land with water under or
    beside it; water: no land)
  - over another building's footprint

  A click places the building. The warning stays in the status bar, and Check rules lists it (an edited building on the
  wrong ground or turned off its game's steps). A row that you drag onto the view places the building where you drop it.
  The placed object is an `added_objects` entry with its `guid`, `variation`, `clone` and `plain`. It moves, turns,
  copies, deletes and undoes as every other object.
- **Writing** it, for each game: the build writes a copy of an object of the same asset on the island, else of its
  template, else (`plain`) a plain object of the island with the asset's GUID.
  - 117 and 1800: a plain placed object (`objectclones`, the next serial of the list).
  - 2205: a game object (`islandkit/formats/a7m/edit2205`, `<serial><kind>`).
  - 2070 and 1404: a handle object of its own with the next free `m_ID` and its render parameters
    (`Island2070.add_object`, the `Handle` group created where the island has none; the 1404 build reads 1404's assets
    for it).
  - 1701: a copy of a game object under the next handle (`islandkit/formats/isc/edit`).

  The Log lists an entry that found nothing to copy.

### File operations

| Operation | Status | Where / what is open |
|---|---|---|
| Open 117, 1800 (`.a7m`), 2205 (`.a6m`), 2070, 1404 (`.isd`) and 1701 islands; an island file of a mod folder | exists | the Islands panel, `desktop ISLAND --mod` |
| Open an island of an imported mod | built | File > Open island of the imported mod…: the project's `island-edits/anno117/<game path>` file is the base (`App.project_islands`, `open_project_island`), the edit file holds the change |
| Open an island packed in a mod's archive | built | File > Open island from a mod…: `Files(archives=True)` indexes a mod's `.rda` files, `App.mod_islands` lists the islands, loose and packed |
| Save the edits (the edit file) | exists | `editsession.save` |
| Write the island in its own game's format (117 and 1800 as a mod, 2205 as an archive and index, 2070 into its patch archive, 1404 and 1701 into an archive) | exists | `islandkit/formats/a7m/edit117`, `islandkit/formats/a7m/edit1800`, `islandkit/formats/a7m/edit2205`, `islandkit/formats/isd/build`, `oldenginebuild` |
| A new 117 island from scratch at every grid size (128 to 768) | built | `blankisland`, 117 tab > Native > New island… (note below); est. 3 h to clear the vanilla ground paint, rivers, lakes and coast lines too |
| A new 1800 island | built | a vanilla island cleared (`islandkit/formats/a7m/edit117.clear`) and, on the Native list's New island (shaped), reshaped into a plateau island by `blankisland.blank_edits`; it replaces the vanilla island in place (note below) |
| A new 2070, 1404 or 1701 island | built (2070, 1404 and 1701) | 2070: `islandkit/formats/isd/blank` (the Native list's New island…, written into the patch archive as `normal/new<size>.isd`; no far-view picture, and it isn't known whether 2070 offers it); 1404 and 1701: one of the game's islands cleared in place (`App.open_blank`: New blank island, New island (shaped), as 1800's), see the note below; it isn't known whether the game loads it |
| A new 2205 island | n.a. | 2205 sessions are whole baked maps, not a pool of islands; the editor edits the map; a blank map would be a donor map cleared and flattened under a new name plus a Session asset and index entries: about 20 to 30 h, not built (formats/anno2205-map-format "Writing a map") |
| Export as a mod the game loads (the editor's own writer: `modinfo.json`, the island files, the `RandomIsland` asset) | exists (117, 1800) | `islandkit/formats/a7m/edit117.build`, `islandkit/formats/a7m/edit1800.build` |
| A check of the written mod for what the mod loader drops without a word | built | `modcheck.check` (the log after every build) |
| Map pictures of a new or edited island | missing | est. 6 h (above) |

**Notes on the rows above.**

- **A new 117 island.** The editor clears the vanilla island of that grid (`islandkit/formats/a7m/edit117.clear`). It
  clears its forest. A height edit shapes its ground into a plateau at its own land level, with a beach and a shelf. The
  island is saved as the new island `new<grid>`. The vanilla ground paint, rivers, lakes and coast lines stay, to be
  repainted and moved.
- **A new 1800 island.** Checked on the installed game with moderate_3rdparty06_01, built in memory: 1,198 objects
  and 1,848 props cleared, 16,096 corners reshaped, none unmatched.
- **A new 1404 or 1701 island.** The build takes the island's objects, props and rivers off. `blankisland.blank_edits(source=)`
  reshapes the ground on the first open. The donor's ground textures stay, to be repainted.

Next: [Islands app: islands and modes](island-editor-modes.md). See also: [Islands app](island-editor.md), [Islands app: the tools, the checks and the edit file](island-editor-tools.md), [FileDB, the tree format of the new engine's level files](../formats/filedb.md).
