# The Toolbox: a user's guide

The Anno Toolbox is one window with an app for each job: islands, assets, models, interface files, sounds, texts, maps,
saves and mods. The apps share one project, so what you build in one is there in the others. They also share a core:
the games' file formats, their installations, the mod loader's rules, the settings, the theme and one undo stack. Each
app also runs as a separate program. The window puts them side by side.

| App | What it edits | Guide |
|---|---|---|
| Islands | the islands of every Anno game, in 3D, as the game draws them | [`../apps/island-editor.md`](../apps/island-editor.md) |
| Assets | a game's assets (buildings, goods, needs, quests...) in forms made from the game's own schema | [`../apps/asset-editor.md`](../apps/asset-editor.md) |
| Viewer | any game's files as the game reads them: models in 3D with their parts and animations, textures, effects, sounds | [`../apps/viewer.md`](../apps/viewer.md) |
| UI | the interface files of Anno 117, 1800, 1404 and 1701 (scenes and widgets previewed with sample values, bindings as a node graph), Anno 2205's Flash interface movies, pictures and icons, and the old interface of 2070, 1404 and 1701 (read only), on three tabs of one app (Phoenix, Flash and the old interface) | [`../apps/ui-editor.md`](../apps/ui-editor.md), [`../apps/flash-ui-editor.md`](../apps/flash-ui-editor.md) |
| Mods | the installed mods of 117 and 1800: profiles, the loader's order, problems before the start, the last start's log, install and remove. Its Compare page is the Mod diff: what a mod changes in the game (asset by asset, value by value), two versions of a mod, conflicts between the mods of a profile, archive mods against the game, with a report as Markdown or CSV | [`../apps/mod-manager.md`](../apps/mod-manager.md), [`../apps/mod-diff.md`](../apps/mod-diff.md) |
| Objects | a model config of any game: its parts, materials, effects, lights, sequences and the info file's boxes, with the 3D view following. You save it as a new file, a replacement or a patch | [`../apps/object-builder.md`](../apps/object-builder.md) |
| Sound | the Wwise banks of 117, 1800 and 2205 (events, containers, sounds, music, replaced clips) and the older games' sound database | [`../apps/sound-editor.md`](../apps/sound-editor.md) |
| Texts | a game's texts in two languages side by side: untranslated and outdated rows, placeholder and markup checks, a glossary, CSV / XLIFF / PO import and export. You write them into a project as ModOps or text files | [`../apps/text-editor.md`](../apps/text-editor.md) |
| Maps | a game's sessions as maps: 117's and 1800's map templates, and the worlds of 2070, 1404 and 1701. You place islands, random slots and start positions from above, set the size and playable area, run checks, grow a map on any side (every position moves with it) and write it as a mod | [`../apps/map-editor.md`](../apps/map-editor.md) |
| Saves | every game's savegames, found in their folders and read as a summary (version, mods, players, money, sessions and islands, population, quests), as a tree of every part and as forms. It writes the values whose layout is known (117: the save's name, the player, money; 2070: money) to a new file beside the original, never over it. It links the mods a save needs to the Mods app | [`../apps/save-editor.md`](../apps/save-editor.md) |
| Particles | any game's particle effects: 117's, 1800's and 2205's `.rdp`, 2070's and 1404's `.efc`, and 1701's brace `.efc`. You open them from a file or a model. The emitters are a tree of forms, curves are graphs and colours are pickers. Effects play live (play, pause, scrub, loop), and undo works. You save into the project as the effect at its path, as a copy for one model or as a new file | [`../apps/particle-editor.md`](../apps/particle-editor.md) |
| Converter | single files, assets and islands of any game into other formats: models (RDM, Granny, glTF), textures (DDS, PNG, EXR, BC7), sounds (Wwise, WAV, Ogg), movies, UI files, texts, islands, RDA archives and data. Each entry is a command of the command line with its options as a form. It runs on a list of files or folders, into a folder of yours or the project's | [`../apps/converter-app.md`](../apps/converter-app.md) |

The Toolbox needs **your own installations** of the games. It carries no game files, and nothing it writes contains any.

## Start the Toolbox

```bash
pip install -e ".[gui]"           # the full Toolbox: PySide6, moderngl, numpy, scipy, Pillow
python -m annotoolbox --app islands     # the Toolbox's window, on the Islands app
python -m annotoolbox --app assets      # ... on the Assets app
python -m annotoolbox --app ui          # ... on the UI app (every game's interface files)
python -m annotoolbox --app islands --smoke   # open every app once and close: a check that they start
python -m annotoolbox                         # the Toolbox's window, on the Viewer
python -m annotoolbox data/.../name.a7m       # ... on the Islands app, with that island open (--mod, --edits, --games)
```

**You don't need a separate Python install.** The Toolbox ships as a Windows installer (`AnnoToolbox-win-Setup.exe`),
and that is the only way to install it. The lines above run a developer's checkout. The installer:

- installs per user and needs no administrator;
- starts the program with a short setup page (language, the Start menu entry and desktop shortcut, the update check)
  and then on Home, where you choose the game folders;
- adds `AnnoToolbox.com` (the console build, beside `AnnoToolbox.exe`) for the command line.

It carries no game files, and it searches your computer for the games. [`installer.md`](installer.md) explains what
goes in, how updates and uninstall work (Help > *Setup...* and *Uninstall...*), how to move from the older installer,
why the installer is unsigned and how to verify a download.

**Names.** The package is `annotoolbox`, and the command and the repository are `anno-toolbox`. In a checkout, the
commands are `anno-toolbox rdm ...` and `anno-toolbox export ...`. In the installed program they are
`AnnoToolbox rdm ...` and `AnnoToolbox export ...`. On Windows, `AnnoToolbox.com` runs in a terminal and
`AnnoToolbox.exe` is the window, as with `devenv.com`. On Linux there is one program.

Without a command, the installed console program (`.com`) prints its help, and the window program (`.exe`) opens the
window on the Islands app. A checkout's `anno-toolbox` alone opens the window on the Viewer.

The Toolbox ships as the installer only. It isn't on PyPI. A checkout of the repository (see its README) installs light
(`pip install -e .`) or full (`pip install -e ".[gui]"`).

**Two installs of a checkout, one program.** `pip install -e .` is the **light install**. It has no window and uses
only the standard library. It gives you the command line:

- `<toolbox> rdm export|import|inspect|diff|validate|relayout|layouts`: the games' models as glTF and back
  ([`../guides/rdm-gltf.md`](../guides/rdm-gltf.md))
- `<toolbox> export`: any game file as stored and in a converted form ([`../guides/exporting.md`](../guides/exporting.md))
- `<toolbox> texture bc7` and `<toolbox> sound wem`: pictures as BC7 textures with their mips, and audio files as
  Wwise sounds (numpy and Pillow, or ffmpeg for Vorbis; [`../apps/converter-app.md`](../apps/converter-app.md))

The Converter app (`--app converter`) runs these commands from a window, and so does every other command that turns one
file into another format: [`../apps/converter-app.md`](../apps/converter-app.md).

`pip install -e ".[gui]"` adds the windows. If you start a window without it, the Toolbox says so and tells you what to
install. The core (the file formats, the games' installs and the mod writing) imports no window library.

The Viewer, the Islands app and the Assets app share the exports. The Viewer has **File > Export...**, **Export the
selection or folder...**, **Export the files the filter shows...** and **Import a model...**. The Islands app's
**Export the model** for an object and the Assets app's **Export** button for an asset field ask the Viewer through the
Toolbox's links (`export_files`), and the Viewer's dialog opens on those files.

The window has a navigation rail down its left side: **Home** first (Alt+Home), then the apps (each with a key, see
"Keyboard shortcuts" below), and at the foot the **Project** button, the apps that open a window of their own,
**Manage apps** and **Settings**. The top button collapses the rail to icons; the choice is kept. Home is where the
Toolbox starts the first time. It lists every game with *Found*, *Not set* or *Not found* beside its folder, and you set a
folder right there: type it, or use *Browse...*. **Find installed games** looks for the ones you haven't set. Under the games
are the project the apps are on, the projects you used last, one line about the command palette (Ctrl+Shift+P) and Go to
(Ctrl+P), and a card for every app, grouped by task. **Project** is a page of the window too, not a window of its own. Under the menu bar a command bar shows the front app's main commands (new, open, save, undo, redo, export, build, run) when it has them. An app started on its own opens the same window without the rail; the game is chosen in File > Open game there as well. An app's page is created the first time you open it, so the window opens as fast as its first app. Until
it shows, a start-up screen names the program and the step being loaded. When you close the window, every app that
holds unsaved work or a running job asks first. All of them ask before any app lets go of its work, so if you cancel in
one, every app stays as it was. A running project import or build asks as well. Closing then stops the import. It keeps
its work and offers it again at the next start. You set the game folders once, in File > Settings…, and every app uses
the same ones. When an app needs a game whose folder isn't set or isn't there, a bar under the command bar names the
game and offers **Set folder…**: it opens the Games and folders page, and the app goes on with what you asked once the
folder is set. The settings are kept under `%LOCALAPPDATA%/anno-toolbox`.

A message that stays (a change that needs a restart, a failed step with its reason) appears as a bar above the page with
an action and a close button; a result that is only news goes to the status bar. A job that runs longer than a second shows
its progress at the right of the status bar, and offers **Stop** after five seconds. Jobs a person waits for (an export, a conversion run, the shader compiles) show at once and offer Stop or Pause straight away. **Tools > Output** lists every message of the session.

## Keyboard shortcuts

- **Home**: Alt+Home.
- **Switching apps**: Ctrl+1 to Ctrl+9 select the first nine apps in the rail's order. Each app's tooltip in the
  rail shows its key. Later apps open from the rail, from **Tools > Apps** or from the command palette. Ctrl+0 resets the
  zoom of a view, so it never switches apps.
- **Settings**: Ctrl+, opens the settings page, in the Toolbox's window and in an app's own.
- **Menus** have an access key on every entry (Alt, then the underlined letter). The letters are the same in English
  and German, and no key is given twice in a menu. The Islands app's tool palette and tool options take Tab for
  keyboard focus (a click leaves the keys with the view), and a command that's in a menu has its letter there.
- **Search**: Ctrl+F goes to the search or filter box of the window (the file lists, the asset tree, Texts, Sound,
  Maps, the Mods list and the Compare page, the UI and Flash editors).
- **Buttons and fields**:
  - Play in Sound is Space while the bank list or the outline has the focus, so a text box keeps its Space.
  - Texts' two voice buttons have access keys.
  - In the target text, Tab goes on to the next control.
  - Compare (on the Mods app's Compare page) and the Saves app's Refresh are F5, and Open a file is Ctrl+O.
  - The Mods app's Remove the selected mod is Delete.
  - The road piece tool saves with Ctrl+S (S alone switches to its Select tool).
- **Closing or leaving** with unsaved edits asks **Save / Discard / Cancel** in every app.
- **A greyed-out control says why** in its tooltip or status text. This happens for:
  - an install while a job runs;
  - a Write button without an editable save;
  - the rendering quality without an island of 117 or 1800;
  - an island property that is only shown;
  - an island build target without a route.

## The menu bar

The window has **one menu bar**, one place for the menus every app has. The apps' own bars are hidden while their page
is in front. The menus stand in the same order whatever app is in front: File, Edit, View, the app's own menus, Tools,
Window, Help.

| Menu | What is in it |
|---|---|
| **File** | *Project* (the Project window: new, open, build, install), *Open game* (every app follows, see "One game for every app"), **Save** (the front app's save, greyed out with the reason when it has no document), then the front app's own File entries, *Settings...* (Ctrl+,), *Quit* (Ctrl+Q) |
| the front app's menus | Edit and View first, then Rendering, Check, Add, Map, Profile, ... as the app has them, between File and Tools. They change with the app |
| **Tools** | the front app's own tools (the Islands app's *Road pieces* and checks), *Apps* (every app with its key, the apps that open a window of their own, *Manage apps*), *Live link*, *Game console*, *Remove unused game shaders...*, *Remove unused files...* |
| **Window** | *Full screen* (F11), then the app's own docks and panels and *Reset layout* (the Islands app's Layout menu is its Window menu here) |
| **Help** | the app's own help (the Islands app's *Controls...*), *Check for updates...*, *Setup...*, *Uninstall...* (an installed program only), *Report a crash...* ([`../guides/live-link.md`](../guides/live-link.md), "Crash reports"), *About the Toolbox...* |

**Settings is one page.** File > *Settings...* (Ctrl+,), or **Settings** at the foot of the rail, opens it beside the
rail. It has no Save and no Cancel: each change applies the moment you make it, and is kept. A setting the Toolbox
reads only when it starts (the language, the 3D device, hardware acceleration) says so in a line under its control
once you change it. A game folder or another folder applies when you leave its field or select a folder with *Browse...*.
An app that runs alone has no rail to leave a page by, so there the settings open in a small window with *Save* and
*Cancel*. There is no other settings window and no Settings menu. Its tabs are:

| Page | What it sets |
|---|---|
| General | the look and its window backdrop (see "Look" below), the theme (system, light, dark), the language, the interface size, the update check at the start; it also shows the data folder (settings, logs, cache), and says when the environment variable `ANNO_LOCAL_DATA_DIR` set it |
| Games and folders | each game's folder (*Found*, *Not set* or *Not found*, with **Find installed games**, the same rows as on Home, in the order the games are listed everywhere; under them a line per game says whether its folder is the one the game's environment variable, such as `ANNO117_DIR`, names, which the command line and the scripts read, or was found on this machine or set here), the mods folders, the workspace |
| Rendering | the 3D views' device, hardware acceleration, the game's shipped shaders, whether large textures encode on the graphics card or the processor (checked in the background when the page is first shown, a few seconds), the Direct3D 12 debug layer (off, the layer, or the layer with GPU-based validation; it is read when the Toolbox starts, and an environment variable `ANNO_D3D12_DEBUG` set outside wins over it) |
| one page per app that has settings | the Islands app's page: the start values of a new island and the Performance settings |
| Storage | how much space the kept data takes, its limit, clearing it and rebuilding it |

The window opens on the page of the app in front when that app has one, else on General. An app you add
([`../reference/app-api.md`](../reference/app-api.md)) and turn on in Manage apps appears in Tools > Apps.

The apps' own windows (`desktop`, `viewer`, ... run alone) keep all their menus. These apps take part in the common
entries:

- the Islands app (Save, Settings, Quit, its Layout as Window);
- Assets (Save into the project);
- the UI app (Save into the project, also for the Flash interface editor);
- the Viewer (game only);
- the Objects app, the Sound app, the Texts app, the Maps app and the Particles app (game and Save).

The Mods app, the Saves app and the Converter have no document of their own, so their File menu has the
central entries only.

## Choose a look

File > Settings > General > **Look** sets how the Toolbox draws its own surfaces. The row appears only on Windows 11. On
Windows 10 and on Linux the Toolbox look is used.

| Look | What you get |
|---|---|
| **Toolbox** (the default) | the Toolbox's own look: a dark and a light palette with an orange accent |
| **WinUI 3** | the look of Windows 11's own apps: their font, control shapes and colours, with the accent colour you set in Windows |

The WinUI 3 look changes these things:

- **Type:** Segoe UI Variable at 14 px, with 12 px for tooltips and notes. Emphasis is semibold, not bold.
  **Interface size** is a percentage of that size.
- **Density:** WinUI's compact sizes. Fields and combo boxes are 24 px high, tree rows 24 px, list rows 32 px. Tables
  keep their row height. Check and radio marks are 20 px.
- **Colours:** WinUI's dark and light colours. The accent is Windows' own. Where your accent would be hard to read as
  text, the text colour is adjusted until the contrast reaches 4.5 : 1.
- **Layers:** the title bar, the menu bar, the app switcher and the tool bars are the base. The page, the docks and
  the dialogs sit on it as one opaque layer that is slightly lighter.
- **The theme** (system, light, dark) works in both looks. In the WinUI 3 look, "system" follows Windows as you change
  it.

The WinUI 3 look has two materials:

| Box | What it does | Default |
|---|---|---|
| **Window backdrop (Mica)** | Windows' Mica material shows behind the title bar, the menu bar, the app switcher and the tool bars of the Toolbox's window. The Settings, Project and Manage apps windows get the rounded corners and the title bar in the scheme. Nothing is laid over the material, and the content stays opaque | on |
| **Acrylic behind menus, drop-down lists and tooltips (trial)** | Windows' blurred material behind pop-ups, in place of their solid colour | off |

- **When it applies:** the look changes at once. The backdrop shows from the next start. Acrylic applies to pop-ups
  you open after you tick the box.
- **When there is no backdrop:** on Windows 11 before 22H2, with Windows' "Transparency effects" turned off, with the
  box unticked, and where Windows refuses it. The bars then use WinUI's plain window colour.
- **Contrast themes:** with one of Windows' contrast themes on, the look adds no colour and no material of its own.
  Windows' colours are used everywhere.
- **What doesn't change with the look:** the 3D views, the island view, the model viewers, the game pages of the UI
  and Flash apps, the road piece canvas, the Toolbox's own icons and the status bar's colour for each editing mode.
- **A setting saved by an earlier version** that named the look "Windows 11" is read as WinUI 3.

If a view draws wrongly with the backdrop, untick the box and restart. If a menu shows a block around it or flickers,
untick Acrylic. So far the WinUI 3 look is tested only without a screen, so proportions, the font's rendering and
both materials may still change.

The colours and measures come from Microsoft's WinUI 3 (MIT license). The notice ships with the program.

## One game for every app

The window's apps work on **one game at a time**. When you select a game in one app, every other app switches to it.
You can select a game with File > Open game in the Viewer, with the game box of the Mods app, or with a link that takes
an app to another game. You don't have to repeat the choice app by app.

**What happens on a switch**

| The app | does this |
|---|---|
| holds unsaved work | asks **Save / Discard / Cancel**, with the app's name in the title of the question |
| holds an open file of the old game | closes it: the Maps app its map, the Objects app its object, the Particles app its effect, the Viewer its model with the Parts, Properties, Sequences, Checks and Inspect panels |
| can't show the game (a game it doesn't support, or one whose folder isn't set) | stays as it is and says so in its status line |
| wasn't opened yet | starts on the selected game when you first open it. If it can't show that game, it starts on the game it had last |

**Cancel cancels the whole switch.** Every app with unsaved work is asked first, the app you selected the game in
before the others, and nothing is closed until all of them agree. If any of them cancels, every app stays on the game
and the file it had, including the app you selected in. Only what you saved with Save on the way stays saved.
The other choice, where the cancelling app stays behind and the rest switches, is rejected. It leaves the window on two
games without showing which app is on which, and it closes files in apps you aren't looking at.

**Apps that hold more than one game**

- **Islands** lists every game at once. Its selected game is the game tab in front in the Islands panel. On a
  switch, the panel turns to that game's tab. The open island stays open, whatever its game, and nothing is asked.
  If you turn to a game's tab by hand, that selects the game for the other apps. If one of them cancels, they stay
  where they were and the panel keeps the tab you turned to, because it is only a list.
- **UI** has two pages. The Anno 2205 page holds that one game and keeps its work whatever is selected. Selecting
  2205 brings it to the front, and selecting another game brings the other page to the front on that game. A click
  on one of the two page buttons selects that page's game.
- **The Mods app's Compare page** offers the games of the selected question. A game the question doesn't offer isn't shown, and the
  status line says so.

**For developers**

- The selection is `Settings.game` in the settings file. An app's own `apps[<app>].game` stays underneath as the
  game that app was last on. The app starts on it when it runs alone (its own command), and the window uses it when
  the app can't show the selected game. An app started alone doesn't change the selection.
- The window announces a change with the signal `CSuiteWindow.game_changed(game)`. `CSuiteWindow.select_game(game)`
  switches from code. `suite/apps/gamesync.py` holds the rules above.
- An app reports a game selection with one call at the top of its `open_game`: `gamesync.may_switch(self, key, <its leave
  question>)`. Alone, that only asks the app's own question. As a page of the window it also asks the others and
  sends them to the game. False means cancelled, and the app opens nothing.
- What the window needs to know about an app is its `SAppGame` (`SAppSpec.game`, the table `APP_GAMES` in
  `suite/apps/apps.py`): the games it shows, the game it is on, its leave question and how it opens a game. An app
  without one, such as an app an extension adds, is left alone.

One case isn't handled. If a game fails to open in the app you selected it in (a broken installation), that app stays
on the old game while the others have switched. Select the game again once the folder is right.

## Work in a project

A **project** is one folder for one mod. Every app keeps its work in it, so one build writes one mod with all of it:

| What | Where, inside the project folder |
|---|---|
| The mod's identity and its GUID range | `project.json` |
| Island edits (Islands) | `island-edits/` |
| The asset change set (Assets) | `asset-edits/<game>.json` |
| The Flash interface edits (UI, the Anno 2205 page) | `ui-edits/anno2205.json` |
| The edited maps (Maps), the reports of their growth, the GUIDs of new maps | `map-edits/<game>/`, `map-edits/reports/`, `map-edits/map-guids.json` |
| The GUIDs of new islands, kept so a savegame finds them again | `island-guids.json` |
| The built mod, or the built archives | `build/<mod id>/` |

A folder without a `project.json`, such as the workspace of an older version, is a project with default values.
Nothing moves, and the edit files stay where they were. **Use the workspace** in the Project window goes back to it.

**Project > New** takes an empty folder. Give the mod's ID (lower-case letters, digits and `-`), the game and a GUID
range. The range is the part of the GUID space that your new assets and islands take their numbers from. Select one
that no other mod you play with uses. **Choose...** offers three ways:

- **My own range** is the default for a new project. It is 100,000 numbers of a reserve the Toolbox keeps for you in
  its settings, outside every published and every vanilla range and apart from your other projects.
- **A publicly declared free range** is the community's personal-use range or a free block of the registry, with its
  source. If you share a range, claim it with the community first. The window links to how.
- **A range you type** is checked by the window against the game's own GUIDs, Ubisoft's safe range, the published
  ranges and your other projects.

A project whose islands are numbered can't move its range away from those numbers.

**Importing a whole mod** (Anno 117 and Anno 1800) works in three ways:

- **Import a mod as a project...** in the Project window (a mod folder or a `.zip`).
- **Mods > Import the selected mod as a project...** in the Mods app.
- `anno-toolbox mod import <mod> <new folder>` on the command line.

The Toolbox copies the mod into a new project folder and never changes the original. It hard-links files where the
disk allows (one volume) and copies them otherwise. An edit is always written as a new file, so the mod stays as it
was. The mod's `modinfo` stays as its author wrote it (a `.jsonc` too). The build changes only the fields you edit in
the Project window.

Files that no app edits are carried over unchanged. The report lists them by extension, with what each app will take
later. It also lists:

- the nested mods (built back at their own paths);
- the dependencies (kept, never copied in);
- the GUID range found from the assets the mod adds.

**Stop** ends an import and removes the half-finished project. With nothing edited, **Build mod** gives the same paths
and the same bytes as the mod (`--verify` on the command line checks it). Only the game can tell whether it loads the
same.

**New islands** that you save as new ones (not replacing the game's) take the next free number of the range and keep
it. `island-guids.json` remembers the number, so a savegame that holds the island still finds it after the next build.
A project that already built islands before the range existed keeps those islands' numbers. Only islands you add later
use the range.

## Build and install

**Build mod** collects what each app holds for the project's game and writes `build/<mod id>/`. **Build & install**
also copies it to the place the game reads it from. The log lists what each app contributed and what the checks found.

| Game | What the build writes | Install |
|---|---|---|
| Anno 117, Anno 1800 | one mod folder: one `modinfo.json`, the ModOps files of every app merged into one per path (the apps' operations in order), the island files | copied into the game's mods folder (a setting) |
| Anno 2070 | `maindata/patch9.rda`: the edited islands and, whole, every asset file the change set touches, over the files of the game's own `patch9.rda` | replaces `patch9.rda`. The game's own is kept in the workspace first |
| Anno 1404 | the last `data` archive of each group a file is read from, holding the edited islands and asset files beside what it held | replaces those archives. The game's own are kept first |
| Anno 2205 | one archive with the changed files (session maps, assets, interface files) and the game's archive index pointed at it | the archive and the index are copied into the 2205 folder to patch (a setting). The game's own index is kept first |

For the mod games, the build stops when two apps write one file in ways that can't be merged, and it names the path.
For the older games, two apps can't write the same game file with different contents either. After a build, the
Islands app's mod check and the mod loader's lint run over the mod and list what the loader would silently drop.

To undo an install in an older game, use the Islands app's restore buttons. They know the kept files.

## Connect to the running game

The window's status bar shows whether a running Anno is connected ("Live link not connected"). The live link is a named
pipe that the helper library opens in the game when you turn it on in the library's settings. The Toolbox looks for it
every few seconds.

While no game is connected, the apps tell you after a build what to do by hand ("press Shift+F3 in the game", "restart
the game"). Once a game is connected, they ask it to reload what it can, and say so. In a session, the game is paused
while an asset reloads and then resumed. An object you ask to edit in the game opens in the app that edits it. None of
this has been tried in a game yet.

[`../guides/live-link.md`](../guides/live-link.md) explains what each kind of file needs and how the live link works.
Section 8 covers the part built into the Toolbox, and section 9 the transport. It also covers the game console
(`suite/link/console/debugcommands`, `suite/link/linkpalette`).

## Watch the shader progress bar

While the Toolbox prepares the game look's shaders (once for each game version, at the start and in the background
after it), a small progress bar sits beside the live link in the status bar. It shows "Shaders: n of m" for the stage's
jobs. The bar only moves for the compiles of an island you open meanwhile. Its tooltip names the compile running now,
and it disappears when nothing compiles.

The *Pause* button beside it holds back the jobs that haven't started (the running one ends). *Resume* goes on where
it stopped. If a view needs a shader while the preparation is paused, it still compiles that one itself, so nothing
waits for the button. The compiles run on worker threads and report through a signal, never on the window's thread
(`infra/shadertrack.py`, `suite/shell/shaderbar.py`).

## Updates

The installed program looks for a newer release once a day at the start and tells you in the status bar. Help >
*Check for updates...* asks at once. Nothing is downloaded until you click *Download and install*. The program fetches
only the changed parts and restarts into the new version. To see how it works and how to turn it off, read "Updates"
in [`installer.md`](installer.md).

## Add apps of your own

Under the app switcher and in Tools > Apps, **Manage apps** lists the apps other people added: Python apps (an
installed package's entry point, or a folder in the apps folder) and standalone programs (a manifest with a command
line). The Toolbox lists them beside the built-in apps and isolates each one, so a broken app only shows its error. It
refuses an app written for another API version and tells you why. Added apps run code with your rights, so add only
what you trust. To write one, see [`../reference/app-api.md`](../reference/app-api.md).

## File formats

The Toolbox reads and writes the files described in [`../formats/README.md`](../formats/README.md): the games'
interface and font files, the Lua interface, models, archives, saves, islands and worlds.

## What has been checked

The apps, the project and the packing are tested on synthetic data, and the windows were looked at offscreen on real
installations. **No game has loaded anything the Toolbox writes yet.** Only the game can confirm that an edit is drawn
or that a mod loads. Each app's guide lists what was looked at and what is still open.

## Language

Every app's windows, menus, tooltips, dialogs and messages come in English or German, and English is the default. The
language is one setting for all apps (File > Settings, General page, "Language"). The setting lists every file in the
Toolbox's `infra/lang/` folder and in your own `lang` folder (the Translate window writes there). A change takes effect
the next time an app starts, so a window is never half in one language. To override the setting for one run, set the
environment variable `ANNO_TOOLBOX_LANG` to `en` or `de`. If the chosen language's file lacks a text, the Toolbox
shows it in English. To add another language, copy `en.json` to `xx.json` in that folder and translate the values (the
IDs on the left stay as they are). The **Translate** window does this for you, with the checks and a file to send in
([`../apps/translate.md`](../apps/translate.md)).

The German texts use the games' own German words where they have one (Insel, Mod, Baumenü, Gebäude), and the modding
community's words otherwise. Some things stay as they are: the games' own names (assets, buildings, goods, properties),
file names and paths, the mod loader's log, and the command line's output.

Next: [the Islands app](../apps/island-editor.md). See also: [the Mods app](../apps/mod-manager.md), [the Converter app](../apps/converter-app.md), [exporting game files](../guides/exporting.md) and [the app API](../reference/app-api.md).
