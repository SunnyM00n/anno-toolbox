# Island editor

A scripted island build cannot get every island right: a waterfall can float, or a cliff can stand in a river.
The editor lets you see an island in the same way the game draws it, and fix it by hand.
It also lets people build their own islands from scratch.
It is a PC application, with PySide6 for the window and moderngl for the 3D view.
It opens the islands of every locally installed Anno.
For Anno 117 these are the converted 2070 islands and 117's own.
For Anno 2070 itself they are 2070's islands, and for Anno 1800 itself they are 1800's.
The islands of 1404, 1701 and 2205 can be looked at and annotated.

The hand edits are a file of their own per island.
The island build applies them on top of every build, so the island build and a hand fix never overwrite each other.

The code is in `src/annotoolbox/editor/` (the island, the edit document, the modes), `editor/desktop/` (the
window) and `othergames/` (the other games' installs and islands).
The overview is the layout table of the repository's README.

## The parts

This file keeps the status, how to run the editor, the layout, the islands and modes, and the history.
The rest is in the parts:

| Document | What |
|---|---|
| [`island-editor-view.md`](island-editor-view.md) | The 3D view, particle effects, GPU load, the rendering rules followed, the minimap |
| [`island-editor-tools.md`](island-editor-tools.md) | The tools, the checks, the edit file, the road pieces |

## Full spec

The spec and its status table are in [Island editor: the full spec and its status](island-editor-spec.md).

## Running it

```bash
pip install -e ".[gui]"              # PySide6, moderngl, numpy, scipy, Pillow
anno-toolbox              # the window; File > Settings the first time
anno-toolbox data/anno2070/islands/pool/a2070_n_l03/a2070_n_l03.a7m --mod out/anno2070-islandtest
anno-toolbox --games anno1800     # the editor for 1800 only
```

The island editor is also the first app of the tool suite's window.
You start that window with the `studio` command, or with `--app islands` on the program's own command line.
It shows the editor beside the asset editor behind an app switcher, on the same settings.
The editor's docks and its edits are the same on every start: the program always opens the suite's window.
The program's own command line also takes an island, with `--mod`, `--edits` and `--games` as `desktop` does:
`python -m annotoolbox data/.../name.a7m --mod <folder>` opens the suite's window on the Islands app with that island.

**The settings** are the Anno 117 and 2070 installs, the other games' folders, 117's mods folder, 1800's mods folder,
the 2205 folder to patch, the workspace and the theme.
The editor's settings page also holds what a new island starts with: Snap places, Snap turns, Snap onto the ground and
Brush falloff (`snap_places`, `snap_turns`, `snap_onto_ground`, `brush_falloff` in the file).
The editor finds the games on its own, in the Ubisoft launcher's and Steam's registry entries and in the usual folders.
Anno 2205 is told from 2070 by `Anno5.exe`.
1800's mods folder is not guessed: "Build & install" for 1800 copies only where the setting says.
The settings are kept in `%LOCALAPPDATA%/anno-toolbox/editor-app.json`.
That file also holds the window's last size, place and dock layout (`layout`, written when the window closes;
Layout > Reset layout forgets it).

**The theme** is System (the default: light or dark as Windows says, switching live when Windows does), Light or Dark.
Both palettes keep 1800's tool look with the orange accent (`suite/theme`).
The theme is the application's palette as well as the window's, so a dialog or a widget made later starts from it.
Text stands against its background at 4.5 : 1 or more in both palettes.
This holds for labels, buttons, fields, rows (the alternate ones too), headers, tabs, rich-text boxes, forms in scroll
areas and the status bar, in every app.
The colours are tool choices [I]: the light palette's accent as a text colour (`accent_text`), its status bar colours
per mode and the overlay labels' backing are darker than the first choice for that contrast.
The 3D view's own colours follow the theme live (see below).

Note: measured on offscreen grabs of every app in both palettes; not seen
on a real screen.

**The workspace** (default `%LOCALAPPDATA%/anno-toolbox/workspace`) is where everything the editor writes goes:

- `anno2070-islands/`: the mod of the built islands
- `anno117-islands/`: Anno 117 editing
- `anno1800-islands/`: Anno 1800 editing
- `anno2070-patch/`: Anno 2070 editing
- `island-edits/`: the edit files
- `editor-cache/`: meshes and textures made drawable, named by what they are drawn from
- `road-sheets/`

The games' own files are never changed, with one exception: "Build & install into 2070" replaces 2070's `patch9.rda`.
The original is kept in the workspace, and "Restore the game's own" puts it back.

In the suite's window a **project** can be open (Project, under the app switcher).
The edit files are then that folder's `island-edits/`.
The project's one build takes the islands of its game (117 or 1800) together with the other apps' work into one mod.
With no project open, the workspace is the project.

With an island on the command line (a game path, in `--mod` or the game) the editor opens that one at once.
`python scripts/build_app.py` packages the application with PyInstaller (folder mode, texconv beside it) for a
machine without Python.

**The editor for 1800 only** is the same application restricted to Anno 1800 (`App(games=("anno1800",))`,
`--games anno1800`).
Its settings ask for the 1800 install, 1800's mods folder and the workspace only, and the lists are 1800's.
It has no tab for building across games, no 117 / 2070 / 1404 / 1701 / 2205, no Rendering looks (117's and 2070's rules),
and no road piece editor, slot check or fall check (the Tools menu holds only Check rules).
The ribbon keeps the tools that the 1800 islands offer:

- Home: undo, save, build, select, focus, go to
- Object: place, spray, transform, delete, duplicate, hide foliage
- Terrain: the height brushes and Relief, paint, surf, the Material Gallery
- Grid: the active map, Check rules
- Path: rivers and lakes, their points

It shares the settings file and the workspace with the full editor, so the 1800 edit files are the same.

The tests (`tests/editor/desktop/test_desktop.py`, `test_editsession.py`, `test_editorapp.py`) run offscreen on a synthetic island.
The renderer's test skips without an OpenGL 3.3 driver.
`tests/render/test_rhi.py` draws the island view on Direct3D 12 and skips without it.
Only the game can confirm an edit.

### The renderer

The 3D view draws with one of two devices, with the same pictures on both.

- The first is Qt's QRhi on Direct3D 12, Direct3D 11, Vulkan or QRhi's own OpenGL.
  Direct3D 12 is the default where the machine has it: 117's islands open in the game's look there.
- The second is OpenGL through moderngl, the default elsewhere.

The choice is the suite's `renderer` setting (the viewer's View > Renderer sets it) or the environment variable
`ANNO_RENDERER` (`gl`, `d3d12`, `d3d11`, `vulkan`, `opengl`), read when the window opens.
A window composes with one graphics API, so in the suite's window the viewer follows the island view's API.

A click picks from the id picture on both devices.
On QRhi the id picture is drawn in a frame of its own, and its pixel is read back when that frame is done.
Everything else is the same renderer: looks, the game's terrain, ground and water, models, effects, overlays and the
tools.
The setting **Hardware acceleration** (the viewer's View > Rendering; on by default) is read when the window makes its
device.
When it is off, QRhi draws on a software adapter (WARP).

On Direct3D, an island of 117, 1800 or 2205 is drawn by its game's own shaders.
This is Rendering > The game's own shaders, on by default there.
The view's own look is the fallback.
It is drawn while those shaders compile on a first start and where they fail, and it is the only look on OpenGL
([Looks](island-editor-view.md#looks)).

## Layout

The editor is one workbench window (`workbench.CMainWindow`).
It has a dark or light theme with an orange accent (`suite/theme`; the Fusion style, which obeys the palette).
From top to bottom, then the docks:

- **Menu bar**:
  - File: Save, Build & install, Open island from a mod, Settings (the one settings window), Reload islands, Close island,
    Quit.
  - Edit: Undo, Redo, Delete, Duplicate, De-Select, Copy, Paste, Select the same model, Snap places, Snap turns, Snap
    onto the ground, Brush falloff, Selection to a layer and Layers
    ([Several objects, snapping, layers](island-editor-tools.md#several-objects-snapping-layers)), and Island properties
    ([Island settings](island-editor-tools.md#island-settings)).
  - Rendering: Shadows, Particles, Freeze particles, Game terrain, The game's own shaders, 2070 look, Underwater look,
    Caustics, Rendering quality.
  - Tools: Road pieces, Check rules, Check slots, Check falls.
  - Layout: every dock on or off, and Reset layout (every dock back where it started, the remembered layout forgotten).
  - Help: Controls.
- **Ribbon** (`desktopribbon`): large icon buttons in labelled groups, with the icons drawn as vectors in `suite/icons`.
  A button is greyed when its island, mode or selection does not allow it.

  | Tab | Groups: buttons |
  |---|---|
  | Home | Edit: Undo, Redo · File: Save, Build & install, "Saved" (117 island: replaces the original / as a new island) · Selection: Select, De-Select, Focus · Camera: go to `x z [distance] [turn]` · Layers: Objects, Markers, Effects, Grass, Forest, Water, Wave foam (117's game look; what the view draws, each on or off; follows the view's state) · Performance: Shadows, Water motion, Water reflections, Sky haze, Clouds, Clouds over frames, Cloud shadow cache, Ambient occlusion, Still frame, Idle rate, Models in background ([Performance switches](#performance-switches)) |
  | Object | Place: Place, Object Groups (raises the library) · Transform: Move, Turn, Tilt, Scale · Edit: Delete, Duplicate · Object Spray: Plant forest, Clear forest, Spray model (O), Radius, Spacing · Visibility: Hide foliage, Show hidden |
  | Terrain | Height: Raise, Lower, Flatten, Smooth · Relief: Noise, Terrace, Ramp, Spike removal · Ground: Paint, Material Gallery (raises it) · Surf: Waves, Calm (U) · Brush: Radius, Strength |
  | Grid | Active map: Draw cells, Erase cells (G), Radius · Checks: Check rules (every island: `islandrules`), Check slots, Check falls |
  | Path | Rivers: Rivers & lakes (and the coast lines of a 2070-format island), Delete point, Insert point · Path blockers: Block, Free, Radius (2070, 1404) · Roads: Road pieces |

  The tool buttons are one exclusive set and follow the view's tool (also when the keys S H P L T A B change it).
  Radius and Strength are the one brush of the height, paint and forest tools, on whichever tab shows them.
  The ribbon is plain data (`desktopribbon.TABS`): a new tool is one item there and one handler in `workbench`.
- **View tabs** under the ribbon:
  - Viewport: the 3D view.
  - Checks: the slot and fall results; a click flies there.
  - History: every change; a click goes back or forward to it.
  - Log: the build and build jobs, and what an island's reader had to leave out; a job switches to it.
- **Left dock Islands** (`desktopislands`): one tab per game, newest first - 117, 1800, 2205, 2070, 1404, 1701 ([Islands and modes](#islands-and-modes)).
- **The 3D view** sits in the middle.
  It shows the frame rate top left (frames per second while drawing; the view draws on demand).
  It shows the cursor's tile and the ground height bottom left.
- **Right docks**:
  - Material Gallery (the ground materials grouped by the game they come from, each group in its draw order), tabbed with
    Object Groups (the model library: 2070, 117 and 117 editor-only, searched).
  - Properties: the selection's place, turn, tilts and scale, a river point's width and a lake's level, typed in.
    In the suite's window, **Show the asset** and **View the model** open the selected object in the asset editor and
    the viewer.
  - On the island: the objects by category and model, with counts.
    A click flies there, and a right click hides.
    It is tabbed with the Minimap ([Minimap](island-editor-view.md#minimap)).
- **Status bar**: the island and its look, Camera (Orbit or Free fly), FOV (20-90 degrees) and Speed (a multiplier of
  panning and zooming).
  The mode is on the right, with the bar's colour as 1800 does:
  - purple in Object Mode (select, place, forest, spray)
  - red-orange in Terrain Mode (height, paint, surf)
  - blue in Path Mode (rivers, lakes, coast lines, path blockers, the active map)
  - grey in View only and with no island

An island loads into this one window, one at a time.
Loading another asks to save unsaved edits first, and "Edit" on the island that is already open only shows it.
The view is created with the window and kept (`CIslandView3D.load` / `unload`).
An OpenGL widget that is added to an already shown window makes Qt recreate the window, which looks like the
application starting again.
Undo and Redo go up to 200 steps (Ctrl+Z, Ctrl+Y or Ctrl+Shift+Z).
Save (Ctrl+S) writes the edit file (`editsession`, the `islandedits` format below).
Build & install builds the open island from its saved edits.

**Opening an island.** The window's thread only builds panels and draws, and everything that waits stays off it.

- The island's files and its edit session are read in a worker (`CMainWindow._load`, `desktopeditor.open_session`).
  The worker also reads the view's modules and the Slots list's asset files, which the window's thread would otherwise
  read when the panels are made.
- The ground materials and the model list are read in a second worker.
- The models and textures are read by the renderer's own threads.
  Two threads read the models: they decode in Python, and more of them only take the window's thread's turns at the
  interpreter lock.

The status bar says what happens (`desktopprogress`).
It first says that it is reading the terrain and the objects, and then that it is making the panels.
It then says what still loads (the materials and model list, and the number of models and textures left), with a busy
bar beside it, until nothing does.

A frame of the 3D view spends at most 30 ms on uploads of the scene (`FRAME_BUDGET`: the instances and meshes of the
models).
It spends at most 25 ms on parts new on the device.
These are `nativepass.MAKE_BUDGET` (a part's resources, a decal's, the sea's) and `desktopgameobjects.MAKE_BUDGET` (the
game's part objects).
A model appears a frame later, and what is left over follows in the next frames while the view keeps ticking.
The decals are laid in 25 ms slices (`CDecalLayer.update`).
The sea's coast distance is made in a worker (`gamesea.coast_for`).
A stall report found the problem: it recorded the window's thread's stack whenever the thread stood still for over
200 ms .

**Closing the window.** When you close the window while a build, an install, a port or a restore runs, or while an
island is read, the window waits for that work first.
The status line says what it waits for, the window takes no input meanwhile, and the island that was being read is not
opened.
Nothing is cut off mid-write (`desktopjobs.finish_work`).
The island's own background reads (materials, model list, minimap) get half a second, then end with the program.
So a window closed while a large island still loads closes at once.

When a job runs, the window asks first: **Stop the build**, **Wait** (the default, Enter) or **Cancel** (Esc, the window
stays).
Stop ends the job at its next log line (`editorapp.CJob.stop`, state "stopped"), as a failure of that step would.
What the step was writing is swapped in whole or not at all.
The steps that must run whole report through `Job.note` and are never cut short:
a mod copied into the mods folder with its announcement to the game, an archive install into a game, and a restore.
An island being read is waited for without a question.

**Reload islands** (File) reads every game's lists off the window's thread.
The panel keeps its lists until the new ones are read, and the status line says that they are being read.

**Input.** Keys act while the view has the keyboard.
The status bar's Camera box switches between Orbit and Free fly.
In Free fly the left button looks round the camera's own eye, the wheel flies, the arrow keys slide, and Page Up and Down
lift.

- The left button orbits in every tool.
  A click selects, places or picks a river point, and Shift+click adds to the selection or takes out of it.
- The middle button pans (the right one too in Select).
  The brushes paint with the right button.
- The wheel zooms towards the cursor, and the arrow keys pan.
- S H P L T A B O G U pick the tools.
  W E R pick the gizmo (E again: turn or tilt about the model's own axes).
  Del, Ctrl+D, F and Esc work as usual, and `[` `]` turn the model to place.

The gizmo moves along an axis or over the ground, turns about the vertical or tilts, and scales (a prop per axis).
A drag is one change.
A tree is picked through a sphere round its crown, because banner leaves are points that the shader spreads, which a ray
passes through.
The pivot keeps 4 m from the camera.
Zooming on at that distance carries it forward, and closer than 30 m panning speeds up with the closeness.

**Not there, compared with 1800's editor** (there is no function behind them, so there is no button; each would need new
work):

- Chroma Wheel (no ground colour painting; a prop's tint is set in Properties)
- Regions with Stamps (no regions, fertility areas or stamps in the edit file), and the Region ribbon tab
- Terrain's Chunk Tessellation
- Grid's build grid, build blockers and slot placing as tools (the editor only checks slots; blockers are placed as editor-only
  objects from Object Groups)
- the Mudbox tab
- Camera Sequence, Masks, Object Grid, Ambient and Material Library as view tabs, and the Pen menu

Spike Removal (Terrain > Relief), the Object Brush (Object > Spray model) and a camera mode box (Orbit, Free fly) are
there.

### Performance switches

The ribbon's Performance tab speeds up the 3D view while you edit.
Each switch but Cloud shadow cache is on by default, which is the look as before.
Turning one off makes the view skip that work, and the picture stays usable.
The choice is kept per user (`Settings.view_switches`) and applies to every island.
The Island editor page of the settings window (File > Settings; it opens on that page while the island editor is in front) shows the same switches, beside the start values of a new island.
The same window holds the 3D views' device (Rendering page); a change applies to views opened from then on, and the
island editor reads it when it starts.
A switch that has nothing to skip on the open island is greyed, and an application restricted to some games leaves
out the switches of the others.

- **Shadows:** no shadow map is made (every game; the Rendering menu's Shadows is the same switch).
- **Water motion:** the water stands still. The waves are not stepped, and the view stops redrawing while idle (every game).
- **Water reflections:** the sea does not draw the scene a second time as a mirror (Anno 2070, 1404 and 1701).
- **Sky haze:** the game look's visible sky and haze passes are left out, with the clouds on them (Anno 117).
- **Clouds:** the cloud pass is left out (Anno 117).
- **Clouds over frames:** the clouds and the fog are built up over frames as the game does: each frame computes a
  quarter of their pixels (Anno 117). Off, every pixel is computed in every frame.
- **Cloud shadow cache:** the clouds' self-shadow cache is kept between frames as the game does (Anno 117). This switch
  is off by default: kept, the clouds' lit parts come out brighter than the view's until the game's own blend is
  known.
- **Ambient occlusion:** the occlusion pass is left out (Anno 1800 and 2205).
- **Still frame:** with it on, the game look keeps its lit scene while camera, sun and island stand still and draws only the water, sky and post chain over it. Off: every pass is drawn every frame (Anno 117).
- **Idle rate:** with it on, moving water and clouds redraw 5 times a second instead of 15 after 3 seconds without input, and the first input brings the full rate back (every game).
- **Models in background:** with it on, a model's pipelines are made on background threads as the game makes them, and a model seen for the first time appears once they are in. Off: they are made in the frame that first draws the model, which then takes longer (Anno 117).
- **View in its own window** (in the settings window only, on by default; one setting for the island view and the viewer's 3D view): with it on, the view draws in a window of its own, and the next frame is prepared while the graphics card still draws the last one. Off: each frame waits for the graphics card, as before. It takes effect when the island editor opens next (Direct3D 12).

The view has no moving sun or time of day, so there is no switch for one.
What each switch skips, and the looks it applies to, is in [island-editor-view.md](island-editor-view.md#performance-switches).

## Islands and modes

The islands and modes are described in [Island editor: islands and modes](island-editor-modes.md).

## Language

The island editor's windows are in English or German.
Choose the language in the settings (General page, "Language"); it applies the next time the app starts.
Game data (asset and file names, the games' own texts) is shown as the game has it.
See [the suite's guide](../start/suite.md#language).

Next: [Island editor: the 3D view and the minimap](island-editor-view.md). See also: [Island editor: the tools, the checks and the edit file](island-editor-tools.md), [Island editor: the full spec and its status](island-editor-spec.md), [Island editor: islands and modes](island-editor-modes.md), [The map editor: a user's guide and the files behind it](map-editor.md).
