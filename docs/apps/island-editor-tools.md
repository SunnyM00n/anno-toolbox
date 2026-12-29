# Islands app: the tools, the checks and the edit file

This page shows what you can do in the Islands app: the tools, the checks, the edit file that the island build applies,
and the road piece editor.

Part of [Islands app](island-editor.md).

## Tools

Every change goes through the edit document (`editsession.CEditSession`) and can be undone. Each change keeps how to
take itself back, in the edit file and in the view.

**Objects**: select an object, prop or marker, then use these keys:

- W moves it.
- E turns it. E again tilts it about the model's own two horizontal axes, one at a time. There is no free rotation
  sphere, because it tilts models by accident.
- R scales it. A prop may stretch along one axis, as a waterfall does to reach its pool.
- Delete deletes, Ctrl+D duplicates (two tiles off), Esc deselects and F focuses.

You can also type the position, turn, tilts and scale into Properties. The edit file names an object by its model and
the position the build gave it (`islandedits.key`). It names an object without a model config of its own (a slot, a
herd, a marker) by its asset, `guid:<GUID>|x|y|z`.

**Heights** (H; S goes back to Select): raise, lower, flatten (to the height where the stroke began) or smooth, with a
radius in tiles and a strength. You paint with the right button, and a ring on the ground shows the brush. The edit
file keeps the change for each tile corner. The build adds it to the corner heights right after the builder has
computed them, and before anything is generated from them (heightmaps, height pages, LOD meshes and water maps). The
island is therefore built from the hand-shaped ground. Objects keep their own height, so move them to follow.

**Paint** (P): the Material gallery shows the island's material set (n_l03: the 30 ground textures taken from 2070) and
117's own ground materials. These are the 90 distinct ones of its 16 shipped material sets
(`terrain2070.vanilla_materials`). They are grouped by the game they come from (newest first; another game's island
shows its own), and each group is in its draw order, bottom layer first. Select a material and paint. The edit file
keeps whole strokes (material, radius, strength and the points), so a long stroke is a few points, not thousands of
texels.

The build hands the strokes to the builder (`islandedits.apply_paint`). Its material weights lay the strokes over the
composited 2070 layers with a soft round brush, in painting order (`islandground.paint_strokes`). It fills in the line
between a stroke's points at a quarter radius (`islandground.stroke_cover`), and the editor's preview does the same.
Without this, a fast drag, which records points far apart, would come out as a row of dots.

An island's set holds 32 materials (the material maps store IDs in 5 bits), and 2070's take 30. The first time you
select a 117 material, it therefore gets a free ID, and the edit file records it (`"materials"`). The build then writes
the island a set of its own, `a2070_materialset_<island>.cfg`. This is the 2070 set with each added material's entry
copied from its vanilla set (`terrain2070.island_material_set`). A painted material that the island's 2070 layers don't
use gets a weight layer of its own (`islandground.painted_layers`).

*Layer order between games*: 117 draws an island's materials in its material set's list order. 2070 draws a chunk's
layers in ascending `SplatID`. The island build carries that into the weights chunk by chunk.

Between games there is no shared scale, so the editor places a material brought in from another game by its family
(`materialorder`). Its name tells whether it's water, sand, soil, grass or rock. The family is ranked as 2070's SplatIDs
rank them (water 1; beach 770-780; grass and earth 800-825; mountain 840-870). The material goes into the island's list
before the first of the island's own materials of a higher family. A 117 grass painted on a built island therefore lies
over the island's sand and water and under its rock, as both games draw grass under rock. The island's own materials
never move.

The build writes the island's set in that order (`terrain2070.material_draw_order`) and encodes the material maps'
opacities in it (`CIslandBuilder.material_rank`). With no added material, both are as before, byte for byte. This hasn't
been seen in the game yet.

**Rivers and lakes** (L): the tool shows the river network as the island build computed it, from `<island>.water.json`
beside the built island. Each river is a ribbon along its centreline with a handle for each point, and each lake is a
handle at its level. On a vanilla 117 or 1800 island, it shows the island's own rivers and lakes ([Ground edits of
vanilla islands](island-editor-modes.md#ground-edits-of-vanilla-islands)). Click a handle and drag the gizmo. A river
point moves freely, its height being the water level there, and a lake moves only up and down. In Properties you set a
point's width or a lake's level by number. Delete removes a river point (two stay), and Ctrl+D inserts one halfway to
the next.

The edit file keeps a changed river whole and a lake by its level, numbered by the island build's network. The builder
takes the edits before it cuts anything (`CIslandBuilder(water_edits=...)`). An edited river replaces the computed one
before its bed and banks are carved, and a lake level replaces 2070's before the basin is dug. Banks, waterfalls and
the water maps therefore follow the hand-set water. A width is the network's (the river's core; the carved channel adds
its banks).

**Forest** (T): plant or clear forest tiles with the brush's radius. You can plant only on land, because 117 grows no
tree in the water. The edit file keeps the tiles that differ from the build. The build sets them in the island's
`TreeMap` right after it places the converted forest (`islandedits.apply_forest`). A planted tile joins the nearest
forest chunk, so the game's chunk-wise clearing still reaches it. On a 2070 island, planting creates tree objects and
clearing deletes them (Anno 2070 editing, above).

**The model library** (Object groups, searchable) has three parts:

- **2070**: every variation of 2070's landscape assets (mountains, stones, vegetation, trees, blocking and selectable
  props, simple and explorable objects; 392 with the Complete Edition). The developers' `testdata/` models don't ship
  and are left out.
- **117**: the game's model configs under `graphics/library`, `roman`, `celtic` and `roman_celtic` of every DLC
  (9,333).
- **117 editor-only**: what Ubisoft's own Islands app places and the game never offers
  (`islands/editorassets.py`). These are 311 assets whose template says `OnlyVisibleInEditor` or that carry
  `PlacableInEditor` / `AddToEditorObjectGrid`: 171 position markers, 48 herds, 40 audio spots, 31 fish and bird
  flocks, 15 sequence dummies, build blockers, feedback-grid modifiers and the map-exit blocker.

A click selects a model. The editor first makes a 2070 model drawable in the mod, as the island build does
(`IslandEditor.convert2070`; an edition without the model build lists no 2070 models here).

The Place tool (A) then shows the model under the cursor. A click places it, `[` and `]` turn it by 15 degrees, and S
goes back to Select so you can move it. A placed model is an `added_objects` entry. A 2070 model also keeps its
`"source"` (the 2070 config), so the build converts it again into an empty folder.

The editor writes an editor-only object by cloning one instance of its kind from the vanilla islands. All eight kinds
occur in the 89 shipped ones. It drops quest links and the source island's folder, and gives the clone the asset, an ID
and the position. The turn goes into `Direction` too, as every turned vanilla point object carries it (0..2pi, right
after `Position`).

The editor leaves out rivers, lakes and coastlines (splines), and the kinds that carry a Bezier path (third-party
feedback areas, Bezier paths and work-area slots). Fog banks, fish shoals, ambient and music areas and cameras live in a
session, not on an island.

### Place buildings

The **Buildings** dock (beside Object groups) lists what the open island's game can place: its buildings and every other
asset with a model. The editor reads the list from the game's own asset files the first time an island of that game
opens (Anno 117 takes about 8 seconds; later islands open the list at once).

1. Type a name, a GUID or a template into the search. **Buildings only** narrows the list to buildings. The groups
   follow the game's build menu where it has one (117, 1800), and otherwise the asset files' groups (2070, 1404, 2205)
   or the template. A row shows the asset's icon where the game names one, and its tooltip shows the model and the
   ground it may stand on.
2. Click a row (or drag it onto the view). The Place tool (A) shows the model under the cursor, standing on its build
   grid, with its footprint on the ground. The footprint is **green** where the game's rules allow it and **red** where
   they don't. The status bar gives the reason: off the island, needs land, needs the coast, needs water, or over
   another building.
3. `[` and `]` turn it in the game's steps (eighths in Anno 117, quarters in the other games). Hold **Shift** to place
   it off the grid (the Snap places setting applies then).
4. Click to place it. A red footprint still places, with the warning in the status bar, and Check rules lists it.
   Place again, or press S for Select. The new building moves, turns, copies (Ctrl+D, Ctrl+C / V), deletes and undoes
   like any object.

The Assets app's **Edit > Place this on the open island** and the Viewer's **File > Place on the open
island** hand an asset or a model to the same tool in the Toolbox's window. The island must be of the same game.

The build writes the placed building as a copy of an existing object. It takes the first of these that exists:

1. an object of the same asset on the island
2. an object of the same template on the island
3. an object of that asset or template from another island of the game (117 and 1800: it then carries the blocks of
   its template)
4. a plain object of the island carrying the asset (2070, 1404, 1701 and 2205 have no such blocks)

1701's footprints come from each model's `.info` file (the `NoBuildings` cells shifted by the `.ocf`'s offsets). For the
few models whose info holds none (landscape pieces), they come from the shipped islands' occupation grid. The live
check also warns about sloping ground, blocked ground (2070, 1404) and a rock or cliff in the footprint. A selected
building has its footprint drawn on the ground, red where it may not stand.
[Placing from the list](island-editor-spec.md#placing-from-the-list) says what was checked and what is still open.

### More terrain tools, the object brush and the grids

**Relief** (Height's options; `terraintools`) holds the height brush's other modes, so H still selects them and the brush
falloff applies. Each stroke is one height edit in the edit file and one undo step.

- **Noise** adds repeatable noise (value noise, two octaves, 3 tiles between its points). The same spot always gives
  the same relief, so a second stroke deepens it.
- **Terrace** pulls the ground halfway to the nearest step of one unit with each stamp.
- **Ramp** is drawn from one point to another. It lays a straight slope between the ground's own heights at both ends,
  and the band across it blends back by the falloff. The slope follows the mouse while you hold the button, and it's
  laid over the ground the stroke began on.
- **Spike removal** puts a corner that stands more than 0.4 units off the median of its eight neighbours on that
  median. It leaves a gentle slope alone.

**Spray model** (the Spray model tool, key O; `objectbrush`) sprays the model you selected in the library along the stroke. That
can be a model or an editor-only asset (in 1404 and 1701, where trees are objects, trees too; a forest tree has the
forest brush). The objects go within the radius, at least the spacing apart, and only on ground above the sea. They are
turned at random and scaled by up to 15 % either way (an editor-only asset keeps its size). A stroke places added
objects and is one undo step. It is random for each stroke, and the edit file keeps the objects, not the dice.

**Active map** (the Active map tool, key G; `cellbrush`, `islands/islandinfo`; vanilla 117 and 1800 islands): the cells of 8 x 8
tiles the game draws and copies into the session. Draw cells and Erase cells set the cells the brush touches. The view
outlines the drawn region on the ground and crosses the cells the edits changed. The build writes the cells into the
render data's `ActiveMap` and the `.a7minfo`'s `ActiveMapGrid`. It also cuts the island's `ActiveMapRect` around the
drawn cells (a rectangle set in Island properties wins). Nothing draws a cell that the island's stored meshes and
height pages don't reach. Erasing is therefore safe, and you should draw only cells the island has ground in. This hasn't
been seen in the game.

**Ford** (Active map's options, key G with the active map's tool; `cellbrush`, `islandgrids`; vanilla 117 and 1800 islands with a
ford grid): the river tiles units may cross. Lay ford and Erase ford set the tiles the brush's centre reaches. A ford
lies on a river tile in every island checked, so the brush lays none off the river (it erases anywhere). The view
marks the fords in the active map's tool with points on the ground and crosses the tiles the edits changed. The river
tiles show fainter, so you can see where a ford can go. The edit file keeps `ford` (`"x,z"` -> 1 or 0), only what
differs from the island's own. The build writes it into `WorldManager/FordGrid`. The active map and the ford share one
cell brush (`cellbrush.CCellEdits`): the tool is the same, and the Grid group selects the grid. This hasn't been seen in
the game.

**Herd area** (Active map's options, key G with the active map's tool; `cellbrush.CHerdEdits`, `islands/herdareas`; vanilla 117 and
1800 islands and converted ones with a herd grid): the tiles the island's herds roam. Add herds and Remove herds set
the tiles the brush's centre reaches, and the tool offers only land that isn't a river. The view outlines the area and
crosses the tiles the edits changed. The edit file keeps `herd` (`"x,z"` -> 1 or 0). The build sets the tiles in
`AnimalManager/HerdGrid` and draws the `HerdAreas` again, one entry for each connected region (a patch of fewer than 40
tiles isn't an area and is dropped). This hasn't been seen in the game.

**Environment** (Active map's options, key G with the active map's tool; `cellbrush`, `islandgrids`; vanilla 117 and 1800 islands
with the grid): the audio ambience zone of each 4 x 4 tiles (`WorldManager/EnvironmentGrid`). Select a zone in the Zone
box (Meadow, Forest, Mountain, Sea, River crossing, ...; the game's `EnvironmentType`). Paint zone then sets the cells
the brush's centre reaches. The view shows each cell's zone as a coloured point on the ground and crosses the cells the
edits changed. The edit file keeps `environment` (`"x,z"` -> the zone's number), only what differs from the island's
own. A zone changes the sound ambience the island plays there. As far as found, nothing in the ground or the rules
reads it. This hasn't been seen in the game.

**Surf** (the Surf tool, key U; `cellbrush`, `islands/surfmap`; vanilla 117 and 1800 islands): byte 1 of the render data's
sea map (`WaterInfos`, one cell for each 2 x 2 tiles), the coast waves the sea shader draws. Waves sets the cells under
the brush to the brush's strength (0.1 to 1 of 255), and Calm sets them to 0. The view marks cells with weaker waves in
blue and the changed ones in orange. Vanilla islands carry 255 nearly everywhere and lower values along some coasts
(roman_island_medium_03: 25,170 of 25,600 cells at 255). A height edit writes the depth byte only, and the two bytes
don't touch.

**Camera** (the viewport bar's Camera box; `desktop/flycamera`): Orbit turns about a pivot. Free fly turns about the
camera's own eye: the left button looks around, the wheel flies forward and back, the arrow keys slide along the
ground, and Page Up and Page Down lift. Free fly answers everything the renderer and the tools ask of the orbit camera,
so the picture stays where it is when you switch. Its look range is where the shadows centre and detail is selected.

**A prop's tint** (Properties, Tint): a colour button with an alpha, for a prop that carries one (the island's
`PropGrid` instances have `Color`). It's kept as `color` in the prop's edit record (a moved prop keeps it), copied and
pasted with the prop, and written into the `PropGrid`. The view doesn't tint props yet.

### Island settings

Edit > Island properties (`islandprops`, `desktop/desktopforms`) shows the settings of the open island, one tab for each
kind:

- **Island** (vanilla 117 and 1800): the grid (fixed by the island's files, shown), where the start coast faces
  (degrees; an island may leave it unset) and the active rectangle (x0, z0, x1, z1 in whole 8-tile cells, the size the
  map generator reads). It's written into the island's `.a7minfo` beside it, a loose file the game reads over its own
  (`meta`).
- **Pool registration** (an island saved as a new one): `IslandRegion`, `IslandDifficulty`, `IslandType` and
  `IslandPlaceholderSize`, with the values the game's own registrations use as choices. The problems
  (`islandmeta.check`) show as you type, and the values are kept all the same (`registration`).
- **Island properties** (2070): clime (0 above water, 1 underwater), difficulty and sea level at the top of the `.isd`,
  and the size shown (`properties`). 1404's islands have none of the three, and nothing is invented for them.

OK writes each tab as one undo step and keeps only what differs from the island.

### New islands and a mod's archive

- **A new 117 island** (`blankisland`): the vanilla island of a grid, cleared and with its ground shaped into a plateau
  island, saved as `new<grid>`.
- **A new 1800 island** (the Native list's New island (shaped)): the same shaping on any vanilla 1800 island of any
  grid (`blank_edits(..., source=)`), which the build replaces in place. New blank island keeps the vanilla terrain.
  The ground is shaped on the first open only, and the heights are the mapper's own from then on.
- **A new 1404 or 1701 island** (their Native lists' New blank island and New island (shaped), `App.open_blank`): one of
  the game's islands cleared in place like 1800's (objects, props and rivers off at the build, `"clear"` in the edit
  file). The same plateau rule also reshapes the shaped one. The ground textures are the donor's.
- **A new 2205 island doesn't exist**: its sessions are whole maps, which you edit as they are
  (formats/anno2205-map-format).
- **A new 2070 island** (`islandkit/formats/isd/blank`; the 2070 list's New island...): `isd2070.blank_island` in 2070's
  own form, named by its edit file (`source` and `new`: `size`, `seed`) and laid over the game's files for the editor
  and the build. It's written into the patch archive as `data/levels/islands/normal/new<size>.isd` with no far-view
  picture. It isn't known whether 2070 offers it.

**Open island from a mod** (File menu) selects a mod folder and lists its islands, loose and packed in its `.rda`
archives (`Files(archives=True)`). A loose file wins over an archive member of the same path, and a later archive wins
over an earlier one. An archive that can't be read is listed in `Files.unreadable`, and that isn't fatal. The game's
own mod loader opens none itself.

### Several objects, snapping and layers

**Selection** (`selection`): besides the one object a click selects, a selection can hold several. You add them one by
one, toggle them, take every shown entry inside a box on the ground, or take every entry of one model (or editor-only
asset). The selection is moved, turned (around its centre, each object turned with its position), scaled (sizes and
distances), deleted or duplicated together. Each operation is one step of the undo stack (`one_change` folds the steps
an operation makes into one).

**Copy** turns entries into a clipboard of plain data (each item's model or asset, its offset from the centre, turn and
scale; no forest trees). The clipboard survives JSON, so you can paste it on another island. **Paste** places it around
a point, optionally turned and with each item set onto the ground, as one change. A prop comes back as a prop.

In the window (`desktop/desktopgroup`), Shift+click adds an object to the selection or takes it out. A gizmo move
carries the rest along, and Delete and Ctrl+D act on all. The Edit menu has Copy (Ctrl+C), Paste (Ctrl+V, at the
cursor's spot on the ground), Select the same model (Ctrl+Shift+A), Snap places, Snap turns, Snap onto the ground, Brush
falloff, Selection to a layer and Layers (a Hidden and a Locked box for each layer). A locked layer's objects take no
click. A hidden layer's objects are hidden in the view the way a right-click hides, so Show hidden brings them back for
the moment.

Snap places, Snap turns, Snap onto the ground and Brush falloff belong to the open island. The menu shows the island's
own state each time it opens, and a change on one island doesn't carry over to the next. A new island starts from the
values in the settings page (File > Settings, "A new island starts with"; the defaults are off, off, off and smooth).

**Snapping** (`snapping.SSnap`: a place mode, a turn step, onto the ground) offers tile centres, tile corners, half and
quarter tiles, the diagonal lattice and the 8-tile cells of the active map. Turns go by eighths, 15 degrees or
quarters. Building grid (`footprints`): the editor moves a building with a footprint so that the turned footprint's
corners stand on whole tile corners (on an odd eighth, its origin on the diagonal lattice). A model without a footprint
falls back to the tile centres. A turn by the gizmo takes the turn setting and then puts the building back on its grid.
The rules are in [Placed objects](island-editor-spec.md#placed-objects).

**Edit layers** (`editlayers`): named groups that a mapper creates, hidden or locked as a whole. The edit file keeps
them under `layers` (`{name: {"hidden", "locked", "members": [keys]}}`). A placed object carries its layer in its own
record (`"layer"`), because its key changes with a save. The build reads neither. You can undo every change.

**Brush falloff** (`brushes.falloff`): smooth (the cosine the brushes always had, so older strokes paint the same),
linear, sharp, sphere, constant.

### Game rules

The editor's own checks (`islandrules`, `islandmeta`, `modcheck`) and snapping hold an island to these rules. The table
also says where each rule comes from:

| Rule | Value | Source |
|---|---|---|
| A 117 or 1800 island's grid | a multiple of 64 tiles; the game ships 64 to 768 | the `.a7me` dimensions and the page pyramid of every vanilla island |
| A tile is land | its four corners average over 0.0625 | the land bit of the island's water grid |
| Height range | about 128 world units either way | the coarse height map's 16 bits at 1/256 unit |
| Size classes (settling cost, land tax) | up to 9,000 land tiles Small, 18,000 Medium, 36,000 Large, 72,000 Extra large, beyond Continental | the game's island economy data; the class bounds read as the most land a class holds |
| Ground materials per island | 32 (IDs of 5 bits) | the material map encoding |
| Islands on one map | 127 | the game's island IDs |
| Slot size by grid | 128-256 untagged, up to 320 Medium, larger Large | the vanilla registrations |
| Registration values | the ones the game's own `RandomIsland` assets use (`islandmeta.known_values`); the game silently turns any other into the default | the vanilla assets |
| Turned objects | an odd eighth puts the origin where `x + z` and `z - x` are whole (tile corners and centres) | the placement rules |
| Slot turns | rounded to the nearest eighth; below 22.5 degrees either way none | the slot data |
| Island archive | the members packed at zlib level 1 (`78 01`); another level fails to load | seen in game |
| Mod folder | `modinfo.json` with a `ModID`; an `assets.xml` patch rooted in `ModOps`, each operation naming a `GUID` or `Path`; an island's `.a7minfo` beside its `.a7m`; every `FilePath` in the mod or the game | the mod loader's log |

### Build, install and restore

For the games that load archives (2070, 1404, 1701, 2205), one record for each game (`archivedelivery.SIslandDelivery`)
holds what differs:

- the files the edits make (`edited`)
- the archives they are packed into (`package`)
- the install, with the game's own files kept first (`install`)
- the restore
- whether an archive of the editor is in the game (`is_ours`)

`App.build_archives(key, install)`, `App.restore(key)` and `App.installed(key)` loop over it, and so does the Toolbox's
project build. The build's folder in the workspace holds the archives by their path in the install (2070:
`anno2070-patch/maindata/patch9.rda`). Installing into 2205 needs the setting `patch2205`, for a project too. Nothing is
built when no edit changes a file.

The editor keeps the game's own files outside the workspace, in one folder for each install under the tool's data
folder (`%LOCALAPPDATA%\anno-toolbox\game-backups\<game>-<hash of the install folder>`, `othergames/gamebackups.py`;
`ANNO_GAME_BACKUPS` moves it). A changed workspace setting therefore can't lose the copy that a restore needs. The
first time the editor looks for a copy that an earlier version kept in the workspace, it moves that copy into the
game-backups folder (copied, compared, then removed from the workspace). It takes a fresh copy whenever the file in the game isn't the Toolbox's own, which covers an update and the
launcher's file check. When a file of the Toolbox is in the game and the game's copy is missing, the build, the install and
the restore are refused ("verify the files in the launcher"). A 1404 archive or a 2070 `patch9.rda` built without the
copy would lose the game's files.

2205's archive index `maindata/file.db` has one owner, `othergames/delivery2205.py`. The Islands app's sessions and the
UI app's changed files are each in an archive of their own. The index in the game is always the game's own one, pointed
at every archive of the Toolbox that is installed. Installing or taking out one of them recomposes it from the kept copy, so
the two compose in any order (`tests/othergames/test_delivery2205.py`).

The Islands app writes its mod folders (the 117 and 1800 installs, a port's mod, `island port --out`) beside their
place and swaps them in (`modloader/modswap.py`, `place_folder` and `staged`). A copy that fails leaves the installed
mod as it was. The old copy goes to the recycle bin, and the mod ID is one folder name (never `..`). The editor never
replaces a folder that holds anything but this mod (another mod's `modinfo.json`, files without one).

## The edit file

`island-edits/<name>.json` (`islands/islandedits.py`) holds coordinates in Anno's own axes and no game data:

```json
{"format": 1,
 "objects": {"<cfg>|<x>|<y>|<z>": {"position": [x, y, z], "rotation": [x, y, z, w], "scale": 1}},
 "props": {"<cfg>|<x>|<y>|<z>": {"deleted": true}},
 "added_objects": [{"cfg": "...", "source": "<2070 cfg>", "position": [...], "rotation": [...], "scale": 1},
                   {"guid": 1003227, "template": "Herd", "name": "Herd Sheep", "position": [...], "rotation": [...]},
                   {"guid": 2955, "template": "Production", "clone": true, "variation": 0, "plain": true, ...}],
 "added_props": [],
 "heights": {"z,x": world units added to that corner},
 "paint": [{"material": id, "radius": tiles, "strength": 0.5, "points": [[x, z], ...]}],
 "materials": {"30": {"file": "<117 material cfg>", "set": "<its material set>"}},
 "rivers": {"0": {"points": [[x, water, z], ...], "widths": [...]}},
 "lakes": {"0": 4.5},
 "forest": {"x,z": 1},
 "meta": {"start_coast": degrees, "active_rect": [x0, z0, x1, z1]},
 "active": {"cx,cz": 1 or 0},
 "surf": {"cx,cz": 0..255},
 "area": {"x,z": 1 construction area, 0 none, or another area's ID},
 "herd": {"x,z": 1 or 0},
 "session": {"ambient": "amb_roman_01", "vegetation": "...", "playable_area": [x0, z0, x1, z1]},
 "registration": {"IslandType": "Normal;Starter", ...},
 "properties": {"clime": 0, "difficulty": 0, "sea_level": -28},
 "new": {"size": 128, "seed": 1}}
```

The build applies `meta`, `active` and `surf` to vanilla 117 and 1800 islands (`islandinfo`, `surfmap`). It applies
`area`, `herd` and `session` to those and to built islands (`islandedits`, `herdareas`, `sessionsettings`; island-editor
"Slots, herd areas, map pictures and session settings"). It applies `registration` to an island saved as a new one, and
`properties` and `new` to 2070-format islands (`islandkit/formats/isd/props`, `islandkit/formats/isd/blank`).

A file saved by an earlier version, which held its number under `"version"`, is read as it was and kept as `<name>.v<old>.bak` when the editor saves it again. A file that does not read is never taken for an empty one: it is kept beside the new file, and a file written by a later version is not replaced.

A prop's record may carry `"color": [r, g, b, a]`. An added object with `clone` is a copy of an object of the island
(its asset, else its template). `plain` (placed from the Buildings list) lets a plain object of the island stand in
when there is neither.

A 117 island's file adds `"source"` and `"target"`. Another game's file adds `"source"` and `"game"`. A blank 1800
island adds `"clear": true` (`islandkit/formats/a7m/edit117.clear`).

Anno is left-handed and `rdmglb` writes meshes untransformed, so the view mirrors x once (view x = size - x). The
editor reflects every position and rotation on the way in and back on saving (quaternion (x, -y, -z, w)), and the file
stays in Anno's coordinates.

Next: [Islands app: the full spec and its status](island-editor-spec.md). See also: [Islands app](island-editor.md), [Islands app: islands and modes](island-editor-modes.md).
