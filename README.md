# Anno Toolbox

**Unofficial.** A fan project, not made, endorsed or supported by Ubisoft (see [`LICENSE`](LICENSE)).

The Anno Toolbox is one program for modding the 3D-era Anno games: Anno 117: Pax Romana, 1800, 2205, 2070, 1404 and
1701. Its apps (an island editor, an asset editor, a viewer, UI, sound and text editors and more) sit side by side in one
window and share one core: the games' file formats, your installs and the mod loader's rules. What an app can do differs
from game to game; the [games](#games) table and the app guides say which.

The Toolbox needs **your own installs** of the games. It carries no game files, and nothing it writes contains any.

## What you can do

- **Islands**: open an island in 3D, drawn with the game's own shaders; move objects, sculpt and paint the ground,
  shape rivers and lakes, plant forests, place models, and build it all as a mod
- **Assets**: buildings, goods, needs, quests... as forms made from the game's own schema, written as ModOps; shows which
  files nothing references
- **Viewer**: models with their parts and animations, textures, effects and sounds
- **Objects**: a model config of any game (parts, materials, effects, lights, sequences) with the 3D view following along
- **Particles**: the effects of every game as forms and curves, played live
- **UI**: the interface files of 117, 1800, 1404 and 1701 with live previews, Anno 2205's Flash interface, and the old
  interface of 2070; texts can be edited right on the stage
- **Sound**: the Wwise banks of 117, 1800 and 2205
- **Texts**: a game's texts in two languages side by side, with checks and CSV / XLIFF / PO import and export
- **Translate** (an optional app, off by default): the Toolbox's own interface texts in several languages
- **Maps**: place islands, slots and start positions from above, and grow a map on any side
- **Saves**: read the savegames of every game; edit those of 117 and 2070, written beside the original
- **Mods** and **Mod diff**: manage mod profiles and the load order, see what the mod loader would drop, and see what a
  mod really changes
- **Converter**: single files, assets and islands into other formats, a command each, run from a form
- **Exporting**: any game file as stored and in a converted form (`export`), and models as glTF and back (`rdm`)
- **Asset patterns**: `patterns <game> show|update|check` (117, 2070, 1800, 2205) lists what the assets of each of a game's kinds and systems
  have in common ([`docs/reference/asset-patterns.md`](docs/reference/asset-patterns.md))
- **The game link**: an optional helper inside the game (Anno 117 only) that links it to the Toolbox, to reload assets
  and UI elements on the fly. It runs only on the game build it was made for. Its source is in
  `native/livelink`; it builds with `build.cmd` once its game build data (the
  `data-<update>` release asset) is applied with `apply_data.py`. See
  [`docs/guides/live-link.md`](docs/guides/live-link.md)

The interface is in English and German, and the 117 and 1800 views have quality settings from Low to Ultra.

## Games

| Game | What the editor does with its islands |
|---|---|
| Anno 117: Pax Romana | opens the islands, edits objects, heights, ground, rivers, lakes and forest; builds a mod that replaces the island or adds a new one |
| Anno 1800 | the same, built as a mod (it is assumed that the mod loader replaces an island by its path) |
| Anno 2070 | opens the `.isd` islands, edits them, builds a `patch9.rda` |
| Anno 2205 | opens the sessions, moves and deletes objects and props, builds an archive and the game's file index |
| Anno 1404, Anno 1701 | opens the islands with their Granny models, edits objects (1701: also heights and ground), builds an archive |

[`docs/apps/island-editor.md`](docs/apps/island-editor.md) says what was checked in the game and what was not. Only the
game can confirm that an edit is drawn.

## Install

**Windows:** download `AnnoToolbox-win-Setup.exe` from the
[releases page](https://github.com/SunnyM00n/anno-toolbox/releases/latest). It installs per user, needs no administrator and no
Python, and later versions arrive as updates. It includes the Direct3D 12 module that draws the island view with the
game's own shaders. The installer is not signed, so Windows may warn; [`docs/start/installer.md`](docs/start/installer.md)
says how to verify a download.

**Linux (experimental):** the releases page has an AppImage (`AnnoToolbox-linux-x86_64.AppImage`) and a tarball. They
were only run with software rendering in WSL, never on a real desktop with a GPU or with the games under Proton. The
Direct3D 12 module and the game's own shaders are Windows only, so on Linux the Toolbox draws its own look. Please
report what does not work on the [issue tracker](https://github.com/SunnyM00n/anno-toolbox/issues).

**From a checkout** (Python 3.12 or newer; the package is not on PyPI):

```bash
pip install -e .          # the light install: the command line only, standard library only
pip install -e ".[gui]"   # the full Toolbox with its windows (PySide6, moderngl, numpy, scipy, Pillow)
```

The light install gives the `rdm` and `export` commands and the other commands that turn one file into another format.
Starting a window without the `gui` extra says what to install.

## First steps

1. Start the Toolbox (the installed program opens on the island editor; from a checkout `python -m annotoolbox`).
2. Open File > Settings (Ctrl+,) and check the folders of the games you own. The first start shows a short setup page.
3. Pick an app in the list on the left. Every app keeps its work in one **project**, a folder per mod.
4. Build: one build writes one mod with the work of all apps.

[`docs/start/suite.md`](docs/start/suite.md) walks through the window, the menus, projects and building.

## Command line

Use `AnnoToolbox.com` (beside `AnnoToolbox.exe`) or `anno-toolbox` from a checkout:

```bash
anno-toolbox rdm export model.rdm -o out/ --lods       # .rdm to glTF 2.0 (.glb)
anno-toolbox rdm import out/model.glb -o back/         # glTF to .rdm, the report says what was dropped or refused
anno-toolbox export textures/ -o out/ --format png,exr # a folder's textures as PNG and EXR, plus the files as stored
anno-toolbox patterns 117 show                         # what the assets of each kind and system have in common
```

See [`docs/guides/rdm-gltf.md`](docs/guides/rdm-gltf.md) and [`docs/guides/exporting.md`](docs/guides/exporting.md).

## Documentation

The guides, one per app, and the file formats are in [`docs/`](docs/README.md), also as the
[Wiki](https://github.com/SunnyM00n/anno-toolbox/wiki) with the same text.

## Building from source

`python scripts/build_native.py` builds the Direct3D 12 module (Visual Studio's C++ build tools;
[`native/d3d12/README.md`](native/d3d12/README.md)); without it the island view draws the Toolbox's own look.
`python scripts/build_app.py` packages the program, `--pack` builds the installer
([`docs/background/building-the-installer.md`](docs/background/building-the-installer.md)). `texconv` converts the
textures ([`tools/README.md`](tools/README.md)). The tests build small synthetic islands and need no installed game:

```bash
pip install -e ".[dev]" && python -m pytest -q          # the tests that need no window
pip install -e ".[dev,gui]" && python -m pytest -q      # with the window tests
```

## Contributing and feedback

Bug reports go to the [issue tracker](https://github.com/SunnyM00n/anno-toolbox/issues); questions, ideas and what you made
with the Toolbox go to the [Discussions](https://github.com/SunnyM00n/anno-toolbox/discussions). A pull request is welcome; your own interface language can be exported from the Translate app for one. Contributions are licensed as
the next section says.

## License

The code is under the MIT License, see [`LICENSE`](LICENSE). Ubisoft and its affiliates may also use the code without
any attribution or other condition ([`LICENSE-UBISOFT.md`](LICENSE-UBISOFT.md)). Contributions are accepted under
both. By sending one you agree that it is licensed under the MIT License with that additional permission, and you
confirm that you may do so. Sign your commits off with `git commit -s` (the Developer Certificate of Origin).
