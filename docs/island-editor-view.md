# Island editor: the 3D view and the minimap

This page says how the editor draws an island: the 3D view, its particle effects, the GPU load, the game's rendering
rules it follows, and the minimap.

Part of [Island editor](island-editor.md).

## The 3D view

The view is built from these parts:

- `desktopview` is the Qt widget and the input.
- `desktoprender` is the part around it (moderngl).
- The GLSL is in `render/shaders`, the models in `render/modellibrary` and the camera in `render/camera`.
- The terrain, ribbons and pins are in `desktopgeometry`.
- Picking is in `desktoppick`: each instance is drawn as its number into the pixel under the cursor.

What the view draws comes from `islandeditor.CIslandEditor`. The meshes and textures as files come from its mixin
`islandassets.CIslandAssets`. It handles a converted or vanilla 117 island; Anno 2070 editing and the other games are
subclasses of the same shape.

- The island is read as JSON: heights at 2 samples a tile (1 over 512 tiles), splines, the water network, objects,
  props and forest.
- Each model's parts come from its config (`modelparts.model_parts`): mesh, textures, colour, shader and transforms.
  Only an `ORIENTATION_TRANSFORM` places a nested part. An animation transformer's `Rotation` is a sway in degrees,
  and read as a quaternion it twisted the sardine boats.
- Each mesh is read as glTF (`rdmglb`).
- Each texture is read as PNG (texconv; `.tga` resolves to `_0.dds` like `.psd`).
- All of it is cached in the workspace.

The view's parts:

- **Terrain**: drawn from the editor's heights (the render heightmap, `CoarseHeightMap`). The brushes' changes are
  uploaded row by row.
- **Ground**: the baked image (`islandview.albedo`) until the materials are in. After that, the view draws every
  material's own diffuse and normal map at full size, tiled at the material's repetition and blended by the editor's
  weight maps (up to 4 texels per tile; one shader over texture arrays). The paint brush changes those weight maps.
  Ground textures lose their alpha (a blend weight), and normal maps come as plain RGB normals (`full_normal`: Anno's
  keep the gloss in alpha).
- **Objects**: every placed object as its model config draws it, instanced once per config. A slot or tree asset
  without a config of its own takes the first model of its asset in the mod's `assets.xml`.
  - Normal maps come without tangents.
  - Banner leaves (ShaderID 28, `shader117`) are turned to the camera and to the sun in the shadow pass. The cards are
    read from the RDM (`rdmbanner.read_banner`), because a glTF carries unit normals, which lose the card size.
  - Parts on 117's water shader (ShaderID 7: waterfalls, river turbulence) are see-through.
  - Their flipbooks (8 x 8 frames on the waterfalls) are played frame by frame.
  - Any other water texture scrolls at its `cFlowSpeed`.
- **Forest**: every forest tile is planted with one of the region tree's models (a seeded pick per tile, as the
  island build does, `tile_pick`). Each tree is an entry of its own (kind `tree`, `tile:x,z`): it is listed per model and
  picked with a click, and Del clears its tile. The library's "forest of this island" group plants one. A forest tree
  stays on its tile (117's forest is a tile map): it has no gizmo.
- **Props**: the island's prop grid. Grass and bushes (a model placed more than 200 times) are the grass layer,
  without shadows and left out beyond 220 units **[M]**. Every prop is listed, picked, moved and deleted like an object:
  grass, bushes, 2070's waterfalls, their splashes, the rainbow, fires and lights.
- **Markers**: 117's editor-only objects (herds, audio spots, markers, blockers) as coloured pins per kind.
- **Pins for objects without a model**: an object whose asset names no model, only a placeholder, or whose config
  draws nothing (decals, effects only) is a white pin. An object whose asset or config the editor cannot read is the
  same pin, and the Checks tab says why. A pin keeps one size whatever its object's scale, and grows with the island
  (`desktopgeometry.pin_scale`: the base size up to 208 tiles a side, then in step with the island up to four times, so
  it stays about 13 px high on the whole view of an island of 208 to 832 tiles). The view draws the buildings, slots,
  ruins and units of an island with the model their asset names, by the object's variation, through the same model
  library as props ([Placed objects](island-editor.md#placed-objects)).
- **Sea, rivers and lakes**: plain lit surfaces (the sea at height 0, rivers as ribbons, lakes at their spline
  heights).
  - Each pixel of a river or lake is drawn once (a depth pass, then colour where the depth is equal), because two
    see-through surfaces would double into a light band.
  - Sun shadows follow the camera (2048 map).
  - The sky is a gradient with fog.
  - The frame is rendered at most at 1.5 pixels per point into a half-float target and finished with an ACES curve.
- **Hiding**: a right click on a model in the view, or on a model or category in the object list, hides that object,
  all of that model or the whole category, and shows what is hidden again. Hidden entries are dimmed. Hiding changes
  the view only, not the edits. "Hide foliage" takes out every plant at once: tree and vegetation assets, models from
  tree, bush, grass and plant folders, and the forest and grass layers.
- **Layers** (the Home tab's Layers group, one toggle each): objects, markers, effects (props), grass, forest and
  water, each on or off. The particle effects of a model follow its layer.
- **Theme**: the editor look's own colours follow the window's Light / Dark theme live (`viewcolors`, `render/light`).
  - The sky gradient and the fog it fades to follow it: a pale sky in Light, a slate one in Dark.
  - The empty view before an island is open follows it.
  - The overlays follow it: the brush ring, the selection box, the gizmo's active handle and a picked river point (the
    accent: bright yellow in Dark, a deeper orange that reads on the pale sky in Light).
  - The game-look modes (the game's light, 2070's look) keep the game's colours.
  - So do the colours that name a thing: the gizmo's axes, the markers' kinds and the water tool's lines.
  - The road piece editor's canvas (`suite/theme` `CANVAS`) switches with it, an open road window included.

When a reader has to leave something out, it reports that in the Log view tab and the status bar instead of staying
silent. Examples are editor-only assets, a damaged `.water.json`, a ground texture drawn in its mean colour and an 1800
install without its `assets.xml`.

### Particle effects

The Rendering menu's **Particles** draws the effects that models place (steam over a home, smoke, a waterfall's spray,
a hologram). It is off by default, because the effects cost frame time and the view then keeps drawing at 15 frames a
second. **Freeze particles** holds them as they are.

`scripts/editor_shots.py --particles` draws the same in a picture, at one fixed moment (`--fx-time`) so that two runs
agree. The effects are a sketch of where they sit and how big and bright they are, not the game's own picture.

- **What is drawn.** 117's `PARTICLE` blocks (baked `.rdp` files, `formats/rdp117`) and 2070's `EFFECT` entries
  (`.efc` files) of a model and of the models it nests, for every instance within 260 units of the camera (400 a
  model, 40,000 quads a frame, the nearest first).
  - Both are one record in the view (`render/particlefx`): a strip of ticks that repeats. Each particle is alive for a
    range of them, with its position, size, turn and colour per tick.
  - 117's file is the strip as stored.
  - 2070's emitters are run through the simulation that bakes them into that strip (`models/particles/particlebake2070`): born every
    PEP milliseconds, moving by the velocity curves, with colour and alpha over the age. This runs once per file in
    the background (about a tenth of a second each).
  - The view plays the strip from its clock and blends between ticks. A config's time scale slows it, and its colour
    and alpha tint it.
- **How a quad is drawn** (`render/particledraw`): a camera-facing, an upright (turning about the vertical) or a fixed
  card, one tile of the effect's texture atlas, additive or alpha-blended as the file says, lifted by the material's
  colour boost (`1 + (boost * 0.07)^2.2`, 1.8 for the glow materials). It is unlit, depth tested and not written.
  Blended cards are sorted far to near within a texture, and the additive ones come last.
- **Left out**:
  - effects hung on a bone (the view has no poses);
  - effects a model shows only in a state (damage, a visibility mask: the burning flames of a nested config);
  - 2070's mesh, line, arrow and wave-map emitters (not sprites; listed in the Log as `effect left out`);
  - a 2070 emitter that plays once only when a sequence names it (it then repeats);
  - wind, soft edges, shadows and fog on particles;
  - sorting between textures.

  The brightness (`GAIN`) is a guess against the editor's light.

### Decals on the terrain

The view draws the objects' DECALs (`editor/desktop/desktopdecals`, `render/decalmesh`). It lays each placed object's
decals (its config's and its nested configs', `CModelLibrary.decals`) on the drawn ground as a grid over the decal's
rectangle.

- One cell is about the terrain's sample step (at most 64 a side).
- Every vertex is at the height of the terrain the view shows, plus 4 mm. That terrain is the game's heights with the
  edits when the game terrain is on, else the session's.
- u runs along the decal's x and v along its z.
- The game's high-poly decal is a mesh over the terrain in the same way. How the engine cuts it was not read **[I]**.
- The meshes are made again when an object, a batch or the ground changes, one per pass and material.
- They are drawn blended, without writing depth, in the pass their data picks (117's rule,
  `rendering/material-passes.md` "Decals"): `OnStreets` 0 before the street models
  (`ShaderID` 19), `OnStreets` 1 after them, both before the other models; `Type Vehicle` after the models.
- They are drawn with the editor's model shader (no normal map; the colour map and the decal's opacity).

Seen offscreen (`out/agent-render6/5-decals/`): three 1800 buildings placed on a third-party island, their ground
decals following the slope. Still left out: a decal that is shown only in a state.

**1800's decal masks** (read from 1800's `decal_pbr.fx`, `decal_terrain.fx` and `model_common.fxh`, and 117's
`decal_terrain.fx`). A decal has no mask map of its own. What covers the ground is the colour map's alpha times the
material's opacity:

- `cOpacity` for the model decals (`ShaderID` 1, 3,506 of 1800's decals);
- `cDiffuseOpacity` for the terrain decals (`ShaderID` 2, 67; 117's terrain decals the same).

The configs set the latter to 0 or 0.7 on cracks and ice cracks, so that only their normal map lies on the ground. The
view reads both (their product: `configtree.material_fields`). So a terrain decal that is meant to leave the ground's
colour does not paint its own (white on the ice cracks). The white seen on the airship hangar's ground is its texture's
snow (an arctic hangar).

The decals take the sun's shadow (the model shader's decal kind, 3), so a building's ground does not stand bright in
its own shadow. The terrain decals clamp their texture coordinates at the edge (the game's `ClampTexCoord`). The view
repeats them, which only shows in a texture whose edge is not transparent.

Note: the decals were added on 2026-11-12, and the shader files were read on the same day.

### Streets of 2070 islands

2070 has no street models. A street is one byte per tile in the island's street grid (`sources/streetgrid2070`), and
the game draws each tile as one cell of the street type's sheet. The sheet is `Street/Diffuse` of the street asset: 4
x 8 cells of one tile each (`cell = row * 4 + column`). 52 of 2070's 384 islands store streets (the benchmark city has
2,031 tiles). The view draws them since 2026-11-22 (`editor/desktop/desktopstreets`, `sources/streetcells2070`).

The data:

- The island data carries `streets`: the tiles (x, z, street GUID), the cells under bridges and the sheet of each street
  type (`CIsland2070Editor.streets`).
- The tile (x, z) covers x to x + 1 and z to z + 1 of the island; the view's x is mirrored (`size - x`) as for every
  object.
- 2070's street types are 10, 11, 13, 14 and 15; the type 12 (underwater) and the values 10, 14 and 15 of the grid that
  the game works out at load time are not drawn.

The cell rule (2070's own; the cells' arms measured on the opaque edges of the five
sheets):

- A tile's four neighbours of the grid make a mask: 1 for +z, 2 for +x, 4 for -z, 8 for -x.
- The mask picks the shape: no neighbour a single (cells 0 and 1), one an end (2, 3), two opposite a straight (4 to 7),
  two at a right angle a corner (8 to 11), three a T (12, 13), four a cross (14, 15).
- The cells at turn 0 have these arms: the end opens to +x, the straight runs along x, the corner has +x and -z, the T
  is closed towards +z.
- One turn is a quarter clockwise seen from above (x to the right, z up): the bits of the mask move 1, 2, 4, 8, 1. The
  tile's point (s, t) (s along +x, t along +z) lies at (s, 1 - t), (1 - t, 1 - s), (1 - s, t) or (t, s) of the cell at
  turn 0 to 3 (`streetcells2070.tile_uv`; the island build's road pieces use the same function).
- A tile under a bridge counts as a street to its neighbours and takes the type of the first street beside it.

What is not 2070's, **[I]**:

- Which variant of a shape a tile wears, and the turn of a single or a cross: the game picks them with a seeded random
  number that is not known. The view takes a fixed hash of the tile, so an island always looks the same.
- The filled diagonals (2 x 2 blocks of one type), which the game turns into the wide-street and plaza cells 16 to 31,
  are drawn as the plain cells.
- The street colour and the pollution tint are not applied; the specular map is not read.

Where it draws: the view lays each tile as a decal on the drawn terrain (`render.decalmesh.conform`, one grid a tile
with the cell's uv) and draws them in their own pass (`decalmesh.STREET_CELLS`): after the decals before the streets,
before the decals after them. Every look of a 2070 island draws them the same way. Pictures of the editor look and the
2070 look (with the underwater looks, which share the pass) exist for the benchmark city and for the first campaign
chapter's sinking island, whose bridges and junctions show the rule.

Also seen in those pictures and left for later (owner, 2026-11-22): the buildings' video screens draw flat grey, and
white pin shapes stand over the city's buildings. The pins are objects whose config draws no model: the ground decals of the streets (cracks, sewers, crosswalks:
`SimpleObject` "street_props", 321 of the 415 pins on 40 islands), light sources (71) and the rainbows (16, a model
effect the view does not lay).
A config of a particle effect alone (fires and smoke: 39 of them) is no longer a pin, since 2026-11-24: its sprites
draw.

**2070's ground decals (2026-11-24).** A `TERRAINDECAL` of a 2070 config is laid as the view's decals:
`modelread.read_config` reads it (`SPlacedDecal`: half sizes `m_Extend`, the rectangle `m_TexCoords`, the first
material's diffuse map and colour, the transform), `CConfigModels.model` hands it on in the shape of
`modelparts._decals`, and the pass is "after the streets" (2070 draws its ground decals there, as 117 does a decal
with `OnStreets` 1). An object whose config holds nothing but such decals is no
pin any more and no dot (`desktoprender._dots_vao` leaves a batch out whose model lays decals); a decal whose map is not
in the game's files stays a pin, with its reason. The pin count of `tycooncity_n_l21` fell from 312 to 0. Not done:
the decal's colour alpha (2070's is 1 on all three), the normal map (none is set) and clicking a decal to select it (it
has no mesh to pick).

### Props of 1800 and 2205

A config of 1800 or 2205 can draw nothing but props: its `PropContainers` list `.prp` files at their own place (a box
pile, a slot module's bushes, an ice floe). The view nests them like files (`editor.modelparts`); of containers with
`VariationEnabled` the first is drawn. The asset viewer does not read props yet: such a config shows empty there.

### Foam sheets (waterfalls)

A 2070 foam material (`MODEL` shader 3; the falls, the fountains) reads its map as data. So the model shader has a foam
kind (`render/shaders.py`, `kind` 4; `FOAM_SHADER` 31, the mod's fall slot, which a built island's falls use too).

The foam kind works like this:

- It takes two plain (not sRGB) reads of the map, scrolling down at their own speeds.
- The grey is the product of both reds decoded together, lit by the sun without a shadow.
- The opacity is the first alpha times the second blue times the part's opacity.
- The speeds and the opacity are the means of the mesh's vertex colours (`modelread.foam_values`; the fade to the
  alpha-0 rows is lost) or a converted material's `cFloat3Value` and `cAlphaFactor` x 0.25.
- It is drawn blended after the models, with no shadow cast.

The viewer draws foam the same way (`viewer/modelrender`).

Note: before the foam kind, the map was drawn as a colour and the falls came out magenta.

### GPU load

The view draws on demand:

- every frame while it is being used (input, the camera, a gizmo);
- when something new has loaded;
- 15 frames a second only while flowing water or a flipbook is on screen.

After a frame that took more than 0.1 s with no input in the last 0.5 s, the view waits as long as that frame took
before it draws again (`desktopview.CIslandControls._resting`). An island that loads then leaves the window free
between its frames (performance.md 6, item 2).

Measured on n_l03 at rest: about 14 frames a second instead of the display's 60 or more.

Big islands are read coarser. The continental island (768 tiles, 3,504 objects, 44,878 props, 26,957 forest tiles) at
the full 2 samples per tile made a terrain mesh of 4.7 million triangles and a ground image of 3072 pixels, and took
21 s to draw. Over 512 tiles an island is read at one height sample per tile, and the ground image is at most 2048
pixels. The island data and ground image are cached on disk per island file (2.5 s and 18 s the first time,
milliseconds after).

The terrain and the instances are view-frustum culled (`render/cull`):

- The terrain's index buffer is ordered in at most 16 x 16 chunks, each with a box from its heights, and a run of
  chunks in view is one draw.
- A batch (one model) keeps its instance matrices sorted into 32-unit ground cells.
- Only the cells whose box (the instances' origins widened by the model's reach) touches the camera's six planes are
  gathered into the batch's draw buffer.
- The main pass therefore draws what is in view, while picking and the sun-shadow pass (which needs what lies outside
  the view too) keep the whole buffer.

Measured offscreen on `roman_dlc01_island_continental_01` (1600 x 1000, the editor look, shadows on, 20 frames each, a
real GPU through `scripts/editor_shots.py --bench 20`):

- whole island: 290 ms both ways (everything is in view);
- close up (40 units above the land) without culling: 426 ms, 3,697 draw calls, 48,036 instances and 1,179,648
  terrain triangles;
- close up with culling: 95 ms, 345 draw calls, 8,212 instances and 78,336 triangles.

Eight random cameras on the same island give the same picture to the last pixel with culling on and off
(`tests/editor/desktop/test_desktopcull.py` checks the same on a synthetic island). What is left of the close-up frame is the shadow
pass and the per-draw state each part sets from Python.

The view also picks each cell's **level of detail by 117's rule** (screen size, `render/cull.CCellTable` over all
batches at once). It draws the models' `_lodN` meshes at the coarser levels and leaves out what is too small on screen
(not markers). The sun-shadow pass draws only the casters in the sun's box at their level, so picking alone keeps the
whole buffer (`desktopbatches`: an instance buffer per pass and level). The view sets the light once per program and
frame, and lets go of a model's pixels once the GPU has them. With this, Egypt's continental quadrant (134,666
entries) went from 128 to about 30 ms a frame for the whole island (rendering/island-117-view.md "Speed").

Note: the rest frame rate was measured on 2026-10-15, the culling was added on 2026-10-27 and the level of detail on
2026-11-13.

### Performance switches

The ribbon's Performance tab ( [island-editor.md](island-editor.md#performance-switches)) turns off the
costly parts of a frame. A switch skips the work: the pass is not made, the map is not drawn, the simulation is not
stepped. `SViewOptions` holds each as a field of the same name, and the settings keep them
(`Settings.view_switches`, all on by default but `cloud_cache`: `desktopeditor.PERFORMANCE_OFF`). Clouds over
frames and Cloud shadow cache work the other way round: on, they save work by the game's own techniques.

| Switch | Field | What the view skips when it is off | Looks and games |
|---|---|---|---|
| Shadows | `shadows` | the shadow map and its casters: the view's own sun pass, the game look's cascades and their read-back | every look and game (the Rendering menu's Shadows is the same switch) |
| Water motion | `waves` | the water's clock is held: the ocean's FFT steps (117), the coast waves' steps (2070), the caustics' and flowing parts' motion; the view no longer redraws every 15th of a second while nothing else changes | every look and game that has moving water |
| Water reflections | `reflections` | the scene drawn a second time, mirrored, into the sea's reflection map (the map is cleared once and stays empty) | the seas of Anno 2070, 1404 and 1701 |
| Sky haze | `sky_haze` | the game look's visible sky and haze passes, and the clouds that go with them; the view's own sky shows | Anno 117's game look |
| Clouds | `clouds` | the cloud pass | Anno 117's game look |
| Clouds over frames | `temporal_scattering` | on: three quarters of the clouds' and fog's march, the rest reprojected from the last frames (`EF_TEMPORAL_ACCUM_CLOUDS`, `EF_TEMPORAL_ACCUM_FOG`); off, every pixel is marched every frame | Anno 117's game look on Direct3D 12 |
| Cloud shadow cache | `cloud_cache` | on: the self-shadow cache is not made anew in every frame but scrolled with the camera and blended; off by default, its blend changes the clouds' light | Anno 117's game look on Direct3D 12 |
| Ambient occlusion | `ambient_occlusion` | the occlusion pre-pass and its blur | Anno 1800's and 2205's game look |
| Still frame | `still_frame` | the game look's lit scene is kept while the camera, the light and the island stand still, and only the water, the sky and the post chain are drawn over it (the depth, the shadow casters and the shading are not made again) | Anno 117's game look |
| Idle rate | `idle_rate` | the redraws of moving water and clouds drop from 15 to 5 a second once there was no input for 3 seconds; the first input brings the full rate back | every look and game |
| Models in background | `background_pipelines` | on: a model's pipelines are made on background threads, and the model is drawn once they are in (a frame never waits for them); off, they are made in the frame that first draws the model | Anno 117's game look on Direct3D 12 |
| View in its own window | `own_window` (settings only, no view option; off by default) | on: the view draws into a native window of its own with its own swap chain, and the next frame is recorded while the graphics card draws the last; off, the view is a `QRhiWidget` whose every frame waits for the graphics card (performance.md section 6.7). Takes effect when the island editor opens next | every look on Direct3D 12 |
| VSync off | `vsync_off` (settings only, no view option; off by default) | on: the own window presents without waiting for the display (`NoVSync`), for benchmarking; the picture can tear. Takes effect at once (performance.md section 6.7) | the view in its own window |
| Frame cap | `frame_cap` (settings only, no view option; off by default) | on: the own window draws at most 60 frames a second, waiting on a precise timer between frames (performance.md section 6.7). Takes effect at once | the view in its own window |

The held clock is `SViewOptions.is_clock_held` (also true for Freeze particles' still picture). The view has no time of
day: the sun stands at one place (the editor look's fixed sun or the game's own light), so there is no sun simulation to
switch off. The sun's cost is the shadows above and the sky passes. No switch skips the view's own sky, the lighting
and the tone map, so the picture stays usable.

Note: added on 2026-11-22; not seen in the game yet.

### Frame cost

Beyond the GPU's work, a frame of the editor's look spends its time in Python: one draw call per part, level and pass,
each with its uniforms set first. What was done about it (2026-11-22):

- **Uniforms and maps that did not change are not written again** (`desktopuniforms.CUniformMemory`). Most parts of a
  frame share the plain values (no flipbook, no foam, the same sampler units) and many a map. The memory is forgotten
  before each run of part draws and after other code drew with the same programs (the decals, the mirrored pass of the
  sea). A program's uniform names are looked up once (`in` on a program walks all its members).
- **A still frame keeps the sun's shadow map.** It is drawn again only when the sun's matrix, the level-of-detail
  camera, the layers, the quality or the scene changed (an instance written, a mesh or a cut-out map in or out:
  `CRenderer._m_scene_serial`). A selection, a hover, flowing water and a gizmo drag redraw the frame but not the map.
  A camera that turns draws it each frame, because the levels of detail depend on the view.
- **The game's heights with the session's edits are added up once**, not each frame
  (`CFramePasses._game_heights_of`; a continental island's are millions of samples), again when the heights file or an
  edit of the heights is new.

The asset viewer (`viewer/modelrender`) sets the frame's light once per program and frame, not once per part, and keeps
its shadow map while only the camera moves, since that map does not depend on the camera. A model with a cloth
redraws it each frame. The game's own shaders look builds each constant buffer's layout key once per technique, not
each pass (`objectsnative._frame`).

Measured offscreen at 1600 x 1000, shadows on, medians over 40 frames, with other jobs on the same GPU (the numbers
move by a fifth from run to run; before and after were run alternately). "Turning" turns the camera a little each frame
(`scripts/editor_shots.py --bench`), "still" does not:

| Island (editor look) | Camera | Before | After |
|---|---|---|---|
| Anno 117 `roman_dlc01_island_continental_01` | whole, still | 138 ms | 44 ms |
| | whole, turning | 128 ms | 84 ms |
| | close, still | 37 ms | 16 ms |
| | close, turning | 40 ms | 24 ms |
| Anno 2205 `session_earth_08` | whole, still | 21 ms | 13 ms |
| | whole, turning | 22 ms | 20 ms |
| | close, still | 11 ms | 8 ms |
| Anno 1800 `moderate_l_01` | whole, still | 7.7 ms | 5.1 ms |
| | close, still | 8.6 ms | 7.1 ms |
| Anno 2070 `n_l03` | whole, still | 7.8 ms | 5.1 ms |
| | close, still | 7.7 ms | 5.8 ms |

The turning frames of 1800 and 2070 did not change within the noise (7 to 8 ms): their draw calls are few and the
frame is the GPU's. The pictures are the same as before, whole island and close up, in the editor's look on all four
islands and in 2070's and the underwater look on 2070's. At most 30 pixels of a picture differ (by up to 23 of 255), as
they do between two runs of the same code. The asset viewer drew a ship of nine parts in 1.8 ms instead of 2.3 ms, the
same picture. The game's own shaders look on Anno 117's `roman_island_medium_03` took 0.32 s instead of 0.56 s of
Python in the native pass's record step over 30 frames. Its frame stays the GPU's and the read-back's (44 ms).

What is left: the draw calls themselves. A turning camera on a continental island still makes about 4,900 of them a
frame (2,470 in the main pass and as many in the shadow pass), one per part and level, and moderngl has no multi-draw.

### Drawn by 117's rules

The editor is meant to draw an island in the same way the game does, by the rules read from the game's shaders
(`docs/rendering/`). The Rendering menu's switches do this, and each one is listed below with what it still leaves out.

117's rules are for 117 and built islands. The 2070 look is for islands edited for 2070: its three switches (2070
look, Underwater look, Caustics) are shown only while a 2070 island is open. The game's look and the 2070 look exclude
one another.

- **Game terrain**: the ground as the game draws it near the camera, rebuilt from the island's height pages exactly as
  the engine rebuilds them (Catmull-Rom upsampling plus the deltas, the coarse heightmap plus the page clamped to one
  unit; `gameterrain`), on the editor's half-tile grid. Seams between pages show here as in game.
  - It shows the saved island; the brushes keep editing the editor's own heights.
  - It is rebuilt once per island (about 10 s for n_l03), then cached.
  - Open: the engine's patch grid for near nodes (how many height samples a near node really takes) is open. Until it is known, the editor samples every half tile.
- **Game light** (it has no switch; the game's look draws in it): the game's light for a Roman day (`gamelook`).
  - The sun is at the 58-degree cap with the colour of the game's atmosphere.
  - The sky light is its nine spherical-harmonic coefficients at the game's 0.7, with an HDR sky from zenith to
    horizon.
  - The frame is finished like the game's: the colour cube of the ambient's grade (read from the install), exposure
    0.55, the shadow lift and the game's ACES curve (until the game's post chain, island-117-view.md phase 8).
  - The values are inferred (rendering/lighting.md 6).
- **2070 look** (islands edited for 2070), by 2070's own rules (`rendering/rendering-2070.md`):
  - Each 16-tile chunk paints its layers in its own order (the order per chunk and the 17x17 alpha maps,
    `ground2070`). The bottom layer is opaque and each further one is at `saturate(5*(a-1) + 6*coverage)` with `a` its
    texture's alpha, in raw gamma values.
  - The sun, ambient, sky colours and mood colour are those of the island's light set (`render/light2070`), read from
    the 2070 install. A surface island takes `North`, an island in an `underwater` folder `Underwater_Island`. Without
    an install the view takes a copy of `North`. 2070's "ambient where unlit, sun where lit" in linear light is an
    ambient light plus a sun light of the difference.
  - A final pass has the scene clipped at 2, the Uncharted 2 curve white at 2 and the mood colour.
  - The sea on Direct3D is drawn by 2070's own shaders (below).
  - Not yet: bloom, 2070's rivers and lakes, its gamma-space fog formula, clouds and the Blinn highlight.
- **Underwater look** (islands edited for 2070; Rendering > Underwater look, `--looks underwater` in
  `scripts/editor_shots.py`): the 2070 look as the game shows the sea floor from below, for the underwater islands
  (the shader's `underwater`). Colours are worked in gamma space.
  - Light is absorbed per channel by `(1 - depth)^(1.97, 1.09, 1.09)` with `depth = max(-y / 36, distance / 72)`, so
    the red is gone first.
  - The haze takes over with the weight `(distance / 57.2)^2.52`. Its colour is the light from above times
    `saturate((1 - (v.y * 0.5 + 0.5))^(1.97, 1.09, 1.09) + eye.y / 72) * 0.6`, with `v` from the pixel to the eye. So
    it is dark looking down and white looking up. An empty pixel (the sky) takes that colour too.
  - An eye above the sea counts as at the surface. The sea's surface and the dark bed are not drawn, and the frame is
    finished as in the 2070 look.
  - The light colour is the sun of the open sea's set, `Underwater_Void` (3.5 in gamma in the shipped file).
  - **Caustics** add two layers of light patterns drifting against each other, stronger with depth, before the
    absorption. The patterns are procedural, while the game samples a texture, so only their kind and strength follow
    it (frozen with Freeze particles' clock in `scripts/editor_shots.py`, `--looks caustics`). Their strength is ours **[M]**.
  - Not yet: caustics scaled by the surface's slope and shadow, the sun rays, plankton and bubbles, and the light of
    point lights through water.
  - Seen on `u_m14_rift` (render only, not compared with the game's own picture).
- **The game's own shaders** (Rendering > The game's own shaders, `--looks shaders` in `scripts/editor_shots.py` with
  `--renderer d3d12`; phase 1 of `rendering/island-117-view.md`): on Direct3D 12, a
  117 island's terrain (height pages, the game's bake, its shadow) and objects are drawn by the game's own shaders into
  the engine's G-buffer and lit by its deferred shading in game light (`desktopgame`, `desktopgameobjects`,
  `render/terraindraw`; phases 1-5). The sea, rivers and lakes and the config decals are drawn that way too
  (`desktopgamedecals`). Particles are still the view's, drawn over it.

  This is a 117 island's only full look, and it is on by default where the view draws on Direct3D 12 (the app's
  default device there). The view's own look draws only while the game's shaders compile on a first start and where
  they fail (per model, else the whole view). Its meshes and maps are not loaded while the game's look draws; picking
  then clicks the objects' boxes (island-117-view.md "Speed", part 6).

  The game's shaders also draw the visible sky, haze and clouds, and its grade, tone map and eye adaptation. The
  water parts read the scene behind them (phases 6 to 8, island-117-view.md). The sea, coast waves, rivers and lakes
  and the session fog are drawn by the game's shaders too (phase 6, steps 2 to 4; phase 7). Where those do not draw,
  the view's own water is plain see-through surfaces.

  **The terrain by the game's shipped shaders**: where the Toolbox's Direct3D 12 module is installed, the terrain's
  nodes and their shadow are drawn by the game's own compiled terrain shader as it ships. They are not drawn by a copy
  that the Toolbox rewrites and compiles. The rest of this look is drawn as before. It looks the same, with sharper
  rock faces at a grazing angle (the game's anisotropic filtering). Not checked against the game's own picture
  (`rendering/native-backend.md` section 9).

  **The start-up stage**: the first start after a game update prepares this look's shaders.
  - While the start-up screen shows, it compiles what an island needs first (the shaders the game does not ship, the
    look's fixed passes).
  - Once the window is up, every model shader the game ships compiles in the background, with "Preparing game
    shaders: n of m" in the status bar. An island opened meanwhile goes first.
  - A later start skips both.
  - When an update draws a part of the look with the game's own shaders, or after a game update, a pop-up offers to
    remove the compiled shaders no longer needed (Help > Remove unused game shaders at any time).
  - Not seen in the installed program yet (`tool-suite.md` section 21, "The start-up stage").
- **Go to** (the Home tab): `x z [distance] [turn]` points the camera at a place in tiles, from a turn in degrees. This
  shows the same spot in a 2070 and a 117 island one after the other (how the falls were compared).

**Rendering quality** (Rendering > Rendering quality): for an island of 117 or 1800 the view draws as 117's graphics
options set it. The first entry, "As set in the game", follows the player's own Anno 117 settings (its `engine.ini`,
read only). Then come the game's presets Low, Medium, High, Very high and Ultra high. Custom… opens a window with the
game's preset list and a level per area (water, lighting, shadow, terrain, texture, anti-aliasing, object, view
distance, raytracing and crowds), and the render scale of ours. Without 117's settings the view draws at Medium. The
older games' islands are drawn at their best, and the menu is greyed.

The areas' levels set the level of detail's bias and the smallest object drawn from the game's own quality level. They
also set the shadow map and cascades, the draw distance, the largest map side, the tessellation, the bake, the
effects and the particle budget. The setting applies in both looks and in the game's shaders. A change of the shadow
map, the maps' size or the tessellation makes the game's shaders draw the frame anew (Medium to High on
`roman_island_medium_03`: 11 s; rendering/island-117-view.md "Speed", part 14).
The values, sources and measurements are in [`rendering/quality.md`](rendering/quality.md).

Note: the game's own shaders were added from 2026-11-12 to 2026-11-14, and the rendering quality on 2026-11-13. The
2070 look's three switches were limited to 2070 islands on 2026-11-18. The terrain by the game's shipped shaders and the
start-up stage date from 2026-11-17. The change from Medium to High took 24 s before 2026-11-17.

### Looks

- **117's islands** (and 1800's and 2205's once their game look exists): the game's own shaders are the look. The
  editor's own look is the plain fallback. It is drawn only while those shaders compile on a first start and where
  they fail (per model, else the whole view), and its full scene is not loaded while the game's look draws
  (`rendering/island-117-view.md` "Speed", part 6: built).
- **Rendering > The game's shipped shaders** (117's islands; on by default, kept in the settings as
  `native_shaders`): on, 117's game look binds the shaders the game ships as they are, every phase of
  `rendering/native-backend.md`. Off, the earlier way draws all of it (the game's
  sources compiled and rewritten for the view). A change makes the open view's game look again.
  - It is greyed out, its tip saying why, where the shipped shaders cannot be bound: no native module, a view not on
    Direct3D 12, a device without shader model 6.2 and binding tier 2, or a failure while it was made
    (`nativegpu.blocker`).
  - A phase that fails alone goes to the earlier way by itself and says so once.
  - The per-phase `ANNO_NATIVE_*` variables stay for debugging (native-backend.md section 16).
- **There is no OpenGL imitation of 117's look**, that is, no look that draws a 117 island on OpenGL with the game's
  light, ground blend and colour grade. The following do not exist for that reason:
  - the Rendering menu's Game ground and Game light switches
  - the game-ground blend of the editor's ground (its coverage maps, `IslandEditor.ground_coverage`)
  - `editor_shots`' `game` look
  - the read-back of the sky passes' prefiltered cube (`gamesky.CSkyPasses.reflection_levels`: our look's reflection)
  - Game water, the OpenGL model of the game's water (`WATER_GAME_FS`, `gamelook.water`). The game's own sea, rivers
    and lakes replace it, and the fallback's water is the plain surfaces
  - the terrain shader's ground mode 2 with its `coverage` sampler

  These stay, because other parts read them:
  - `render/gamelook` (117's sky light, sun and grade tables: the light and grade of the game's shaders look until its
    post chain, the viewer, 2070's grade in `world/grade2070`)
  - `render/gameground` (the viewer's ground)
  - the game light itself (`SViewOptions.game_light`, set by the game's look)
  - Game terrain (the heights that the view's picking and its fallback ground follow)

  The editor look's ground for 117's, 1800's and 2205's islands is the simplest fallback: each material's flat colour
  (the mean of its diffuse map) by its weight, with no detail maps (`desktopground.PLAIN_GROUND`). 2070's, 1404's and
  1701's islands keep the editor's look. It is their only look, with their seas drawn by their own shaders (see
  below). The numbers before and after are in `rendering/island-117-view.md` "Speed",
  part 8.

Note: these looks were decided on 2026-11-13; the OpenGL imitation was removed on 2026-11-14 and 2026-11-15.

### 2070's sea by the game's shaders

On Direct3D (12, the default, or 11) a 2070 island's sea is drawn by 2070's own water shaders over the view's own
terrain and models, in whichever look the island has (`desktopsea2070`, `render/ocean2070`). This applies to an island
of Anno 2070 and to one edited for 2070. The shaders draw:

- the wave maps and the sky that the water reflects
- the ocean's chunks, refracting what lies below with the light absorbed by the depth
- the caustics on the sea floor
- the island's water info map, built from its heights as the game builds it (waves calmer at the coast) and made again
  when the heights are edited
- the coast waves by `waterwaves.fx` (`render/coast2070`): a height field of 128 units round what the camera sees,
  stepped 30 times a second, with surf and foam along every coast. A picture starts them 20 s early, so they show
  settled
- the planar reflection: the view's own terrain and models mirrored in the water and clipped there
  (`camera.oblique_near`)
- the island's own ambient set (its area by the island's kind, the set the world's areas name)

The sun's shadow does not fall on the sea: the game's shader compares a distance of 0 there, so its sea is lit
everywhere, and the view's is too.

The view's own sea stays the fallback:

- while the shaders compile;
- where they fail (said once on the message line);
- with the water layer off;
- under water;
- on OpenGL.

Rivers and lakes stay the view's. While the game's sea draws, the frame is drawn without multisampling (its depth is
read). `rendering/shader-compile.md` section 10, "2070's sea in the island view", says
what is the game's and what stands in. It also says why 1404's and 1701's seas need their own passes.

The seam in the view (for the island view's other looks): `desktoprender.CRenderer._game_sea` asks each of the old
games' seas whether it draws (`wanted`: the island's game, its install, Direct3D, the water layer).

- `_targets(..., is_single=True)` makes the frame single-sampled for it.
- Its `draw` runs after the opaque parts and the dots, before `_draw_sea`, setting `game_sea` (so the view's own sea
  and its sea bed are left out).
- It reads the frame's colour and depth targets (`t["color"]`, `t["depth"]`) and restores the depth test after its
  composites.

What the seas share is `desktopsea.CIslandSea`:

- its shaders and maps, compiled and read once in the background (`_compiled`);
- the layer over the view's depth, cleared with the mirrored scene drawn at a frame's start (`_begin`), and composited
  back with the depth test on again (`_end`);
- the copies, the camera and the sun in the game's axes and units;
- the failure, said once;
- a map built from the island's heights in the background (`_heights_map`);
- the island's set, profile or area by its folder (`by_folder`);
- the compiler build of the game's record (`Files.compiler`).

A sea says its games, makes itself ready and records its own passes between `_begin` and `_end`.

Note: added on 2026-11-14.

### 1701's sea by the game's shaders

On Direct3D (12 or 11) an Anno 1701 island's sea is drawn by 1701's own water shaders over the view's own terrain and
models (`desktopsea1701`, `render/ocean1701`). It is the game's projected grid over the part of the sea the camera
sees, with its waves from the game's wave texture.

- It refracts the view's frame, and reflects the view's scene mirrored in the water and the game's sky cube.
- It is coloured by the island's ambient profile (`North`, or `South` for an island of the southern folder).
- The waves are calmer where the water is shallow.

The coast waves are drawn too. Every coast line is drawn each frame as the game's strip into the terrain's wave
texture by `coastline.fx` (`render/coast1701`, from the lines with their edits, flat and steep coasts by their own
technique), which lifts the sea along the shore. The sun's shadow falls on the sea (the view's own shadow map read as
the game reads its own, see below). The game draws no sea from a camera lower than half a tile above the water; the
view draws its own there.

`rendering/shader-compile.md` section 13, "The sea", says what is the game's and what
stands in: the water depth from the view's depth, the sea floor round the island at its border's height, the view's
casters for the game's, and no ships' wakes. Rivers and lakes stay the view's.

Note: added on 2026-11-14.

### 1404's sea by the game's shaders

On Direct3D (12 or 11) an Anno 1404 island's sea is drawn by 1404's own water shaders over the view's own terrain and
models (`desktopsea1404`, `render/ocean1404`). It is the game's projected grid (1701's design with 1404's numbers) over
the part of the sea the camera sees.

- Its great and medium waves are calmed near the coast by the island's water depth map. The map is built from the
  island's heights as the game builds it, and made again in the background when the heights are edited.
- The shallow water is clear over the sand.
- The sea refracts the view's frame with the caustics, and reflects the view's scene mirrored in the water and the sky
  cube that 1404's sky shader renders.
- It has foam on the choppy crests and uses the island's ambient set (`North`, or `South` for an island of the
  southern folder).
- The game draws no sea from a camera lower than 0.1 above the water.

The sun's shadow falls on the sea too. The view's own sun shadow map (its models, not the terrain) is read by the
game's `StandardShadow` technique in the game's axes and units (`desktopsea.CIslandSea._view_shadow`; the same for
1701's sea).

`rendering/shader-compile.md` section 12, "The sea", says what is the game's and what
stands in: the depth map's scale from the set, the view's casters for the game's, and no rain and no ships' waves.
Rivers and lakes stay the view's.

Known gaps of the editor's own look: the ground's blend is linear, where 117 sharpens material edges by height
(`AlphaSharpness`); the particle effects are a sketch ([Particle effects](#particle-effects)).

Note: added on 2026-11-14.

## Minimap

The Minimap dock (`editor/minimap`, `desktop/minimappanel`) paints the island in the same way Anno 117 paints its
session minimap, from the editor's current heights. It is repainted 150 ms after the heights stop changing. The rules:

- A pixel is two samples of a tile.
- **Land** is a height above sea level (compared as the game stores it, 128 to a unit).
- The **coast** is the outline colour, fading in as a 5 x 5 box over the land mask passes 0.25 to 0.5, then outline to
  normal up to 0.75.
- Inside, the **normal** colour turns to the **mountain** colour with height, up to 40.
- Sea is clear and shows the dock's sea colour.
- **Underwater plateaus** are teal (49, 110, 133) with a (158, 224, 255) border. They are clear pixels above -28 and
  at most at sea level, as patches with open sea all round (a patch that touches painted land is a shelf or a lake and
  stays sea). The plateau is shaded a little lighter with height. A 2070 underwater island, say `u_m14_rift`, shows as
  one teal shape.

The three colours are neutral stand-ins (`minimap.LAND_COLORS`). The game's colours are in its minimap scene asset,
which the editor does not read yet (`paint(..., colors=...)` takes them).

When a paint fails, the status line says so and the dock keeps its last picture.

Limits: the picture is drawn from the editor's own formula and was not compared with a game screenshot. x runs right
and z down, as the heights are stored. Fog, owners and the camera frame of the game's minimap are not drawn.

## Archived tuning

These values were switched back to the plain mapping. The table gives each old value and its reason:

| Name | Old value | Why it existed |
|---|---|---|
| `modellibrary.BANNER_ALBEDO` | 0.55 | Darkened the pale 2070 leaf sheets as the game's shader did at 0.4. The plain value is 1.0, as the shader's own plain value. |
| `desktopground.GROUND_TEXTURE_MAX` | 1024 | The editor drew 2070's ground at 117's material size. The plain value is 512, 2070's own. |

Note: switched back on 2026-11-06.
