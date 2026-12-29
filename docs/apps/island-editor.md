# Islands app

The **Islands** app shows you an island the way the game draws it, and lets you fix it by hand. A scripted island build
can't get every island right: a waterfall can float, or a cliff can stand in a river. You can also build your own
islands from scratch. It's a PC application, with PySide6 for the window and moderngl for the 3D view.

It opens the islands of every Anno installed on your computer. For Anno 117 these are 117's own islands and
the ones built from 2070's islands. For Anno 2070 itself they are 2070's islands, and for Anno 1800 itself they are 1800's. You can look at and
annotate the islands of 1404, 1701 and 2205.

Your hand edits go into a separate file for each island. The island build applies them on top of every build, so the
island build and a hand fix never overwrite each other.

The code is in `src/annotoolbox/islandkit/` (the island, the edit document, the draw, each game's island formats, the
other games' islands), `editor/` (the tools and modes over it) and `editor/desktop/` (the window). The layout table in
the repository's README gives the overview.

## The parts

This page covers how to run the app, the layout, and the islands and modes. The rest is in the other pages:

| Document | What |
|---|---|
| [`island-editor-view.md`](island-editor-view.md) | The 3D view, particle effects, GPU load, the rendering rules followed, the minimap |
| [`island-editor-tools.md`](island-editor-tools.md) | The tools, the checks, the edit file, the road pieces |

## Full spec

[Islands app: the full spec and its status](island-editor-spec.md) holds the spec and its status table.

## Run the app

```bash
pip install -e ".[gui]"              # PySide6, moderngl, numpy, scipy, Pillow
anno-toolbox              # the window; File > Settings the first time
anno-toolbox data/anno2070/islands/pool/a2070_n_l03/a2070_n_l03.a7m --mod out/anno2070-islandtest
anno-toolbox --games anno1800     # the editor for 1800 only
```

The Islands app is the first app of the Anno Toolbox's window. Start that window with the `studio` command, or with
`--app islands` on the program's own command line. It shows the Islands app beside the Assets app behind an app
switcher, on the same settings. The docks and your edits are the same on every start, because the program always opens
the Toolbox's window. The program's own command line also takes an island, with `--mod`, `--edits` and `--games` as
`desktop` does: `python -m annotoolbox data/.../name.a7m --mod <folder>` opens the Toolbox's window on the Islands app
with that island.

**The settings** are the Anno 117 and 2070 installations, the other games' folders, 117's mods folder, 1800's mods
folder, the 2205 folder to patch, the workspace and the theme. The Islands app's settings page also holds what a new
island starts with: Snap places, Snap turns, Snap onto the ground and Brush falloff (`snap_places`, `snap_turns`,
`snap_onto_ground`, `brush_falloff` in the file). The editor finds the games on its own, in the Ubisoft launcher's and
Steam's registry entries and in the usual folders. It tells Anno 2205 from 2070 by `Anno5.exe`. It doesn't guess 1800's
mods folder: "Build & install" for 1800 copies only where the setting says. The settings are kept in
`%LOCALAPPDATA%/anno-toolbox/editor-app.json`. That file also holds the window's last size, position and dock layout
(`layout`, written when the window closes; Layout > Reset layout forgets it).

**The theme** is System (the default: light or dark as Windows says, switching live when Windows does), Light or Dark.
Both palettes keep 1800's tool look with the orange accent (`suite/look/theme`). The theme is the application's palette as
well as the window's, so a dialog or a widget created later starts from it. Text stands against its background at
4.5 : 1 or more in both palettes. This holds for labels, buttons, fields, rows (the alternate ones too), headers, tabs,
rich-text boxes, forms in scroll areas and the status bar, in every app. The colours are the project's own choices [I]. To reach
that contrast, the light palette's accent became a text colour (`accent_text`), its status bar colours for each mode
and the overlay labels' backing got darker than at first. The 3D view's own colours follow the theme live (see
below).

This was measured on offscreen grabs of every app in both palettes. It hasn't been seen on a real screen yet.

**The workspace** (default `%LOCALAPPDATA%/anno-toolbox/workspace`) is where everything the editor writes goes:

- `anno2070-islands/`: the mod of the built islands
- `anno117-islands/`: Anno 117 editing
- `anno1800-islands/`: Anno 1800 editing
- `anno2070-patch/`: Anno 2070 editing
- `island-edits/`: the edit files
- `editor-cache/`: meshes and textures made drawable, named after what they are drawn from
- `road-sheets/`

The editor never changes the games' own files, with one exception: "Build & install into 2070" replaces 2070's
`patch9.rda`. The workspace keeps the original, and "Restore the game's own" puts it back.

In the Toolbox's window you can open a **project** (Project, under the app switcher). The edit files are then that
folder's `island-edits/`. The project's one build takes the islands of its game (117 or 1800) together with the other
apps' work into one mod. With no project open, the workspace is the project.

If you give an island on the command line (a game path, in `--mod` or the game), the editor opens it at once.
`python scripts/build_app.py` packages the application with PyInstaller (folder mode, texconv beside it) for a machine
without Python.

**The editor for 1800 only** is the same application restricted to Anno 1800 (`App(games=("anno1800",))`,
`--games anno1800`). Its settings ask only for the 1800 installation, 1800's mods folder and the workspace, and the
lists are 1800's. It has no tab for building across games, no 117 / 2070 / 1404 / 1701 / 2205, no looks under View > Rendering (117's
and 2070's rules), and no road piece editor, slot check or fall check (the Tools menu holds only Check rules). The
palette keeps the tools that the 1800 islands offer: Select, Place, Height, Paint, Spray model, Rivers and lakes,
Active map and Surf, each with its options.

It shares the settings file and the workspace with the full editor, so the 1800 edit files are the same.

The tests (`tests/editor/desktop/test_desktop.py`, `test_editsession.py`, `test_editorapp.py`) run offscreen on a
synthetic island. The renderer's test skips without an OpenGL 3.3 driver, and `tests/render/test_rhi.py` draws the
island view on Direct3D 12 and skips without it. Only the game can confirm an edit.

### The renderer

The 3D view draws with one of two devices, with the same pictures on both.

- The first is Qt's QRhi on Direct3D 12, Direct3D 11, Vulkan or QRhi's own OpenGL. Direct3D 12 is the default where the
  machine has it: 117's islands open in the game's look there.
- The second is OpenGL through moderngl, the default elsewhere.

You choose the device with the Toolbox's `renderer` setting (File > Settings > Rendering sets it) or the environment
variable `ANNO_RENDERER` (`gl`, `d3d12`, `d3d11`, `vulkan`, `opengl`). The window reads it when it opens. A window
composes with one graphics API, so in the Toolbox's window the Viewer follows the island view's API.

A click selects from the ID picture on both devices. On QRhi the ID picture is drawn in a frame of its own, and the
view reads its pixel back when that frame is done. Everything else is the same renderer: looks, the game's terrain,
ground and water, models, effects, overlays and the tools. The setting **Hardware acceleration** (the Viewer's
View > Rendering; on by default) is read when the window creates its device. When it's off, QRhi draws on a software
adapter (WARP).

On Direct3D, an island of 117, 1800 or 2205 is drawn by its game's own shaders. This is View > Rendering > The game's own
shaders, on by default there. The view's own look is the fallback. The view draws it while those shaders compile on a
first start and where they fail, and it's the only look on OpenGL ([Looks](island-editor-view.md#looks)).

## Find your way around the window

The editor is one workbench window (`workbench.CMainWindow`). It has a dark or light theme with an orange accent
(`suite/look/theme`; the Fusion style, which obeys the palette). From top to bottom, then the docks:

- **Menu bar**:
  - File: Save, Build & install, Save 117 island as, Open island from a mod, Settings (the one settings window), Reload islands, Close
    island, Quit.
  - Edit: Undo, Redo, Delete, Duplicate, Deselect, Copy, Paste, Select the same model, Snap places, Snap turns, Snap
    onto the ground, Brush falloff, Selection to a layer and Layers
    ([Several objects, snapping and layers](island-editor-tools.md#several-objects-snapping-and-layers)), and Island properties
    ([Island settings](island-editor-tools.md#island-settings)).
  - View: Rendering (Shadows, Particles, Freeze particles, Game terrain, The game's own shaders, 2070 look, Underwater
    look, Caustics, Rendering quality, Performance), Layers, Hide foliage, Show hidden, Focus.
  - Tools: Road pieces, Check rules, Check slots, Check falls.
  - Layout: every dock on or off, and Reset layout (every dock back where it started, the remembered layout forgotten).
  - Help: Keyboard and mouse (F1), a page with every tool key, camera control and shortcut.
- **Command bar** (the Toolbox's, under the menu bar): Save, Undo, Redo and Build & install, by their keys (Ctrl+S,
  Ctrl+Z, Ctrl+Y, Ctrl+Shift+B). Each command is there once.
- **Tool options** (the bar under the command bar): the settings of the tool you've selected. It starts with the tool's
  name and shows only what that tool uses.

  | Tool (key) | Options |
  |---|---|
  | Select (S) | Move, Turn, Tilt, Scale · Delete, Duplicate, Focus, Deselect |
  | Place (A) | Object groups (raises the model library) |
  | Height (H) | Raise, Lower, Flatten, Smooth, Noise, Terrace, Ramp, Spike removal · Radius, Strength |
  | Paint (P) | Material gallery (raises it) · Radius, Strength |
  | Forest (T) | Plant forest, Clear forest · Radius, Strength |
  | Spray model (O) | Radius, Strength, Spacing |
  | Rivers and lakes (L) | Delete point, Insert point |
  | Path blockers (B) | Block path, Free path · Radius, Strength |
  | Active map (G) | Draw cells, Erase cells, Lay ford, Erase ford, Add area, Remove area, Paint area ID (and its ID), Add herds, Remove herds, Paint zone (and its zone), Tint (and its tint) · Radius, Strength |
  | Surf (U) | Waves, Calm · Radius, Strength |

  A button is greyed out when its island, mode or selection doesn't allow it. Radius and Strength are the one brush of
  all the brush tools: change one in a tool's row and it changes in the others. A row that's wider than the window
  keeps the rest behind the » at its end.
- **Tool palette** (the column at the left edge of the 3D view): one button per tool, in the order Select, Place,
  Height, Paint, Forest, Spray model, Rivers and lakes, Path blockers, Active map, Surf. The tooltip shows the key
  that selects the tool while the 3D view has the focus (S H P L T B A O G U). The palette follows the keys and the
  tool you select elsewhere. A game's islands leave out the tools they don't offer.
- **Viewport bar** (under the 3D view): Camera (Orbit or Free fly), FOV (20-90 degrees), Speed (a multiplier for
  panning and zooming), Go to (`x z [distance] [turn]`) and **Show**, the menu of what the view draws (the layers, Hide
  foliage, Show hidden).

  **Where the ribbon's commands went.** Each one has a home:

  | Was on the ribbon | Now |
  |---|---|
  | Undo, Redo, Save, Build & install | Edit and File menus, and the command bar |
  | "Saved" (replaces the original / as a new island) | File > Save 117 island as |
  | Select, Place, Paint, Spray model, Rivers and lakes | the palette |
  | Raise, Lower, Flatten, Smooth, Noise, Terrace, Ramp, Spike removal | Height's options |
  | Plant forest, Clear forest | Forest's options |
  | Block path, Free path | Path blockers' options |
  | Draw and Erase cells, the ford, the area, the herds, the zone and the tint buttons and their choices | Active map's options |
  | Waves, Calm | Surf's options |
  | Move, Turn, Tilt, Scale, Delete, Duplicate, Focus, Deselect | Select's options (Delete, Duplicate and Deselect are in the Edit menu too, Focus in the View menu) |
  | Object groups, Material gallery | Place's and Paint's options (and the Layout menu's docks) |
  | Delete point, Insert point | Rivers and lakes' options |
  | Radius, Strength, Spacing | the options of the tools that use them |
  | Go to | the viewport bar |
  | Layers: Objects, Markers, Effects, Grass, Forest, Water, Wave foam | View > Layers, and the viewport bar's Show |
  | Hide foliage, Show hidden | View menu, and the viewport bar's Show |
  | Check rules, Check slots, Check falls, Road pieces | Tools menu |
  | Performance: Shadows | View > Rendering > Shadows |
  | Performance: the other switches | View > Rendering > Performance |

  The palette is one exclusive set and follows the view's tool, also when the keys change it.
- **View tabs** under the tool options:
  - Viewport: the 3D view.
  - Checks: the slot and fall results. A click flies there.
  - History: every change. A click goes back or forward to it.
  - Log: the build and build jobs, and what an island's reader had to leave out. A job switches to it.
- **Left dock Islands** (`desktopislands`): one tab per game, newest first: 117, 1800, 2205, 2070, 1404, 1701
  ([Islands and modes](#islands-and-modes)).
- **The 3D view** sits in the middle. It shows the frame rate top left (frames per second while drawing; the view draws
  on demand). It shows the cursor's tile and the ground height bottom left.
- **Right docks**:
  - Material gallery (the ground materials grouped by the game they come from, each group in its draw order), tabbed
    with Object groups (the model library: 2070, 117 and 117 editor-only, searched).
  - Properties: the selection's position, turn, tilts and scale, a river point's width and a lake's level, typed in.
    In the Toolbox's window, **Show the asset** and **View the model** open the selected object in the Assets app and
    the Viewer.
  - On the island: the objects by category and model, with counts. A click flies there, and a right-click hides. It is
    tabbed with the Minimap ([Minimap](island-editor-view.md#minimap)).
- **Status bar**: the island and its look, and the mode on the right, with the bar's colour as 1800 does:
  - purple in Object mode (select, place, forest, spray)
  - red-orange in Terrain mode (height, paint, surf)
  - blue in Path mode (rivers, lakes, coast lines, path blockers, the active map)
  - grey in View only and with no island

An island loads into this one window, one at a time. If you load another, the editor first asks whether to save unsaved
edits. "Edit" on the island that's already open only shows it. The view is created with the window and kept
(`CIslandView3D.load` / `unload`). An OpenGL widget that is added to an already shown window makes Qt recreate the
window, which looks like the application starting again. Undo and Redo go up to 200 steps (Ctrl+Z, Ctrl+Y or
Ctrl+Shift+Z). Save (Ctrl+S) writes the edit file (`editsession`, the `islandedits` format below). Build & install
builds the open island from its saved edits.

**Opening an island.** The window's thread only builds panels and draws, and everything that waits stays off it.

- A worker reads the island's files and its edit session (`CMainWindow._load`, `desktopeditor.open_session`). It also
  reads the view's modules and the Slots list's asset files, which the window's thread would otherwise read when it
  creates the panels.
- A second worker reads the ground materials and the model list.
- The renderer's own threads read the models and textures. Two threads read the models: they decode in Python, and more
  of them would only take turns at the interpreter lock with the window's thread.

The status bar says what happens (`desktopprogress`). It first says that it's reading the terrain and the objects, and
then that it's creating the panels. It then says what is still loading (the materials and model list, and the number of
models and textures left), with a busy bar beside it, until nothing is.

A frame of the 3D view spends at most 30 ms on uploads of the scene (`FRAME_BUDGET`: the instances and meshes of the
models). It spends at most 25 ms on parts that are new on the device. These limits are `nativepass.MAKE_BUDGET` (a
part's resources, a decal's, the sea's) and `desktopgameobjects.MAKE_BUDGET` (the game's part objects). A model appears
a frame later, and what's left over follows in the next frames while the view keeps ticking. The decals are laid in
25 ms slices (`CDecalLayer.update`). A worker computes the sea's coast distance (`gamesea.coast_for`). A stall report
found the problem: it recorded the window thread's stack whenever the thread stood still for over 200 ms.

**Closing the window.** If you close the window while a build, an install, a port or a restore runs, or while an
island is read, the window waits for that work first. The status line says what it waits for, the window takes no input
meanwhile, and the island that was being read isn't opened. Nothing is cut off mid-write (`desktopjobs.finish_work`).
The island's own background reads (materials, model list, minimap) get half a second, then end with the program. So if
you close the window while a large island still loads, it closes at once.

When a job runs, the window asks first: **Stop the build**, **Wait** (the default, Enter) or **Cancel** (Esc, the window
stays). Stop ends the job at its next log line (`editorapp.CJob.stop`, state "stopped"), as a failure of that step
would. What the step was writing is swapped in whole or not at all. The steps that must run whole report through
`Job.note` and are never cut short: a mod copied into the mods folder with its announcement to the game, an archive
install into a game, and a restore. The window waits for an island being read without asking.

**Reload islands** (File) reads every game's lists off the window's thread. The panel keeps its lists until the new ones
are read, and the status line says that they're being read.

A game whose folder isn't set, or isn't an installation, and that has no islands to list shows a card in its tab: what's missing and a button, Set the (game) folder..., that opens the Settings window on the game folders. The other games' tabs work as before.

**Input.** Keys act while the view has the keyboard. The viewport bar's Camera box switches between Orbit and Free fly. In
Free fly, the middle button looks around from the camera's own eye, the wheel flies, the arrow keys slide, and Page Up and
Page Down lift.

- A click selects, places or selects a river point, and Shift+click adds to the selection or takes out of it. In
  Select, dragging with the left button on empty ground draws a box and selects the objects inside it (Shift adds to the
  selection); the camera stays still. Forest trees aren't taken by a box. In the other tools the left button orbits.
- The middle button (or Alt and the left button) orbits. Shift and the middle button pans, and so does the right button
  where it doesn't paint. The brushes paint with the right button.
- The wheel zooms towards the cursor, and the arrow keys pan.
- S H P L T A B O G U select the tools. W E R select the gizmo (E again: turn or tilt about the model's own axes).
  Delete, Ctrl+D, F and Esc work as usual, and `[` `]` turn the model to place.

The gizmo moves along an axis or over the ground, turns about the vertical or tilts, and scales (a prop per axis). A
drag is one change. You select a tree through a sphere around its crown, because banner leaves are points that the
shader spreads, which a ray passes through. The pivot keeps 4 m from the camera. If you keep zooming at that distance,
the pivot moves forward, and closer than 30 m panning speeds up the closer you get.

**What's missing compared with 1800's editor.** Each of these would need new work, so there is no button for it:

- Chroma Wheel (no ground colour painting; you set a prop's tint in Properties)
- Regions with Stamps (no regions, fertility areas or stamps in the edit file), and a Region tool
- Terrain's Chunk Tessellation
- Grid's build grid, build blockers and slot placing as tools (the editor only checks slots; you place blockers as
  editor-only objects from Object groups)
- the Mudbox tab
- Camera Sequence, Masks, Object Grid, Ambient and Material Library as view tabs, and the Pen menu

Spike Removal (Height's options), the Object Brush (the Spray model tool) and a camera mode box (Orbit, Free fly) are
there.

### Performance switches

The Performance switches (View > Rendering > Performance) speed up the 3D view while you edit. Each switch but Cloud shadow cache is on by default,
which is the look as before. If you turn one off, the view skips that work, and the picture stays usable. The choice is
kept for each user (`Settings.view_switches`) and applies to every island. The Islands app page of the settings window
(File > Settings; it opens on that page while the Islands app is in front) shows the same switches, beside the start
values of a new island. The same window holds the 3D views' device (Rendering page). A change applies to views you open
from then on, and the Islands app reads it when it starts. A switch that has nothing to skip on the open island is
greyed out, and an application restricted to some games leaves out the switches of the others.

- **Shadows:** no shadow map is created (every game; View > Rendering > Shadows is the switch).
- **Water motion:** the water stands still. The waves aren't stepped, and the view stops redrawing while idle (every
  game).
- **Water reflections:** the sea doesn't draw the scene a second time as a mirror (Anno 2070, 1404 and 1701).
- **Sky haze:** the game look's visible sky and haze passes are left out, with the clouds on them (Anno 117).
- **Clouds:** the cloud pass is left out (Anno 117).
- **Clouds over frames:** the clouds and the fog are built up over frames as the game does: each frame computes a
  quarter of their pixels (Anno 117). Off, every pixel is computed in every frame.
- **Cloud shadow cache:** the clouds' self-shadow cache is kept between frames as the game does (Anno 117). This switch
  is off by default: when it's kept, the clouds' lit parts come out brighter than the view's until the game's own blend
  is known.
- **Ambient occlusion:** the occlusion pass is left out (Anno 1800 and 2205).
- **Still frame:** when it's on, the game look keeps its lit scene while camera, sun and island stand still, and draws
  only the water, sky and post chain over it. Off: every pass is drawn every frame (Anno 117).
- **Idle rate:** when it's on, moving water and clouds redraw 5 times a second instead of 15 after 3 seconds without
  input, and the first input brings the full rate back (every game).
- **Models in background:** when it's on, the view creates a model's pipelines on background threads as the game does,
  and a model seen for the first time appears once they are in. Off: the view creates them in the frame that first
  draws the model, which then takes longer (Anno 117).
- **View in its own window** (in the settings window only, on by default; one setting for the island view and the
  Viewer's 3D view): when it's on, the view draws in a window of its own, and the next frame is prepared while the
  graphics card still draws the last one. Off: each frame waits for the graphics card, as before. It takes effect when
  the Islands app opens next (Direct3D 12).

The view has no moving sun or time of day, so there is no switch for one. What each switch skips, and the looks it
applies to, is in [island-editor-view.md](island-editor-view.md#performance-switches).

## Islands and modes

[Islands app: islands and modes](island-editor-modes.md) describes the islands and modes.

## Language

The Islands app's windows are in English or German. Select the language in the settings (General page, "Language"). It
applies the next time the app starts. Game data (asset and file names, the games' own texts) is shown as the game has
it. See [the Toolbox's guide](../start/suite.md#language).

Next: [the 3D view and the minimap](island-editor-view.md). See also: [the tools, the checks and the edit file](island-editor-tools.md), [the full spec and its status](island-editor-spec.md), [islands and modes](island-editor-modes.md) and [the Maps app](map-editor.md).
