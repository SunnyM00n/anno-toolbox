# Anno 2205's UI movies (`.feu`) and the files around them

This page is written from the shipped files of an installed Anno 2205 (all patches): the 89 movies of `data/ui/`, their
pictures, atlases, fonts and tables. The readers in `src/annotoolbox/formats/` (`feuread.py`, `feuwrite.py`,
`feuedit.py`, `feushape.py`, `feuabc.py`, `feuassets.py`) read and write back every movie and every table named here byte
for byte. The test `tests/formats/test_feu.py` runs over the install when `ANNO2205_DIR` names it. **None
of this is seen in the game yet**: a passing round trip proves the file format, not that the game loads a changed file. The
guide to the editor built on it is [`../apps/flash-ui-editor.md`](../apps/flash-ui-editor.md).

## The files of the UI

| Files | What |
|---|---|
| `data/ui/*.feu` (89) | the movies, one per screen or popup (`title_screen`, `options_audio`, `construction_menu`, `objectmenus` ...). The game starts with `ui_epilepsy_warning.feu`, then `ui_release.feu`, which load the others |
| `data/ui/extractedfirefiles/**/*.png` + `*_0.dds` (1,673 each) | the pictures the movies name, each with its texture (below) |
| `data/ui/blobs/*.bfd` + `.png` + `_0.dds` (6) | image atlases: the icon pictures packed into one picture, with a table of where each sits |
| `data/ui/*.ffd` + `*_1.png` + `*_1_0.dds` (7) | the fonts: Roboto in five weights, Arial, a Chinese font; a descriptor and its glyph picture |
| `data/ui/pngsizes.dat` | the size of every UI picture, read before a movie draws |
| `data/ui/*.dep.xml` (13) | for some movies, the textures and fonts they load |
| `data/ui/*.tfo` (2) | texture settings (the engine's texture info format: `<TextureInfo><Format>28</>...`, format 28 being 8-bit RGBA) |
| `data/ui/chromium/` | HTML pages for the world market's graph (shown by the game's embedded browser, not Flash) |

**Fire movies.** The `.feu` movies are files of the "Fire" interface system. Two things show it: the `UEF` signature
below, and the `ExtractedFireFiles` folder that the pictures' source paths start with. Fire is Flash-based, not
Scaleform, and Anno 2205 is the only game that uses it. Anno 1800's interface is Phoenix, one generation before Anno
117's. A movie is a package of many screens (a screen is a class plus its library sprite), not one screen.

## The container

A `.feu` is an **uncompressed Flash movie** (SWF) whose signature is `UEF` where Flash has `FWS`:

```
"UEF"  u8 version (12 in 19 movies, 15 in 70)  u32 file length (= the file's size)
RECT stage (1920 x 1080 in 66 movies; popups and bars smaller)  u16 frame rate (8.8)  u16 frame count (1)
tags: u16 (code << 6 | length), length 0x3F -> a u32 length follows; the last tag is End (0)
```

It isn't compressed (no `CWS` / `ZWS`) and **not Scaleform GFx**: no `GFX` / `CFX` signature and none of GFx's tags
(1000 and up). The tags are the standard ones plus five of the game's own exporter (next section). These standard
tags were found, with their count over all movies: `FileAttributes` 89 (`0x08`: ActionScript 3), `SetBackgroundColor` 89,
`DefineSceneAndFrameLabelData` 87, `DefineShape` 1,386, `DefineShape3` 5, `DefineShape4` 2, `DefineEditText` 733,
`DefineSprite` 3,607 (with `PlaceObject2`, `PlaceObject3`, `RemoveObject2`, `FrameLabel` and `ShowFrame` inside),
`DefineScalingGrid` 410, `PlaceObject2` / `PlaceObject3`, `FrameLabel` 3, `EnableDebugger2` 3, `ScriptLimits` 2,
`DoABC` 82, `SymbolClass` 82. A movie holds **no picture and no font of its own**: there is no `DefineBits*` and no
`DefineFont*`. Both come from the game's files through the game's tags.

`PlaceObject3` sets its "has image" bit when it places one of the game's images directly. Unlike the Flash
specification's reading of that bit, no class name follows it in these files (the name is there only with "has class
name").

## The game's tags

| Code | Name used here | Layout | Count |
|---|---|---|---|
| 249 | exporter version | u32, always 2 (the second tag of every movie) | 89 |
| 251 | font reference | u16 font ID; string font file (`Roboto_Light_Default.ffd`); string family name (`Roboto Light`); u8 flags (128 = bold, on the two bold references; the rest 0); u16 count; count x (string language, string font file) - all English only | 186 |
| 246 | external image | u16 character ID; u16 width; u16 height; string path below `data/ui/` (`ExtractedFireFiles\pngs\UIAssets\x.png`); u8 flag (0, 1 on a few hundred); u16 atlas index (always 0 here; the reader's `flags` is the flag byte and the index's low byte, its `extra` the index's high byte) | 1,878 |
| 243 | atlas image | as 246, then a string: the name of the atlas entry (`.\PNGs\icons\icon_zoom.png`, the same as the path); flags 1 | 1,160 |
| 244 | image atlas | string table (`.\blobs\others2.bfd`); string picture (`.\blobs\others2.png`) | 7 |

Strings are NUL-terminated. The width and height of an external image are its picture's size in pixels (all 503
pictures checked). A text field's font ID (`DefineEditText`) names a font reference. An external image is used in
two ways: as the picture of a shape's bitmap fill (1,377 fills, all of them clipped, 1,373 unsmoothed) or placed
directly by `PlaceObject3`. Atlas images (243) are only in `icon_library.feu` and `icon_library2.feu`. The code selects
the icons from there by name.

## From a movie's name to a game file

- **Picture**: lower case, `\` to `/`, a leading `.\` and any `PNGs` folder dropped, below `data/ui/`:
  `ExtractedFireFiles\pngs\UIAssets\Button_Up.png` is `data/ui/extractedfirefiles/uiassets/button_up.png`. All but two
  of the 1,878 names resolve (`dev_playground.feu`'s `color_grey_light_3.png` and `menu_popup.feu`'s
  `dark_overlay.png` have no file). For `color_grey_light_3.png` there is no file of that name in any folder or case
  (only `color_grey_dark_1..3` and `color_base_light_3`), no atlas entry and no size-table record. Only
  `dev_playground.feu` names it, so it is shipped missing, and the export index lists it as missing (checked).
- **Texture**: beside each picture `<name>_0.dds`, a DDS of 32-bit RGBA pixels (masks R `0xFF`, G `0xFF00`, B
  `0xFF0000`, A `0xFF000000`; header flags `0x2100F`, depth 1, one level, caps `0x1000`). Its pixels are the PNG's: of
  the first 301 pictures, 299 textures are byte for byte what `feuassets.rgba_dds` writes from the PNG (two differ by
  one step of colour). Which of the two the game draws isn't known. A replaced picture gets both.
- **Size table** `pngsizes.dat`: 908 records of 268 bytes - char[260] path (NUL-padded, the original case,
  `data/ui/...`), u32 width, u32 height. 878 match their PNG; 30 name pictures the game doesn't ship.
- **Atlas table** `.bfd`: u8 version (1), u16 count, then per entry: string name, u16 width, u16 height, six float32
  `a, b, c, d, tx, ty` with `a = 20 * W / width`, `d = 20 * H / height` (W x H the atlas picture), `b = c = 0`,
  `tx = -20 * x`, `ty = -20 * y` (x, y the entry's top-left pixel; the packer leaves one pixel between entries). All
  six tables round trip; every entry lies inside its picture.
  - **A turned entry.** The packer may turn an image a quarter clockwise. One entry of 1,165 is turned in the
    shipped game: `icon_industry_energy_3d.png` in `others1`.
  - **Its matrix.** It has `a = d = 0`, `b = -20 * W / width`, `c = 20 * H / height`.
  - **How to read it.** In atlas pixels every entry reads `shape = 20 * turn * pixel + (tx, ty)`, with `turn` the
    signs of `a, b, c, d`. The image's x then runs down the atlas from row `-tx / 20`, and its y runs leftwards from
    column `ty / 20 - 1`. The 122 x 128 icon takes columns 775 to 902 and rows 131 to 252.
  - **Code.** `feuassets.SAtlasEntry.quarter_turns`, `.footprint`, `cut` and `turned` read and place it.
- **Font**: `data/ui/<file in lower case>`; its glyphs `<name>_1.png` / `_1_0.dds` are a distance-field picture. The
  `.ffd` descriptor is read whole (`formats/ffdread.py`; "Font descriptors" below).
- **Dependency list** `.dep.xml`: `<Dependencies>` with `<Texture FileId="extractedfirefiles\pngs\...png" />` per
  picture and `<Language Name="English"><FontDescriptor FileId="roboto_default.ffd"><Texture FileId="roboto_default_1.png"
  /></FontDescriptor></Language>`. Only 13 movies have one (`ui_release.dep.xml` is empty), so the game doesn't need
  it to load a movie. It is left as it is.

## Font descriptors

Read from the 2205 install. The game draws text from a **glyph picture per
font**, not from outlines: no movie holds a `DefineFont` tag, a font reference (tag 251) names a descriptor, and the
descriptor names the picture. Seven descriptors ship in `data/ui/`: `roboto_default`, `roboto_light_default`,
`roboto_medium_default`, `roboto_thin_default`, `roboto_bold_default`, `arial_default` and `dfyuanw3-gb_default` (a
Chinese font). Of the 733 text fields in the 89 movies, 569 use Roboto Light, 63 Roboto Thin, 50 Roboto Medium, 49
Roboto, one Arial and one the Chinese font; none uses Bold (read from the movies).

**A `.ffd`** (about 11 KB), little endian, read by `ffdread.read` (all seven descriptors, the bold placeholder included).
In short:

| Part | Content |
|---|---|
| header | u8 version (9), u16 em size in twips (9600 for the Roboto weights), u8 picture count, u16 glyph count, u16 n and n bytes (a hash, not used) |
| font tag | u32 length and a complete Flash `DefineFont3` body: the family name, the code table, the ascent, descent and leading, the **advance widths** (1/20480 em) and a kerning count (0) |
| pictures | the glyph picture's file name (`Roboto_Light_Default_1.png`) |
| glyphs | per glyph 27 bytes: u16 character, u8 picture page, four float32 (the glyph's rectangle in the picture: left, top, right, bottom, 0 to 1), four i16 (x, y, width, height in pixels at an em of 480; the game takes 2 off x and y) |
| end | a u16: 1 on the three Roboto weights the runtime's distance-field table names, else 0 |

The pictures are 1024 x 1024 (Roboto Thin 1024 x 2048) RGBA files with a signed distance field. `roboto_bold_default`
is a **placeholder**: its font tag holds three glyphs (`a`, `o`, `r`) and its picture is 64 x 64; no movie uses it.
The layout is settled from the font tag inside the file. This replaces the earlier reading of this section (the units of the
four numbers, and advances and kerning as "not decoded"). What a text looks like when set from the
advances and drawn from the pictures isn't compared with the game. The preview still draws from TrueType Roboto (below).

**The TrueType files the install does ship.** `data/ui/chromium/roboto-light.ttf` and `roboto-regular.ttf` (for the
game's embedded browser) carry the same family name as the descriptors (Roboto). They are taken as the faces the pictures
were made from (inferred: the glyphs aren't compared). The preview draws a Roboto reference with them: Light at weight
300, Regular at 400. Roboto Medium, Thin and Bold have no file, so the preview draws them in the nearest shipped weight
(Thin as Light, Medium as Regular, Bold as Regular made bold by Qt) and says so. Arial and the Chinese font have no file
either, so the system's font stands in, and the preview says so.

## ActionScript and how a movie talks to the game

The code is ActionScript 3 byte code (`DoABC`, version 46.16) and is most of every file: 65.3 MB of the 66.2 MB the
89 movies weigh, because the whole component library is compiled into each movie. Any Flash decompiler reads it once
the movie is re-signed `FWS` (below). Read that way:

- **Frames**: each screen's class derives from a generated base in the package `toolone.GeneratedFrames`
  (`TitleScreenFrameBase`, `GlobalbarFrameBase` ...) over `menu.BaseMenu`. The frame's name is its class name.
- **Data in**: `ExternalInterface.call(<frame name>, "GetData")` returns the object the movie lays out (**5,982** call
  sites in the 82 code blocks, because each carries the whole library; 97 in the menu controller's own movie). The game
  asks a frame to redraw through its `Invalidate` method.
- **Actions out**: `ExternalInterface.call(<frame name>, "<method>", ...)`, such as `OnBackClicked`, `OnTabClicked`,
  `OnSelectSession` and `OnCloseButtonClicked`. Shared services are called by name: `Common` (`playSound`, `ASSERT`,
  `DEBUGMENU`), `CursorManager` (`setCursor`), `TooltipManager` and `Clipboard`. A movie can only call what the game's
  side of that frame answers.
- **Texts**: the text fields' starting texts are placeholders (`Text`, `Lorem ipsum ...`, `100`). What the player
  reads is set by the code from the game's data, so a label is usually changed in the game's text files, not in a
  movie.
- The library: `fire.*` (the Flash player's own components and events), `components.*`, `menu.*`, `utils.*` and
  `toolone.*` (generated enums and frames). `SymbolClass` binds the movie's sprites to these classes.

`feuabc` reads the byte code's constant pool and changes its strings (the code refers to a string by its number, so a
longer or shorter string moves nothing else). Changing the code itself is a Flash tool's work.

## Texts, text tags and a screen's data

### The text files

- `data/config/gui/texts_<language>.xml` holds a language's texts: `english`, `french`, `german`, `polish`, `russian`
  and `spanish`. Each has the same 17,383 entries. `texts_master.xml` (the English master) and `texts_frenglisch.xml`
  (1,578 entries) aren't a language of the game.
- The file is UTF-8 without a signature, with CRLF line ends, 2.1 to 2.6 MB:

  ```
  <TextExport>
    <Texts>
      <Text>
        <GUID>105203</GUID>
        <Text>Goods Overview</Text>
      </Text>
  ```

- An entry's key is its `GUID`, a positive number. An object's name is the entry whose number is the object's GUID.
- The text is escaped XML: `&lt;`, `&gt;` and `&amp;`. Markup is therefore stored escaped
  (`&lt;font [GUI_COLOR GreyLight1]&gt;...&lt;/font&gt;`). The tags found are `font` (299 pairs), `br` (85), `img` (15),
  `li` (10 pairs) and `u` (1 pair).

### How a movie names a text

| Where | What | On the install |
|---|---|---|
| a placed component's parameter `localizationId` (a string of digits, `''` for none) | the text the component shows | 307 instances of the movies' own timelines |
| its parameter `defaultLocalizationID` | the text a drop-down shows with nothing chosen | 3 |
| its parameter `tooltipGUID` (a number, `0` for none) | the tooltip | 44 |
| a default a generated frame's `Create` sets (`Set_LoadingTitle('100115')`, `Set_ProfileSelectionTooltip(102662)`) | the text of a data field until the game sends one | 15 of the frames set defaults |
| a field of the data the game sends | a text the game has already looked up | every screen |

- The parameters are set in the `__setProp_<instance>_...` methods of the class a timeline belongs to, and
  `SymbolClass` binds that class to its sprite (the main timeline is ID 0). An instance is the placement of that name
  on that timeline.
- The 89 movies' own timelines name 245 different text IDs this way, in 54 movies; 244 of them have an entry in the
  English file. They name 23 different tooltip IDs, of which 17 have an entry. `corporation_creation.feu` names the
  most, 51.
- A text field's own text is never a text ID, and no text field of the movies names a variable.
- The code holds no placeholder of its own: no string constant of the menu controller's movie has the shape of one
  (`%s`, `{0}`, `[TAG]`).

### Text tags (placeholders)

A text holds **tags** in square brackets, which the game replaces before it shows the text. 3,188 of the 17,383
English entries hold at least one, 3,725 tags in all.

| Form | Example | Count | Meaning |
|---|---|---|---|
| `[TAG]` | `[NOTIFICATION_CHARACTER_NAME]` | 1,625 | a value of the running game |
| `[TAG <number>]` | `[GUIDNAME 1000157]`, `[MINIMAPDOT_COLOR 2001947]`, `[INLINE_ICON 2001001]` | 1,919 | the number is an object's GUID, an index or an amount |
| `[TAG <word>]` | `[GUI_COLOR OrangeHighlight]` | 118 | the word is a name of a data set |
| `[TAG <call>]` | `[KEYBINDING session.selectNextObject(False)]` | 60 | the call names a command |
| other | `[NEEDS_LOGISTIC_BASE_VALUE -1 -1]`, `[Hums to himself]` | 3 | two arguments; a stage direction of a spoken line |

- **The tags are a data set.** `data/config/game/datasets.xml`, group `TextTags`, data set `Tags` ("Tags used in text
  strings. The tags are substituted by their current value"), lists 482 names, 215 of them with a `Description`
  (`GUIDNAME`: "Name of an object with the given GUID"; `KEYBINDING`: "display the name of the key corresponding to
  this function"; `GUI_COLOR`: "Replaces the gui colour name with the color=\"#<COLOR_CODE>\""). The English texts use
  475 different tag names, 449 of them from the data set. The other 26 are stage directions of spoken lines (`Sigh`,
  `Hums`), test texts (`DUMMYTAG`) and a few names the data set lacks (`PlayerName`, `TRADE_ITEM_PRICE`).
- **What the files resolve.** `[GUIDNAME <id>]` is the text of that ID (1,701 uses; `[GUIDNAME 1000157]` is
  "Warehouse"). `[GUI_COLOR <name>]` names one of the 45 colours of the data set `GUIColors`, in the order of the
  interface's colour table; it stands inside a `font` tag and becomes its `color="#..."` (8 names are used).
- **What only the running game resolves.** Every tag without an argument (the selected object, the quest, the
  notification, a counter), `[KEYBINDING ...]` (`data/config/game/shortcuts.txt` binds nothing: the keys are the
  game's own defaults and the player's settings), `[MINIMAPDOT_COLOR <guid>]` and `[INLINE_ICON <guid>]` (they need
  the object's asset) and the tags with an index (`[SHIP_REPAIR_TIMER_VALUE 1]`).
- **Other forms.** One entry holds a date pattern (`%d.%m. %H:%M`, ID 108979). No entry holds a `{0}` or a `%s`.
- **The translations keep the tags.** Of the 17,383 entries, 16 German, 15 French and 17 Russian ones hold other tags
  than the English entry (a shipped English text with a broken tag, ID 114801; a key binding that differs, ID 103031).

### A screen's data

- The menu controller's movie `ui_release.feu` carries every screen class once, and its screen table says which
  screen classes a movie file holds (80 rows).
- A **generated frame** (`toolone.GeneratedFrames.<Frame>FrameBase`) names each data field, the type it converts the
  field to (`Boolean`, `int`, `Number`, `String`, `Object`) and, in `Create`, a default: `false`, `0`, `''`, an icon's
  name or a text ID. 15 frames set defaults.
- A screen's own `UpdateGameData` reads further fields straight off the data. The files give those a name only.
- No file of the game holds a field's value: the values are the running game's. The defaults are compiled into the
  movie, so changing one is a change of the code.

## Editing, by the format

`feuedit` changes the following, each in its own tag, and leaves everything else as stored:

- a text field's starting text and colour;
- a placement's position;
- an external image's path or size;
- a font reference's file;
- a string constant of the code.

The edit file of the Flash UI app (`flashui/uiproject.py`, JSON) keeps those per movie, plus whole files:

- a movie saved by a Flash tool;
- a replaced picture (any size: every movie that names it, and `pngsizes.dat`, get the new size);
- an atlas icon (the same size: pasted into the atlas picture, the table unchanged).

A build applies the edit file to the game's own files every time. Three things aren't possible yet: a new picture or file
(the archive index has no entry for it; see below), a new font (the `.ffd` is only partly decoded) and a different atlas
layout.

## Getting a changed file into the game

2205 has no mod folder. The game finds every file through its archive index `maindata/file.db`
([`anno2205-map-format.md`](anno2205-map-format.md), "How the game finds a map", has the index and its rules). So a
changed UI file reaches the game the way a changed map does. The files go into an archive of the Toolbox's own,
`maindata/flash-ui.rda` (stored, flags 0, as the game keeps its UI files). The archive is appended to the index's
archive list, and the files' entries point into it (`othergames/ui2205.py`).

The Islands app's map archive works the same way, and both go through one delivery (`othergames/delivery2205.py`). The
Toolbox keeps the game's own index once, outside the workspace, and takes a fresh copy whenever the index in the game
isn't the Toolbox's. The index in the game is always that copy, pointed at every Toolbox archive that is installed. So
the UI and the maps install and uninstall in any order. The launcher's file check would repair `file.db`, and the next
install then keeps the repaired one.

The other way goes by the game's file rules: with `FileSystem.PreferLocalFiles` set in `engine.ini`, a loose file wins
over the archive's (`flashui build --loose` writes the files as a loose tree). Where the game looks
for loose files isn't checked.

## Tools in public

- **JPEXS Free Flash Decompiler** (FFDec 26.4.0, tried): it refuses a `.feu` ("wrong signature"). Re-signed
  `FWS`, it reads every tag, keeps the game's tags as unknown tags, decompiles the ActionScript (the title screen: 379
  classes) and lists the texts. It shows no picture or font, because they aren't in the file, so shapes draw without
  their pictures. Its XML round trip wrote the title screen back one byte shorter, and what it saves is signed `FWS`. Its
  GFx support (Scaleform's tags) doesn't apply, because the game's tags have other numbers and layouts.
- **Scaleform's own tools** are never public, and the files aren't GFx.
- **Anno 2205 community tools**: the RDA Explorer forks extract the archives. No public tool is known for the movies,
  the game's tags, the atlases, the size table or for loading a changed UI file.

So the existing tools edit the code of a re-signed movie and nothing more. The Flash UI editor covers the rest: the
game's tags, the pictures, atlases, fonts and size table, re-signing both ways, the edit file and the build into the
game's archive layout.

## The preview

The editor draws a movie's first frame (or one sprite's) with Qt. It draws these:

- placements by depth, with their matrix and alpha;
- shapes as filled outlines (solid, gradients, the game's pictures; a clipped bitmap once, its edge pixels beyond);
- directly placed images;
- colour transforms (multiplier and offset, composed through nested sprites);
- masks (clip depths);
- the blend modes Qt composes (multiply, screen, lighten, darken, difference, add, overlay, hard light);
- text fields in the game's own Roboto files where the install ships them ("Font descriptors"), else in the system font
  of the family the reference names.

The preview leaves out filters, scale-9 grids and the `.ffd` glyph pictures. The shared drawing that the other UI pages
use draws a later frame, honouring the `PlaceObject3` visibility flag. The frame labels are the movie's states, the
depths that move or fade between frames are its tracks, and the code's data fields and events are its data slots. The
preview keeps its own picture for the first frame, and the shared drawing does the later frames and the checks, so the
two can differ in small ways (the Flash editor's sheet, "Frames, checks and the comparison", lists them).

The preview also leaves out everything the code builds at run time (most lists and values, and the colours it sets on the
`color_*` bases). So a screen looks emptier than in the game.
[`../apps/flash-ui-editor.md`](../apps/flash-ui-editor.md#what-the-preview-cannot-draw) says what the preview shows in
place of what it can't draw.

## Limits on damaged files

The readers refuse what a damaged file would otherwise make them do, with an error that says what is wrong.

- **Tags.** These raise `CFeuError`: a tag header or length that is cut off, a tag that runs past the end of the file, a
  header whose length differs from the file's, and a signature that isn't a movie's. A timeline that moves or removes a
  depth while it is empty, or places one without a character, raises `CFeuError` for that frame.
- **Byte code.** A table or method body that doesn't fit the byte code, a multiname or trait kind the reader doesn't
  know, and bytes after the last method body raise `CFeuError`. A variable-length number (LEB128) of more than 10 bytes
  raises `ValueError`; bytes that end inside one raise `IndexError`. The byte code's own numbers (`u30`) stop at five
  bytes, and `CReader` raises `CFeuError` for bytes that end inside one. A constant index outside the pool (a name, a
  namespace, a trait name) raises `CFeuError` too, not `IndexError`. A generic type name that contains itself stops at
  `MAX_TYPE_DEPTH` (8) levels and shows `MAX_TYPE_ARGUMENTS` (4) arguments. Both are **[M]**: the 82 byte code blocks of
  2205's movies (measured read-only on the installed games) nest generic types 2 deep and give them 1 argument, so the
  limits are 4 times that.
- **Font descriptors.** A descriptor that is cut off, longer than the format allows, of another version, whose picture
  name has no end, whose font tag runs past the end or whose glyph records don't fill the rest of the file raises
  `ValueError`.

## Only the game can confirm

- that it loads a movie, picture, texture or table from the Toolbox's archive through the changed index (not run);
- that it takes a picture of another size with the movies' and the size table's new size (the program draws the `_0.dds`
  and lays out by `pngsizes.dat`: [R], see the format sheet);
- that a re-signed movie saved by a Flash tool (other code, other tags' layout) still runs;
- what the 246 flag 1 means, and whether the game's text looks like the preview's TrueType Roboto;
- where loose files are looked for with `PreferLocalFiles`.

See also: [Fire movies (`.feu`): the format sheet](anno2205-fire-movie-format.md), [The Flash UI app for Anno 2205](../apps/flash-ui-editor.md).
