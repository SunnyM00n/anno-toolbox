# Rendering quality for 117 and 1800

The Islands app and the Viewer draw 117's and 1800's islands at a quality you select, so they run on modest graphics
cards. The older games (2205, 2070, 1404, 1701) draw at their best, because they are easy to draw.

The views set their quality the way 117's own graphics options do: the game's quality presets, and Custom with a level per
area of the game. Until you choose, they follow your own Anno 117 settings. The module is `render/quality.py` (no Qt, no
GPU), and the budgets per level are in `render/qualitybudgets.py`. `suite/widgets/qualitydialog.py` holds the menu entries
and the Custom window. The setting is `Settings.quality`, kept per game. It holds nothing (the player's settings), a
preset's name, or a Custom record. The menu is Rendering > Rendering quality in the Islands app and View > Rendering >
Rendering quality in the Viewer. None of this is checked in the game. The values come from the games' files where they
give one, and the Toolbox sets the rest.

The marks:

- **[F]** is read from the game's files, texts or log.
- **[R]** is the game's rule, not yet seen in a run.
- **[I]** is inferred.
- **[O]** is a value the Toolbox sets where the game's value isn't known or doesn't fit the view.
- **[open]** isn't read.

## The game's graphics settings (117)

### Where they are kept

The player's settings are in `<Documents>/Anno 117 - Pax Romana/config/engine.ini`, a JSON file, block `RenderEngine`
**[F]**:

- `QualitySetting`: the preset, one of `Low`, `Medium`, `High`, `VeryHigh`, `UltraHigh` and `Custom` (the enum's names in
  the game's order).
- `Custom`: a level per area, `Water`, `Lighting`, `Shadow`, `Terrain`, `Texture`, `AA`, `Object`, `ViewDistance`,
  `Raytracing` and `FeedbackQualityLevel`.
- `Upscaling` (the upscaler and the mode of each: `Upscaling`, `DLSS`, `XeSS`, `FSR`, `DLSSModel`,
  `DLSSRayReconstruction`) and `FrameGen` (`Reflex`, `XeLL`, `AntiLag`, `FrameGeneration` and a mode per vendor).
- `ExtendedCameraDistance`: the option "Increased camera distance". With it, the engine reads
  `enginesettings/extended.xml` instead of `default.xml`.
- `EnableHDR`, `HDRMaxLuminance` and `HDRExposure`; `Window.VSync`, `Window.MaxFPS` and the window's size.

The game ships its own start file, `data/base/config/game/engine.ini`. It sets `QualitySetting` `Custom` with Water 2,
Lighting 3, Shadow 4, Terrain 2, Texture 2, AA 0, Object 4, ViewDistance 3, Raytracing 0 and FeedbackQualityLevel 2
**[F]**.

The renderer applies 23 settings in this order: `Water`, `Lighting`, `Shadow`, `Terrain`, `Texture`, `AA`, `VSYNC`,
`Object`, `ViewDistance`, `Raytracing`, then the upscaling and frame generation keys. The game's log writes each change
as `UpdateEngineSettings:   Shadow: 3 -> 4` **[F]**. `FeedbackQualityLevel` isn't among them, because the game's own
side reads it (below).

### The options menu

The Graphics page of the options lists these entries **[F]** (texts from `texts_english.xml` and `texts_german.xml`
by their names):

| Area (`engine.ini`) | Entry (en / de) | The game's tip | Levels |
|---|---|---|---|
| (`QualitySetting`) | Graphics Quality / Grafikqualität | "Choose a predefined graphics setup." | Low, Medium, High, Very High, Ultra High, Custom |
| `Water` | Water Quality / Wasserqualität | the level of detail of water and reflections | 0 to 3 |
| `Lighting` | Lighting Quality / Beleuchtungsqualität | the lighting quality | 0 to 3 |
| `Shadow` | Shadow Quality / Schattenqualität | the shadows' quality | 0 to 4 |
| `Terrain` | Terrain Quality / Terrainqualität | the terrain's complexity | 0 to 2 |
| `Texture` | Texture Quality / Texturqualität | more detailed textures | 0 to 2 |
| `AA` | Anti-Aliasing | how polygon edges are smoothed | 0 to 3 |
| `Object` | Object Quality / Objektqualität | the complexity of buildings and vegetation | 0 to 4 |
| `ViewDistance` | View Distance / Sichtweite | the distance at which buildings, units and vegetation appear | 0 to 4 |
| `Raytracing` | Raytracing | the ray-traced quality, with a card that has hardware ray tracing | 0 to 3 |
| `FeedbackQualityLevel` | Crowds / Menschenmengen | how many people the streets show | 0 to 4 |

The page also has these options:

- the upscaler (Off, DLSS Super Resolution, FSR Upscaling, Xe Super Sampling, with their modes from Ultra Performance to
  Native AA and DLAA),
- frame generation and the low-latency modes,
- "Disable Rain and Fog" (weather effects),
- the increased camera distance,
- the window mode, the resolution and the adapter.

The texts also hold 2x, 4x and 8x MSAA and TAA for anti-aliasing, and an older "Shader Quality" entry that no setting
names any more.

Each area's top level is the level that the player's file and the game's log show at Ultra High (3, 3, 4, 2, 2, 3, 4, 4,
3, 4 in the order of the table). That this is the top level is **[I]**. The game accepts 0 to 2 for `Texture`, and it says
so when a file holds another value **[F]**. The names of the single levels in each list are **[open]**.

### The presets

**Ultra High** sets every area to its top level **[F]**. The player's `engine.ini` and the game's log at Ultra High hold
exactly these levels. The `Custom` block of the file holds the levels the game last applied, whatever the preset
**[I]**: it changed with them in the log.

**Low to Very High** set their levels in the program, not in a file. They aren't read **[open]**.

My log showed Water 3, Lighting 2, Shadow 3, Terrain 2, Texture 2, Object 3, ViewDistance 3 and Raytracing 2 at Ultra
High up to the first start of update 2.1, and the tops above from the next start on. This comes from 326 logs.

### What each area changes

| Area | What changes | Mark |
|---|---|---|
| `Lighting` | which shipped graphics set the shaders are compiled with. The 20 sets are 10 pairs (deferred, and forward with multisampling): none with SSAO; SSAO with 2 samples; SSAO, local light shadows and SSR with 4 samples; and these with the local ambient and specular occlusion besides. Each but the last also comes with ray-traced light, and some with ray-traced reflections | the sets [F], their order as four levels [I] |
| `Shadow` | the sun's cascades the shading reads (`cUsedShadowPartitions`, 1 to 4) and the shadow map | the constant [F]; the counts and sizes per level [open] |
| `Terrain` | the terrain shaders' `TESSELLATION_QUALITY` 0 to 2 (three lists shipped; a fixed factor of 2 at 0, 3 at 1 and 2) and the size of the terrain's baked ground cache | the defines [F]; that the level selects them [I]; the cache's sizes [open] |
| `Texture` | how many top levels of a map are dropped when it loads (0 at level 2, up to 1 at level 1, up to 2 at level 0) and the video memory the texture streaming may use (1,536, 650 and 500 MiB at levels 2, 1 and 0, plus a share of the card's memory above 8 GiB) | [F]; the section "How the Texture level works" below has the rule. It doesn't select a `_<level>.dds` file: only `<name>.dds` and `<name>_0.dds` are opened |
| `Object` and `ViewDistance` | one `QualityLevel` record of `enginesettings/default.xml` (0 to 4): `ViewDistance` (the far plane), `ObjectViewDistance`, the cluster distances, the cache factors, `MinimumObjectSizeInPixels` and `LODBias` | the record's values [F]; which area selects the record [open] |
| `Water` | the water's detail and its reflections (the game's tip) | [open] |
| `AA` | the edge smoothing: TAA or multisampling (the shipped sets have 1, 2 and 4 samples) | which level is which [open] |
| `Raytracing` | the ray-traced light (`RTGI_QUALITY` 1 to 3, six lists shipped) and ray-traced reflections | the defines [F]; the mapping [I] |
| `FeedbackQualityLevel` | the units the game spawns: `UnitCountFactorByQualitySetting` {0.3, 0.6, 1, 1.2, 1.5} and the clip distances of `ClippingInfos` per level (`QualityLevelClipping`: Low .. UltraHigh), asset 2002022 `FeedbackParametersGlobal` in `assets.xml` | [F] |

The upscalers draw the scene at a share of the screen and scale it up. This is the only way the game lowers its
resolution. It has no render scale of its own **[F]**: no such key or text exists.

### How the Texture level works

The `Texture` level is 0, 1 or 2 in `engine.ini`. The game turns it around before it uses it: level 2 becomes its first
step, the best, and level 0 its last **[R]**. So Ultra High, which sets Texture 2, gets the largest texture budget and
loses no levels of any map.

Level 2 is not the smallest budget. The game's budget table is ordered from the best step down,
and the game turns the level around before it indexes the table. The rules in this section are marked **[R]**: not yet
seen in a run.

**The budget.** The texture streaming keeps the levels the shaders ask for (the mip feedback) inside one budget of video
memory **[R]**:

| `Texture` | Step | Budget | Share of the card's memory above 8 GiB |
|---|---|---|---|
| 2 | 1 | 1,536 MiB | a tenth |
| 1 | 2 | 650 MiB | a twentieth |
| 0 | 3 | 500 MiB | a fortieth |

- A card with more than 8 GiB adds its share on top **[R]**. The game adds it only when two switches of its own allow it.
  Where they are set is **[open]**.
- On a card with 16 GiB, the three budgets would be about 2,320, 1,040 and 700 MiB with the extra **[I]**, and
  1,536, 650 and 500 MiB without it.
- Two further states of the streaming take 150 MiB off the budget, or the lesser of half of it and 250 MiB. What switches
  them is **[open]**.
- The streaming admits a level while the resident bytes, the bytes already asked for and the new level fit the budget.
  Under half of the budget it raises levels freely. Over 85 % of it, it is under pressure **[I]**.
- Each step also sets three small numbers of the streaming (5, 4, 3; 2, 3, 4; and 5, 6, 7). What they limit is
  **[open]**.

**The size.** A map loses its top levels when it loads **[R]**. The number of levels dropped is the lesser of these two:

1. What the map can lose. This comes from its own entry in `data/base/config/engine/imageinfos.dat`, the halvings that
   keep both sides a multiple of 4, and one level less than its levels (at most 4 for the usual kinds of map).
2. The larger of the step's own number and the map's own request (0 to 3, set by whoever loads it). Level 2 gives 0,
   level 1 gives 1 and level 0 gives 2. It is one less when the map's request says so.

Exceptions:

- UI maps ignore the step.
- Model maps whose path holds `_lod4_` ignore it as well, and are cut to the step plus one level at most.

| Map side | Texture 2 | Texture 1 | Texture 0 |
|---|---|---|---|
| 4096 | 4096 | 2048 | 1024 |
| 2048 | 2048 | 1024 | 512 |
| 1024 | 1024 | 512 | 256 |
| 512 | 512 | 256 | 128 |

A map that has no entry in `imageinfos.dat` has no record to cut from, so the step probably doesn't reduce it **[I]**.
The game logs "Missing image infos for texture file ..." when a change of the Texture level meets such a map. Whether
that already holds at the first load is **[open]**. 2070's textures written for Anno 117 and a mod's new files are such
maps.

**Variants.** The game opens `<name>.dds`, and `<name>_0.dds` when that isn't there **[R]**. No code builds `_1` to `_4`.
The only files with those suffixes are 12 test sets (`temp_test_data_textures`), each halving the one before. Nearly
every map ships as `_0` (38,958 of them). The level therefore works through the dropped levels and the budget, not
through a variant.

**What it means for 2070's textures in Anno 117.**

- A 2070 texture is written as BC7 at its own size with the whole chain of levels, where 2070's files often stop early (5
  levels for 256 pixels). A side that isn't a multiple of 4 (2070 has some, such as 300 or 780) can't be cut.
- 2070's maps are small. In a sample of 1,827 of its 5,494 DDS files, 1,785 (98 %) have no side over 1,024 pixels, and 39
  (2 %) are 2,048 or 4,096. In a sample of 1,590 of 117's maps under `data/base/graphics`, about a third have a side of
  2,048 or more. The sampled 2070 files average 0.35 MiB (mostly DXT) against 3.2 MiB for 117's (BC7). As BC7 they would
  be about 0.5 MiB.
- So 2070's textures use a small part of the budget even at Texture 0, where a 1024 map shows as 256. The 117 maps of a
  mixed session decide how full the budget is, and the 2070 ones add little to it **[I]**.

**What it means for the Islands app.** The views drop the same levels: 0, 1 and 2 at Texture 2, 1 and 0
(`quality.TEXTURE_DROP`, `gamemaps.droppable`) **[R]**. Both sides stay a multiple of 4, one level stays, and 4 are
dropped at most. The Viewer keeps its own cap of 1,024 texels a side on top of this for its plain look **[O]**. Its 117
game look drops the same levels as the island view (`gamemaps.levels_dropped`) and has no cap.

Two parts of the game's rule aren't reproduced: the exception of the `_lod4_` maps, and the case of a map without an
entry in `imageinfos.dat`.

Earlier versions of the views capped the side at 512, 1,024 and as stored. Over more than 600 of 117's maps (201 of them
2,048 or more a side), the level rule uploads 119 MiB at Texture 0 where the cap uploaded 130 MiB, 473 MiB at Texture 1 where the
cap uploaded 415 MiB, and the same 1,891 MiB at Texture 2.

**To see in the game** (not seen yet):

- At Texture 2, 1 and 0, the same near building shows its maps at full, half and quarter size.
- After a change of the Texture level with a mod's own textures on screen, `log/` says "Missing image infos" for them or
  doesn't.
- The card's dedicated memory use on a large island differs between the three levels by about the budget table.

This page comes from the game's data files and logs for update 3.0.1. None of it is run in the game.

### What the views can't reproduce

- **Water**: the view draws the game's sea and inland water at one detail, and the level's values aren't known.
- **Anti-aliasing**: the view keeps its own edge smoothing, and the game's levels aren't known.
- **Raytracing**: the view has no ray tracing (the shaders' graphics set without it, `shadercache.view_graphics_set`).
- **Crowds**: the view draws no units.
- **Upscaling and frame generation**: the vendors' libraries are the game's, and the view doesn't load them.

The four areas are kept with their levels. A Custom window shows them with a tip that says the view doesn't draw them.

## The plan, as built

The Toolbox's settings are the game's own: the same presets with the same names, the same areas with the same levels, and
the game's values where the view has the feature.

- **The default** is the player's own settings when 117 is installed: `QualitySetting` and the `Custom` block of
  `engine.ini`, read only (`quality.player_choice`). The Toolbox never writes the file. Without it the views draw at
  Medium.
- **A preset** sets the area levels (`quality.preset_levels`). Ultra High is the game's. A lower preset takes its step in
  the list (Low 0, Medium 1, High 2, Very High 3) up to the area's top **[I]**, until the game's are read.
- **Custom** keeps a level per area and the Toolbox's render scale (`CQualityDialog`). A preset chosen there sets every
  area, and an area set by hand makes the quality Custom, as in the game.
- **The levels become the values the renderers read** (`quality.derive`; the `SQuality` fields keep their names):

| Area | Levels | What the views do | Mark |
|---|---|---|---|
| `Lighting` | 0 to 3 | SSAO, clouds, haze and eye adaptation from 1; SSR from 2 | SSAO and SSR as the graphics sets [I]; the rest [O] |
| `Shadow` | 0 to 4 | cascades 2, 3, 4, 4, 4; the atlas of four cascades 2048, 2048, 2048, 4096, 4096 | [O]: the game's size per level isn't read |
| `Terrain` | 0 to 2 | tessellated from 1; the bake 128, 256, 256 texels a node | [O]: the game tessellates at every level |
| `Texture` | 0 to 2 | 2, 1 and 0 top levels of a map dropped | [R], the game's rule ("How the Texture level works") |
| `Object` | 0 to 4 | `LODBias` and `MinimumObjectSizeInPixels` of that `QualityLevel` record; particles 8,000 to 40,000; cloth 8 to 64 | the record's values [F]; the record by `Object` [I]; the budgets [O] |
| `ViewDistance` | 0 to 4 | `level`: that record's distances (the clusters' start, 1800's `LODDistances`); the objects' draw distance 900, 1600, 3000, 6000 m and none | the distances [F]; the record by `ViewDistance` [I]; the draw distance [O]: the game's `ObjectViewDistance` is for its own camera, which never zooms out over a whole island |
| the render scale | 100 to 50 % | of the view's pixels the scene is drawn at | [O]: 100 % in every preset, as the game keeps its resolution |

**Settings.** `Settings.quality[game]` is missing (the player's settings), a preset's name in the game's spelling, or
`{"preset": "Custom", "levels": {area: level}, "render_scale": ..., "shadows": ...}`. A level that is out of range or not
a number takes Medium's. A settings file of a released Toolbox (0.3) kept `low`, `medium`, `high`, `ultra` and a Custom
record with its `base`. The Toolbox reads them as Low, Medium, High and Ultra High, and the record as its base's levels
with its render scale and shadow switch (`quality.map_released`, one table).

What is left: the levels of Low to Very High, the shadow values per level, which area selects the `QualityLevel` record,
and the water, anti-aliasing and ray tracing in the view.

This is built, but not checked against the game's look.

## What the games define

## The engine settings' quality levels

**117** keeps its graphics options in `engine.ini` (above). The data side is
`data/base/config/engine/enginesettings/default.xml`. Per quality level (`QualityLevel0` .. `4`) it holds `ViewDistance`,
`ObjectViewDistance`, the cluster distances, the cache factors, `MinimumObjectSizeInPixels`, `FadeDistanceMultiplier`,
`LODBias` and `LODDistances`. It also holds the global `LODAreas` and `LODMinDistances`. The vanilla values [F]:

| Level | `ViewDistance` | `ObjectViewDistance` | `MinimumObjectSizeInPixels` | `LODBias` |
|---|---|---|---|---|
| 0 | 450 | 375 | 16 | 0.18 |
| 1 | 500 | 425 | 15 | 0.5 |
| 2 | 550 | 450 | 14 | 1.0 |
| 3 | 650 | 525 | 13 | 1.5 |
| 4 | 750 | 600 | 12 | 2.5 |

`ClusterStartDistance` is 180, 200, 200, 220 and 240 for the levels 0 to 4. `quality.VANILLA` and
`quality.VANILLA_CLUSTER_START` hold these values for a view without the file.

**1800** has the same file (`data/config/engine/enginesettings/default.xml`, and `extended.xml` for the longer view) with
five levels. It has no `LODBias`, because its level of detail goes by `LODDistances`. It adds
`PropFadeDistanceMultiplier`. Its `MinimumObjectSizeInPixels` are 12, 12, 10, 8, 6.

## Where each value applies

`quality.derive` turns the area levels into these values (the plan above says which level gives which). The Toolbox reads
a value of the game's quality level from the install's file where the code has it, and from `quality.VANILLA` otherwise.

| Value | From | Where it applies |
|---|---|---|
| `level` | `ViewDistance` | which `QualityLevel` record's distances apply (the clusters' start, 1800's `LODDistances`) |
| `lod_bias`, `min_pixels` | `Object`'s record | both island looks and the game's shaders (`cull.SLodRules`) |
| `render_scale` | Custom | the island view's scene size (`Renderer.render`) |
| `shadow_size` | `Shadow` | the game frame's atlas of four cascades (`CGameFrame.m_shadow_size`), the view's own map at half of it |
| `shadows` | Custom (a settings record) | the shadows turned off |
| `shadow_cascades` | `Shadow` | the sun's cascades the game frame draws casters into and the shading reads (`cUsedShadowPartitions`, `CGameFrame.set_quality`; see the note below) |
| `view_distance` | `ViewDistance` | objects farther from the eye not drawn (`SLodRules.far`) |
| `dropped_levels` | `Texture` | the game's shaders upload a map without its top levels (`gamemaps.smaller`); the view's own maps are halved as often (`desktopuploads.shrink`) |
| `tessellation`, `bake_size` | `Terrain` | the near terrain from the height pages (`desktopgame`); the game's bake of a node, texels a side (`terrainbake.CBake(size=)`, created with the frame); the view's own fallback bake stays at `terraindraw.SLICE_SIZE` |
| clouds, haze, SSAO, SSR, eye adaptation | `Lighting` | switches for phases 6 to 8 and the Viewer's 117 frame; the island view draws none of them yet |
| post | always on | the post chain (View > Rendering can turn it off) |
| `particles`, `cloth` | `Object` | the particle quads a frame draws, nearest first (`particledraw`); the Viewer's cloth (not read yet) |

`cUsedShadowPartitions` is a constant of the shaders, not a compile switch. The cascades are still fitted as four, and the
shadow ends where the last used cascade ends.

The shaders' `SHADOW_MAP_CASCADE_COUNT` (4, compiled in) stays. The count the quality sets is the run-time
`cUsedShadowPartitions`, which the engine's own quality sets too (`cbShadow`). The Toolbox leaves out the casters smaller
than a texel of a cascade [O].

The engine's own test (`model_culler.fx`, `isSmall`) compares the caster's light-space box with `cShadowCullSize` "pixels"
(`areaLS * cShadowMapSize.x * cShadowMapSize.y / 4`). For a round caster, that equals the Toolbox's test with a cull size
of 4 **[O]**. The engine's value isn't in a file.

**Changing the quality.** The level of detail, the draw distance, the render scale, the shadow cascades and the particle
budget apply from the next frame. The Toolbox creates the shadow map, the maps' level, the tessellation and the bake size
with the game frame. A change of one of them (`quality.remakes`) makes the look "The game's own shaders" anew. Its parts
compile again from the shader cache and read their maps again. That takes seconds on a small island and a minute or two
on a continental one. A lower `dropped_levels` in the view's own look takes effect for the maps uploaded after it. The
pixels of the maps already uploaded were let go.

## What 1800's path needs (the viewer's forward pass)

1800's path needs the following in `render/forwardpass.py`. The end of this section says how much of it is built.
`../apps/viewer.md` "Rendering quality" describes the Viewer's menu.

1. `q = quality.resolve("anno1800", settings.quality.get("anno1800"), text)` with `text` the install's
   `data/config/engine/enginesettings/default.xml` (read once in the background); `q.preset` for the menu.
2. The level of detail. 1800 selects by `LODDistances` per quality level, not by screen size. Take
   `quality.game_levels(text)[q.level]["LODDistances"]`. The table is left out of `game_levels`' plain values, so read it
   beside. Drop instances past `q.view_distance`, and leave out those smaller than `q.min_pixels` on screen.
3. Use `q.render_scale` on the forward frame's size, `q.shadow_size` for its shadow map, `q.dropped_levels` for the maps
   it uploads (`gamemaps.smaller` works on any `DdsFile`), `q.post` / `q.ssao` for its post chain, and `q.particles` and
   `q.cloth` as the budgets of its particles and cloth.
4. Add a View > Rendering quality menu in the Viewer that writes `settings.quality[game]` as the Islands app's does
   (`workbench.set_quality`).

**Built in the Viewer:**

- item 4 (View > Rendering > Rendering quality, `modelkit/widgets/renderingmenu`);
- the effect switches (`clouds`, `haze`, `post`, `eye_adaptation`, `shadows`) for 117's frame and 1800's path
  (`nativelook.with_quality`);
- for 1800: `render_scale` (`forwardpass.drawn_size`), `shadow_size` and `shadow_cascades` (the cascades' map and the count
  read, `forwardpass.shadow_quality`, `shadowforward.cascades(size=, used=)`);
- for 117's own shaders in the Viewer: `render_scale`, `shadow_size` and `shadow_cascades` (`gamepass`:
  `forwardpass.drawn_size`, `CGameFrame.set_quality`);
- `dropped_levels` for every map the Viewer loads, in any look, under its own 1024 (`CModelFiles.texture`).

**Left:**

- items 1 and 2 (the game's level values and `LODDistances`): a viewer draws one model, so there is nothing to cut;
- the particle and cloth budgets (one model's effects and cloths);
- `ssao` (1800's path draws none).

## Measured

Low against Ultra was measured on Egypt's quadrant and `roman_island_medium_03`, with the look "The game's own shaders" on
Direct3D 12. The presets were the Toolbox's own then, with a render scale of 0.6 at Low and 0.8 at Medium. The game's presets keep
the full resolution, so that table isn't measured with them yet.

Tests: `tests/render/test_quality.py` covers these cases:

- the presets' area levels, with a file's levels and without;
- the older games;
- Custom kept, and a hand-edited record;
- a released settings file's names;
- the player's engine.ini followed, and a file that holds no setting;
- the draw distance, and what makes a frame anew;
- a map's coarser level and the view's halved maps;
- installed games: 117's and 1800's files give five levels each.

`tests/suite/widgets/test_qualitydialog.py` covers the menu's entries, a preset setting every area, an area set by hand making it
Custom, the render scale and the game's entry.

See also: [Islands app: the 3D view and the minimap](../apps/island-editor-view.md), [The asset viewer: a user's guide](../apps/viewer.md).
