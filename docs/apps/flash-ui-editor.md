# The Flash UI editor for Anno 2205

The Flash UI editor is the **Anno 2205 page** of the suite's UI app ([`ui-editor.md`](ui-editor.md)). It is
a PC application of its own, and a set of commands. It opens Anno 2205's UI movies (`data/ui/*.feu`) from an installed
game, and shows their elements and a preview. It edits texts, pictures, icons, fonts, positions and the code's
strings. It builds the result into the game's archive layout.

The format it works on is described in [`../formats/anno2205-ui-format.md`](../formats/anno2205-ui-format.md);
every tag, record and the byte code are in the format sheet
[`../formats/anno2205-fire-movie-format.md`](../formats/anno2205-fire-movie-format.md), and how the game runs the
movies is in [`../formats/anno2205-fire-runtime.md`](../formats/anno2205-fire-runtime.md).
**Not tried in the game yet** (see the list at the end).

## Why it exists

No public tool edits 2205's UI fully (the format doc, "Tools in public"). A Flash decompiler reads the movies' code
once they are re-signed. It knows nothing, however, of the game's own tags, its pictures, atlases, fonts and size
table, or of how a changed file gets into the game. The editor does that part. It hands the code to a Flash tool when
the code itself has to change.

## Start

The editor needs Python 3.12+ and the `desktop` extra (PySide6) for the window, and Pillow for pictures and icons.

```
python -m annotoolbox.flashui editor [edits.json] --game "<Anno 2205 folder>"
python -m annotoolbox.flashui <command> ...          # the commands below; --game or ANNO2205_DIR names the game
```

## The window

- **Left**: the install's movies (with a filter) and, below them, the open movie as a tree: *Stage* (the first frame's
  placements, with named instances in quotes and nested sprites under them), *Images* (pictures and atlas icons),
  *Fonts*, *Texts*, *Classes* (the sprites the code knows by class name) and *Code*.
- **Middle**: the preview of the stage or of the selected element (the zoom is in the status bar). Pictures come from
  the game, or from the edit file when they were replaced. The format doc, "The preview", says what the preview leaves
  out.
- **Right**: the selection's properties, and what can be changed:
  - the game text an element names ("Game texts and game data", below);
  - a text field's text;
  - a picture (*Replace picture...*, any size);
  - an atlas icon (*Replace icon...*, the same size);
  - a font reference (another font file of the game);
  - a placement's position;
  - a string constant of the code.
- **File > Export images...**: tick what to write as PNG files, and choose a folder. The choices are:
  - the selected element's picture
  - every picture of the open movie
  - every picture of all 89 movies (a sub-folder per movie)
  - the shared pictures (`shared/`: the 1,673 PNGs of `data/ui` except the 6 atlas pictures)
  - the 6 atlases cut into their icons (`atlases/<atlas>/<entry name>.png`)

  An `index.csv` and an `index.json` in that folder list each picture's name, source game path, kind, size, the movies
  that use it and its status (`ok`, `missing` when the game ships no file, e.g. `color_grey_light_3.png`, or
  `failed: why`). A picture is the game's PNG where there is one, and its `_0.dds` otherwise.

  **Right click** an image or icon in the tree, or the preview with one selected, for *Export this picture...* (one
  file). Exported pictures come from the game, not from the edit file.
- **File**: open the game folder; open and save the edit file; *Export movie for a Flash tool* (a re-signed `.swf`)
  and *Replace movie from a Flash tool*; *Build mod*, *Install into the game* and *Uninstall from the game*. The build
  folder is asked for once and kept, and *Choose the build folder...* changes it. The editor asks about unsaved edits
  before another edit file opens or the window closes.
- **Edit > Undo** and **Redo** (Ctrl+Z, Ctrl+Y) take back and make again the edits of the open movie, including the
  ones loaded from the edit file. A new edit ends the redo, and opening another movie starts its list from the edit
  file.
- A *Tools* menu lists the actions other code added for the Flash source (`uimodel/sources.py`).

## Frames, checks and the comparison

The movie is also placed into the shared draw list (`flashui/fireplace.py`), the one the other UI pages draw, check and
compare.

- **Frames.** The *Frame* box in the status bar lists the frames of the stage, with the frame labels each starts.
  - Frame 1 is the preview as before.
  - A later frame is drawn by the shared canvas.
  - A selected element is always drawn at its first frame.
- **What the shared canvas does differently from the preview.**
  - A placement with the `visible` flag off is not drawn.
  - A picture the game has no file for is the canvas' flat stand-in, not the crossed box.
  - A white base picture the code colours is drawn as it is, not tinted.
  - A blend mode other than multiply and add draws as normal and is named in the checks.
  - Shapes and masks are rasterised at the size they are drawn at.
- **Checks.** The *Layout checks* dock lists the shared checks over the shown frame: the notes above, a text wider than
  its box and a picture past the stage. After them come the source's own checks of the movie (`flashui/firechecks.py`):
  - a picture the install has no file for;
  - a picture, or the stage, larger than 8,192 pixels (the preview draws no larger);
  - a text that names a font id the movie has no descriptor for;
  - a frame label that two frames of one timeline share;
  - a data field a screen's `UpdateGameData` reads that neither it nor a class it extends carries as a data slot.
- **The first frame.** It stays the preview's own picture (`uirender`), the later frames and the checks use the shared
  canvas; the mix is deliberate, so that the first frame is the picture it always was.
- **Compare with a screenshot...** draws the shown frame at the screenshot's height and judges each depth that draws
  something on the pixels its pictures cover (`uicore/pixelcompare`). A screenshot that is not the stage's shape is
  refused.
- **Timeline.** The *Timeline* dock, tabbed with the checks, shows the selected element's tracks as rows of keys (the
  movie's depths that move or fade between frames). It is read only; picking a key says its time, value and curve.
- **In the neutral view** (`flashui/docfacade.py`): a frame label is a state, a depth whose position or alpha changes
  between frames is a track of held keys, and the code's data fields and events are slots (`firestates.py`).

Every change goes into the **edit file** (JSON: the edits per movie, the replacing files by game path, the icons),
never into the game's files. A build applies it to the game's originals each time. A game text is the one exception:
it is a line of the project's text edits ("Game texts and game data", below).

## Game texts and game data

A movie's own text fields hold stand-in texts (`Text`, `asdfasdfg`, `200,000`). What the player reads comes from the
game: a component of the movie names a **text id**, and the game puts the text of that id into it. The game also hands
each screen an object of **data fields** (`GetData`). The editor reads both from the installed game when a movie is
opened, and only what that movie needs. The file facts are in
[`../formats/anno2205-ui-format.md`](../formats/anno2205-ui-format.md), "Texts, text tags and a screen's data".

### What is read, and when

| What | From | When |
|---|---|---|
| The text ids a movie names: the `localizationId`, `defaultLocalizationID` and `tooltipGUID` of the instances its own timelines place | the movie's code | when the movie opens |
| The data fields of the movie's screens: name, type and the default a generated frame sets | the menu controller's movie `ui_release.feu` (its screen table and screen classes) | with the first movie of an install |
| The texts of those ids, and of the ids they insert with `[GUIDNAME <id>]` | `data/config/gui/texts_<language>.xml` | when the movie opens, and again when the language changes |
| The text tags and the colour names | `data/config/game/datasets.xml` (the data sets `Tags` and `GUIColors`) | with the first movie of an install |
| Which other movies name a text id | every movie's code | once per installed build, after the first movie has opened |

- **Off the window's thread.** The movie's tree and picture show at once, with the stand-in texts. The status bar says
  what is being read. When the texts are there, the picture is drawn again with them.
- **Only the wanted entries.** A language's file is one entry of an archive, so it is copied once to the Toolbox's
  folder for that build of the game, with an index of where each entry lies. From then on only the wanted entries are
  read from the copy, by their place. Nothing else of the file is decoded.
- **Kept.** What a movie names, the screens' data fields and the index of a language are kept for the installed build.
  A second opening of a movie reads its code no more. A game update is another build: everything is read anew, and
  the old build's files stay until the Toolbox's cache is cleaned.
- **The other movies.** Looking through all 89 movies takes about half a minute. It runs in the background once per
  build, and the status bar counts the movies. Until it is done, a text says "the other movies are still being looked
  through" where it would name them.
- **Without an install, or without an entry.** A folder that is no Anno 2205 install opens no movie, as before. A text
  id the language's file has no entry for keeps the stand-in text of its field, and the *Game data* dock lists the id
  as missing. A language file that cannot be read is said in the status bar, and the movie shows as before.

### The language

The **language box** in the status bar lists the six languages of the install (English, French, German, Polish,
Russian and Spanish). The choice is kept in the Toolbox's settings, and by the editor itself when it runs alone. It
is the language of the texts on the stage and of the text an edit writes.

### On the stage

- An instance that names a text id shows that text in its text fields: the project's line where the project has one,
  else the game's. The preview draws one style per field, so a text's markup (`<font ...>`, `<br />`) is not drawn: a
  line break breaks the line, the other tags are left out.
- **Placeholders are filled.** A text tag (`[GUIDNAME 1000157]`, `[NOTIFICATION_CHARACTER_NAME]`) is drawn as what
  the game would put there:

  | Tag | Drawn as |
  |---|---|
  | `[GUIDNAME <id>]` | the text of that id, from the same language file |
  | every other tag | a sample by the tag's name: a number for an amount, a count, a level, a price or a time; `Name` for a name, an object, a session or a product; the tag's own words otherwise |

  The samples are the editor's, not the game's. The game fills these tags from the running game (the selected object,
  the quest, the key bindings), which no file holds.
- **View > Show placeholders** draws the text as it is written instead, each placeholder as a marked token.
- The first frame shows the texts. A later frame is drawn by the shared canvas, which shows the fields' own texts.

### Editing a game text

- **On the stage:** double-click a text field. Where its instance names a text id, the editor over the field holds
  that game text, as written, and the line under it says what the edit writes: `Text <id>, <language>, shown in every
  place that uses it`, and the other movies that name the id. Enter commits a one-line field, Ctrl+Enter a wrapping
  one, Esc cancels and a click outside commits. A field whose instance names no text id is the movie's own text, as
  before.
- **In the properties:** an element that names a text id, and a row picked in the *Game data* dock, show the section
  **Game text**: the id and the language, where else the id is used, the text, *Insert placeholder*, what is wrong
  with the text, *Apply*, *Revert to the game's text* and *Open in Texts*.
- **It is the game's text entry that changes, not a copy in the movie.** One entry can be shown in many places, so the
  note names them before the edit is applied: the other movies that name the id, and how many other texts insert it
  with `[GUIDNAME <id>]`. Places outside the interface's movies (a quest, a notification) are not known to the
  editor, and the note says so.
- **Where the edit goes.** It is a line of the project's text edits (`text-edits/anno2205.json`), the same file the
  Texts app keeps ([`text-editor.md`](text-editor.md), "Lines other apps write"). The Texts app shows the line at
  once, and a line written there shows on the stage at once. The project's build writes the language's whole
  `texts_<language>.xml` with the line in place. The game's archives are never written.
- **Only in a project for Anno 2205.** A project builds the texts of its own game, so a line of 2205's texts in
  another game's project would be kept and never built. With such a project open, or with none, the editor does not
  save the line and writes nothing into `text-edits/`:
  - a double-click on the stage opens no editor; the status bar says why, and the properties show the text;
  - the section **Game text** shows the text read-only, with the reason in its note and the buttons *New project...*
    and *Open project...* beside it. They are the Project window's own *New* and *Open*, and the new project is
    made for Anno 2205. There is no dialog in the way;
  - the texts on the stage, the filled and the written placeholders, the *Game data* dock and *Open in Texts* work as
    with a 2205 project;
  - lines an older `text-edits/anno2205.json` of such a project holds are not shown and not changed.

  With a 2205 project open the edit is saved as described above.
- **Undo and redo** take the line back and write it again. They are steps of the open movie's undo list, and they do
  not mark the movie's edit file as changed.
- **Alone in a window of its own** the editor has no Texts app to keep the line. The texts are shown, and an edit says
  that it needs the Toolbox's window.

### Placeholders while editing

The rules are the Toolbox's own for every app ([`text-editor.md`](text-editor.md), "Placeholders"):

- A placeholder is one token. Backspace and Delete take it away whole, the arrow keys step over it, and typing inside
  one is not possible.
- *Insert placeholder* offers the tags of the text itself first (the game's text of the id and its English text),
  then every tag of the game's data set `Tags` with its description. A screen's data fields are not offered: the game
  fills the tags, and no code of a movie puts a data field into a text, so a data field is no placeholder of a text.
- A note, never a dialog, says what is wrong:
  - a placeholder the game's text has is gone (the game would show the wrong thing);
  - a tag is in no text of the id and not in the data set `Tags`;
  - a `[GUI_COLOR <name>]` names a colour the data set `GUIColors` lacks;
  - a `[` or a `{` has no partner.

  The edit is written all the same.
- A language other than English is checked against the English text of the id: the same placeholders, in any order.

### The game data

The **Game data** dock, tabbed with the checks, has two lists:

- **Texts**: every text id the movie names, with the instance that names it, what it is used for (the text, the
  default text or the tooltip) and its text in the chosen language. Picking a row shows the text in the properties.
- **Data fields**: the fields the movie's screens read from the game, with the type the generated frame converts to,
  the default the frame sets before the first data and the class that reads it. A default that is a text id shows its
  text. The list is read only: the values are the running game's, and no file of the game sets them. A field that
  only a screen's own code reads has no type and no default in the files.

## The commands

| Command | Does |
|---|---|
| `list` | the movies, with their texts, images and fonts counted |
| `info <movie> [--strings]` | a movie's stage, fonts, images, texts, code blocks (and their string constants) |
| `extract <movie> --to <folder>` | the movie, its re-signed copy for a Flash tool (`.swf`) and the pictures it names |
| `export-images --to <folder> [--movie <m>]... [--all-movies] [--pictures] [--atlases] [--shared] [--picture <ref>]...` | the window's picture export, for batch runs (see the note below the table) |
| `to-swf <in> <out>`, `from-swf <in> <out>` | re-sign for a Flash tool and back (`from-swf` also unpacks a zlib-compressed `CWS` save and checks the result reads) |
| `set <edits.json> text <movie> <text> --id <n>` | a text field's starting text into the edit file (`font <movie> <file> --id <n>` likewise) |
| `set <edits.json> picture <game path> <png>` | a picture replaced (its texture and size follow in the build) |
| `set <edits.json> icon <atlas name> <png>` | an atlas icon replaced, same size (`.\PNGs\icons\icon_zoom.png`) |
| `set <edits.json> movie <movie> <file>` | a whole movie replaced by one saved from a Flash tool |
| `build <edits.json> --out <folder> [--loose]` | the changed files into `<folder>/anno2205-flash-ui/` in the game's layout (`maindata/flash-ui.rda` and `maindata/file.db`), or as loose files |
| `install --out <folder>`, `uninstall --out <folder>` | put the build into the game (the replaced `file.db` kept in `<folder>/anno2205-flash-ui-kept/`) and take it out |

`<movie>` is `title_screen`, `title_screen.feu` or `data/ui/title_screen.feu`.

`export-images` exports a movie's pictures, every movie's, the shared pictures, the atlas icons (`--shared` = both) or
one picture by game path or name. It writes PNG files and `index.csv` / `index.json`.

## What the preview cannot draw

The preview draws what the movie itself fixes. Some pictures get their look from the game at run time, and the
preview shows them as a marked stand-in, never as a plain white box. The reason is in the status line and in the
preview's tooltip whenever one is on screen. Counted on the Anno 2205 install, 89 movies, first frames:

| Shown as | Why | Draws | Movies |
|---|---|---|---|
| tinted 2205's panel blue-grey (its own shading kept; the tooltip says it is a placeholder) | a white or light-grey base (`color_base_light`, `color_gradient`, `Tile_white`: the `color_*` bases of the colour scheme) that the code colours at run time (`ColorManager`, `SetTint`) | 2,303 | 63 |
| grey square with hatching and a cross | `rtt_*` pictures, which the game renders live from its 3D scene (portraits, the minimap) | 28 | 18 |
| hatched grey box with a red cross | a picture the install has no file for (the status line names the first) | 2 | 2 |

The preview applies the whole colour transform (multiplier and offset, through nested sprites). It clips masked depths
and composes the blend modes Qt has. It draws a clipped bitmap once with its edge pixels beyond it. What remains white
is a real white picture: 25 draws in two movies (`minimap`, `economic_espionage`: the minimap's dots and a filled
circle, which the code also colours).

Still not drawn the way the game does:
- filters (a placement's filter list needs the GPU; the reason appears if one is used, none is in the 2205 movies);
- blend modes Qt lacks (named in the status line);
- the colours the code sets.

The preview cannot know those, so a swatch has no colour of its own here.

Note: counted. Before the preview applied the whole transform, 2,246 draws in 63 movies came out as
plain white or near-white squares. Nearly all came from the bases above (the rest from a few more white pictures),
because the preview applied a colour transform's alpha only.

## Changing the code with a Flash tool

1. `extract <movie> --to work` (or the window's export) gives `work/<movie>.swf`.
2. Open it in a Flash decompiler that edits ActionScript 3 (JPEXS Free Flash Decompiler does), change the code and
   save. The game's own tags show as unknown tags there: leave them in place.
3. Run `set edits.json movie <movie> work/<movie>.swf` (or *Replace movie from a Flash tool*), then build. The build
   re-signs the movie. The window drops the edits that were recorded for that movie before, since they were made on
   the old one.

## How the game gets the files, and what it must confirm

The build appends our archive to the game's archive index and points the changed files' entries at it, in the same way
the island editor does for 2205's maps (format doc, "Getting a changed file into the game"). Install keeps the replaced
index, and uninstall gives it back. If the island editor's map edits are installed too, take them out in the reverse
order.

These points are not confirmed in the game yet:

- the game starts with the changed index and draws a changed movie, picture or icon;
- a picture of another size is drawn at its new size (the movies and `pngsizes.dat` are updated);
- a movie saved from a Flash tool runs;
- the launcher's file check may put the original `file.db` back: install again after a repair.

Note: the editor was written, and the list above is as of that date.

## Language

The Flash UI editor's windows are in English or German. Choose the language in the settings (General page,
"Language"). It applies the next time the app starts. Game data (asset and file names, the games' own texts) is shown
as the game has it. The language of the game's texts on the stage is a choice of its own, the language box in the
status bar. See [the suite's guide](../start/suite.md#language).

Next: [The mod manager: a user's guide](mod-manager.md). See also: [Anno 2205's UI movies (`.feu`) and the files around them](../formats/anno2205-ui-format.md), [Fire movies (`.feu`): the format sheet](../formats/anno2205-fire-movie-format.md), [Fire runtime: how Anno 2205 plays its interface](../formats/anno2205-fire-runtime.md).
