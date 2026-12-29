# The app API: add your own app to the Toolbox

The Toolbox's apps (Islands, Assets, Viewer, ...) are built in, and you can add an app of your own. It is either a
Python app that runs inside the Anno Toolbox's window, or an existing program (written in any language) that the Toolbox
starts.

This page is the contract. The code is in these modules:

- `suite/appapi.py`: what an app declares and receives.
- `suite/apps/appplugins.py`: finding and isolating apps.
- `suite/apps/appprograms.py`: programs.
- `suite/apps/appmanage.py`: the Manage apps window.

Two small examples are in `examples/apps/`.

## What an app can plug into

| Plug | Python app | Program |
|---|---|---|
| A place in the app switcher (name, icon, summary) | yes | yes (a page with a Start button) |
| The page itself, a `QWidget` in the Toolbox's window | yes | no (it is its own window) |
| A window of its own that the switcher entry opens, beside the Toolbox's window (`window=True`; `make` returns it) | yes | it is its own window |
| The Toolbox's one game selection (`../start/suite.md`, "One game for every app") | yes (`games`, `game_key()`, `open_game(key)` on the page) | its `{game}` and `{game_dir}` follow it |
| A share of the project's mod (the Project window's build) | yes (`part`) | no |
| Links to and from the other apps (`suite/link/links.py`: show a file in the Viewer, edit an object, ...) | yes (`links`) | no |
| "Open with" for the file types it opens | by its page | yes (`file_types`) |
| The settings, the open project, the game trees, the runner, the status bar | yes (`CAppContext`) | the values in its command line and environment |

## The two kinds of external app

### 1. Python apps

An app is an `SExternalApp` (`suite.appapi`):

```python
from annotoolbox.suite.appapi import API_VERSION, SExternalApp

def make(context):              # called when the app is first shown
    ...                         # returns a QWidget

def register():
    return SExternalApp(key="my-app", title="My app", make=make, api_version=API_VERSION,
                       summary="What it does", icon="app_external", games=("anno117",))
```

`key` starts with a lowercase letter, followed by letters, digits, `-` or `_` (2 to 32 characters). It can't be the key of
a built-in app. `icon` is a key of the Toolbox's icons or the absolute path of a picture. `title` and `summary` are plain
texts (or IDs of the Toolbox's own language files).

With `window=True`, the switcher entry opens the window `make` returns instead of switching to a page. It opens the
window once, then brings it to the front. Use it for a tool that stays open beside the apps.

With `is_default_on=False`, the app is **optional**: it ships turned off and starts only after you turn it on in Manage
apps. A choice made there, on or off, is kept and wins over the default. An app folder's `app.json` can also say
`"is_default_on": false` and `"summary": "one line"`. The Toolbox reads them without running the app's code.

There are two ways to hand the Toolbox an app:

- **An installed package** (`pip install`) declares an entry point of the group `anno_toolbox.apps` whose value is the
  `SExternalApp`, a function returning one, or a dict of its fields:

  ```toml
  [project.entry-points."anno_toolbox.apps"]
  my-app = "my_package.toolbox:register"
  ```

  This works in a checkout or in any Python that has the package.
  The installed program (the frozen Toolbox) can't import pip packages, so it uses the next way.
- **An app folder** in the apps folder. The apps folder is `apps` in the Toolbox's config folder.
  Manage apps > Open the apps folder opens it, and `ANNO_TOOLBOX_APPS_DIR` names another one.
  A subfolder holds an `app.json` and the code:

  ```json
  { "api_version": 1, "name": "My app", "entry": "app.py:register" }
  ```

  `entry` names a Python file inside the folder and the function in it that returns the `SExternalApp`. If you name only
  the file, the function is `register`.
  The file runs with the Toolbox's own interpreter, and its folder is on `sys.path`, so it can import its neighbours.
  It can import the Toolbox's `annotoolbox` modules and, where the Toolbox has them, PySide6.
  The app brings any other libraries along in its folder.

**Security.** A Python app runs code with your rights, in the Toolbox's process. The Toolbox can't check that code.
Put only what you wrote or trust into the apps folder or the Python you run.
If you doubt an app, turn it off in Manage apps. The Toolbox never runs the code of an app that is turned off.

### 2. Programs (any language)

A manifest, `<name>.json` in the apps folder or `app.json` in a subfolder (without `entry`):

```json
{
  "api_version": 1,
  "name": "Notepad",
  "summary": "Windows' Notepad, started from the Toolbox.",
  "icon": "icon.png",
  "command": ["notepad.exe", "{file}"],
  "file_types": [".txt", ".xml"],
  "games": ["anno117", "anno2070"],
  "requires": [],
  "cwd": ""
}
```

The Toolbox lists the program in the switcher. Its page shows the command line it would run now and a Start button
(and a file picker when the command has `{file}`).

The Toolbox starts the program as a process of its own and embeds nothing.
It offers a program whose `file_types` match a file under **Open a file with a program** (Manage apps).

`command` is a list. A string is split the way a shell would split it. The Toolbox runs the command without a shell, so
each value reaches the program as one argument, never parsed again.
It looks for a relative program path next to the manifest first, then on the `PATH`.

| Placeholder | Value |
|---|---|
| `{game}` | the game key (`anno117`, `anno2070`, `anno1800`, ...): the selected game when the program handles it, else the first of its `games` that has a folder |
| `{game_dir}` | that game's install folder |
| `{project}` | the open project's folder |
| `{mods_dir}` | Anno 117's mods folder |
| `{workspace}` | the workspace folder |
| `{language}` | the interface language (`en`, `de`) |
| `{file}` | the file to open (empty when started without one) |

Each value is also in the program's environment as `ANNO_TOOLBOX_GAME_DIR`, `ANNO_TOOLBOX_PROJECT`, and so on.
The Toolbox leaves out an argument that holds a placeholder with no value.
If a value named in `requires` is missing, the start is refused and says which one.
Other keys in the manifest are kept in `Program.extra` for the program's own use.
A program runs as you, so the same security note applies.

## What the Toolbox gives a Python app

`make(context)` and a part's `render(project, context, log)` get a `CAppContext`:

| Member | What |
|---|---|
| `context.settings`, `save_settings()` | the settings record (game folders, language, theme) and writing it |
| `context.state` | a dict of the app's own, kept in the settings file under its key |
| `context.language`, `context.tr(id)` | the interface language; the Toolbox's own texts (an app brings its own) |
| `context.project_folder`, `context.project()` | the open project's folder; its identity, game and GUID range |
| `context.mods_dir`, `context.game_dir(game)`, `context.selected_game` | the folders and the Toolbox's selected game |
| `context.open_game(game)` | a game's files, read only, through the same overlay of archives every app uses |
| `context.background.run(work, callback)` | the shared runner: `work` off the window's thread, `callback(result)` back on it (the exception when `work` raised) |
| `context.say(text)` | a line in the status bar |
| `context.show_app(key)` | bring another app's page to the front (the switcher's keys); False when there is none |
| `context.shell` | the window, for what the list above doesn't cover; anything not named here may change |

Opening a game indexes its archives, so do it through `background`.
The Toolbox's `links` are named in `suite/link/links.py`.
An app that answers a link lists it under `links`, and its handler gets the page first.

A **project part** (`SExternalApp.part`, an `SAppPart`) is the app's share of the mod the Project window builds.
`has_work(project)` says whether the part holds anything.
`render(project, context, log)` returns game path -> bytes.

A path that leaves the mod (`..`, a drive) stops the build with the app's name.
A part that raises (in `has_work` or `render`) stops the build with the app's name too.
The build doesn't skip the part, because a mod that is silently incomplete is worse than a visible failure.

If the project holds an app's work, an app that doesn't load (or is refused) stops the build too. The message names the
app and the error. The project holds an app's work in two cases:

- an earlier build had files of the app (the Toolbox notes this in the project's `addon-parts.json`), or
- the project's folder `<key>` or `<key>-edits` holds a file. Keep your app's work in one of them.

The build leaves out an app that is turned off in Manage apps.

## Closing

The Toolbox closes in two steps, so that no page lets go of its work before every page has agreed.

1. The Toolbox asks each page: `page.can_close()` returns True or False.
   The page asks you about unsaved work or a running job, and releases nothing.
   If a page returns False, the whole Toolbox stays open and that page comes to the front.
2. Only when every page has said yes does the Toolbox close the pages one after another (`page.close()`).
   The page's `closeEvent` then lets go of its resources and doesn't ask the same questions again.

`can_close` is optional.
A page without it counts as agreeing, so apps written before it keep working.
A page that has it and also asks in its own `closeEvent` should ask only when step 1 didn't ask.
`context.may_close(page)` does that. It returns True when the Toolbox already got the page's yes.
Otherwise it calls `page.can_close()`, which happens when the page closes on its own or inside one of the Toolbox's own
windows.

The Toolbox's separate windows (Project, the link palette) take part in the same way.
The Project window asks when an import or a build is running.
An import that closing stops keeps its work, and the next start offers to resume it.

## Failures stay with the app

The Toolbox loads and makes every app on its own.
The switcher (and Manage apps) shows an app as failed, with its error, in these cases:

- its entry point doesn't import,
- its function raises,
- its declaration is wrong,
- its key is taken, or
- its page maker raises.

The Toolbox and every other app stay usable.

For a manifest in the apps folder, the Toolbox reads nothing an app declares before it checks the app's `api_version`.
A refused app's code therefore doesn't run.
An entry point's package is imported before the Toolbox can ask it anything.

## Versions and the stability promise

`API_VERSION` (now 1) is the version of this contract. An app declares the one it was written for.

The Toolbox refuses an app in three cases, each with the reason in Manage apps:

- it declares a newer version than the Toolbox has ("written for a newer Toolbox: update the Toolbox"),
- it declares one older than `OLDEST_API` ("ask the author for an update"), or
- it declares none.

What is stable inside a version: the names and meanings on this page, `SExternalApp`, `SAppPart`, the members of
`CAppContext` named above, the manifest keys, the placeholders and the entry point group.

A change that stays compatible keeps the version.
Examples are a new optional field, a new `CAppContext` member and a new placeholder.

A change that an existing app could notice raises `API_VERSION`.
Examples are a removed or renamed member and a different meaning.
The Toolbox then keeps accepting the previous version for at least one minor release of the Toolbox (`OLDEST_API`),
noted in the release notes.

What isn't stable: any of the Toolbox's modules this page doesn't name, and the look of its pages.

## Manage apps

The **Manage apps** entry in the navigation rail (and in Tools > Apps) lists every added app. An added app that opens
a window of its own is listed in Tools > Apps as well.
It shows each app's kind, status (Loaded, Refused, Failed, Disabled, **Off (optional)** for an app that ships off), where
it came from and its error. For an app that is off, it shows the app's one-line description instead of an error.

You can also do these things there:

- Turn an app on or off. An optional app that opens a window of its own appears in the switcher at once. Any other
  change takes effect at the next start of the Toolbox, and the list says so ("Enabled at the next start").
- Open the apps folder.
- Open a file with a program that handles its kind.

The apps folder keeps the IDs of apps you turned off in `disabled.json` and the IDs of apps you turned on in
`enabled.json`.

## Not yet

- The Toolbox starts programs but doesn't embed them. A Python app's page is the only embedded kind.
- There is no app store, no signing of apps and no sandbox. An app is as trusted as the person who installed it.
- The Toolbox loads apps at the start, so a new one needs a restart (Manage apps says so).

Next: [File formats](../formats/README.md). See also: [The Toolbox: a user's guide](../start/suite.md), [Translating the Toolbox](../apps/translate.md).
