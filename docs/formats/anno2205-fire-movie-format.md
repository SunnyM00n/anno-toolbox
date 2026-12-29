# Fire movies (`.feu`): the format sheet

This page is the format sheet of Anno 2205's Flash-based interface. It is written from the 89 movies, 7 font descriptors, 6
atlas tables and the size table of an installed Anno 2205 (all patches). Where a mark says so, it states the game's
rules. The older, shorter page [`anno2205-ui-format.md`](anno2205-ui-format.md) says how the files get into the game and
what the editor changes. This page is the reference for what the files hold. The runtime that reads them is described in
[`anno2205-fire-runtime.md`](anno2205-fire-runtime.md).

Marks: **[R]** the game's rule, not yet seen in a run (not read from the movies); **[I]** inferred, not checked in the
game; **[open]** not known yet. Everything unmarked was read from the files. **None of it is seen running yet**: a
passing reader proves the file format, not that the engine draws it.

## What Fire is

- **Fire** is the game's Flash player. A `.feu` is an ActionScript 3 Flash movie played by it. It isn't
  Scaleform (no `GFX` or `CFX` signature, none of Scaleform's tags).
- **Only Anno 2205 uses it.** Anno 1800 doesn't: its interface is Phoenix files, one generation before Anno 117's.
  Anno 117 and 1800 share the Phoenix formats, so a Fire screen has no file it can be copied into. The Toolbox reads it
  as a design and rebuilds it.
- A **movie** is a package, not a screen. One `.feu` holds one library of sprites and, in the 82 movies that carry
  code, a whole copy of the component library; the screens in it are classes. The menu controller's table says which
  movie holds which screen classes (80 movies, 103 screen classes, listed in the runtime sheet). A screen is a class
  plus the library sprite it wraps.
- The 82 code blocks hold **5,982** `ExternalInterface.call(name, "GetData")` call sites, because every block carries
  the component library. Counted once per class in the menu controller's movie there are far fewer (the runtime sheet
  counts both).

## The container

```
"UEF"  u8 version  u32 file length (= the file's size)
RECT stage (twips)  u16 frame rate (8.8)  u16 frame count
tags: u16 (code << 6 | length); length 0x3F -> a u32 length follows; the last tag is End (0)
```

- The signature is `UEF`, where a plain uncompressed Flash movie has `FWS`. Nothing is compressed (`CWS` and `ZWS` do
  not occur). Re-signing the first three bytes `FWS` gives a movie any Flash tool reads (`feuwrite.resign`).
- Versions: 12 in 19 movies, 15 in 70. Frame rate: 24 in 48 movies, 30 in 34, 60 in 6, 25 in 1. Every movie has
  frame count 1: a movie's main timeline is one frame, the animation is in the sprites.
- Stage: 38400 x 21600 twips (1920 x 1080 pixels) in 66 movies; popups, bars and toasts are smaller (17 sizes, e.g.
  8200 x 8880 twips in four movies, 38400 x 4000 in two, and 81920 x 81920 in two).
- A twip is 1/20 pixel. The 2205 interface is laid out for 1920 x 1080.
- A short tag may be stored with the long length form; `STag.is_long` keeps that, so a write is byte for byte.

## Tags

### Standard tags found

Counts over the 89 movies; the second column is the same tag inside sprites.

| Tag | Code | On the main timeline | Inside sprites |
|---|---|---|---|
| End | 0 | 89 | 3,607 |
| ShowFrame | 1 | 89 | 82,196 |
| SetBackgroundColor | 9 | 89 | |
| DefineShape / 3 / 4 | 2 / 32 / 83 | 1,386 / 5 / 2 | |
| PlaceObject2 | 26 | 514 | 8,280 |
| PlaceObject3 | 70 | 68 | 2,616 |
| RemoveObject2 | 28 | | 1,471 |
| DefineEditText | 37 | 733 | |
| DefineSprite | 39 | 3,607 | |
| FrameLabel | 43 | 3 | 6,897 |
| EnableDebugger2 | 64 | 3 | |
| ScriptLimits | 65 | 2 (recursion 1000, timeout 60 seconds) | |
| FileAttributes | 69 | 89 (`0x08`: ActionScript 3) | |
| SymbolClass | 76 | 82 | |
| DefineScalingGrid | 78 | 410 | |
| DoABC | 82 | 82 | |
| DefineSceneAndFrameLabelData | 86 | 87 | |

`EnableDebugger2` carries a password hash; it isn't read for anything and not reproduced here.

### Tags that never occur

No `DefineBits*`, `DefineFont*`, `DefineText`, `DefineButton*`, `DefineMorphShape`, sound or video tag, no `DoAction`,
no `DoInitAction`, no placement clip actions (flag `0x80`), no filter list (flag `0x0100` of `PlaceObject3`), no
`DefineBinaryData`, no `Metadata`. A movie holds **no picture, font, sound or video of its own**: all of them are
files of the game, named through the game's tags. Every sprite timeline is made of placements, removals, labels and
`ShowFrame` only; **all behaviour is in the one `DoABC` block**.

### The game's own tags

| Code | Name | Layout | Count |
|---|---|---|---|
| 249 | exporter version | u32, always 2; the second tag of every movie | 89 |
| 251 | font reference | u16 font ID; string font file; string family name; u8 flags; u16 count; count x (string language, string font file) | 186 |
| 246 | external image | u16 character ID; u16 width; u16 height; string path; u8 flag; u16 atlas index | 1,878 |
| 243 | atlas image | as 246, then a string: the entry name in the atlas | 1,160 |
| 244 | image atlas | string table file (`.bfd`); string picture file | 7 |

Strings are NUL-terminated UTF-8.

- **251, the flags:** bit 7 (128) means bold, and is set on exactly the two `Roboto_bold` references [R]. Bit 6 is
  unused [I: italic]. Only a (language, file) pair that matches the language the game is set to registers the font
  [R]. All pairs in the install are English.
- **246, the tail:** the bytes after the path are a flag byte and a u16 index of the atlas the picture belongs to [R].
  The reader (`feuread.read_image`) keeps them as `flags` (u16) and `extra` (u8). The low byte of `flags` is the flag
  byte, and its high byte and `extra` are the atlas index (always 0 in the install, 1,878 of 1,878). Flag 1 is on a few
  hundred images. **What it does is [open]** (a guess: filtering when the picture is scaled [I]).
- **243:** the same record. The atlas entry's name is the picture's own path (`.\PNGs\icons\icon_zoom.png`). It occurs
  only in `icon_library.feu` and `icon_library2.feu`.
- **An external image** is used in two ways: as the picture of a shape's bitmap fill (1,377 fills), or placed directly
  by a `PlaceObject3` that has the "has image" bit (2,519 placements). The bit brings no class name. A class name is
  present only where the "has class name" bit (`0x0800`) is set, which never happens in the install.

## Records

### Placements

`PlaceObject2` and `PlaceObject3` (11,478 placements). `feuread.read_placement` reads depth, character, class name,
matrix, colour transform, ratio, name, clip depth, blend mode, visible and cache-as-bitmap. It keeps the bytes for a
byte-exact write.

| What | In the install |
|---|---|
| matrix | scaled 4,627, rotated or skewed 1,594 |
| name | 4,077 |
| colour transform | 1,626: alpha multiplier only 1,139; red, green, blue multipliers only 85; with an offset 388 |
| clip depth (a mask) | 69 |
| blend mode | 15: mode 4 (8), 8 (6), 13 (1) |
| visible = false | 141 (flag `0x2000`, 34 + 75 + 30 + 2 placements carry the byte) |
| cache as bitmap | 1 |
| ratio | 50 |
| filters, clip actions | none |

The flag byte layout of `PlaceObject3`'s second byte is: `0x01` filters, `0x02` blend, `0x04` cache, `0x08` class name,
`0x10` image, `0x20` visible, `0x40` opaque background. The reader shifts these into the high byte (`0x0100` ...
`0x4000`). After the clip depth, the bytes follow in that order: filters (never present), blend byte, cache byte,
visible byte.

### Shapes

1,393 shapes (`DefineShape` 1,386, 3: 5, 4: 2), each a set of outlines with fills (`feushape.read_shape`). The fills:
bitmap fills 1,373 with the clipped, unsmoothed mode `0x43` and 4 with the clipped smoothed mode `0x41`; solid
fills 16. No gradient fill and no line style is in use. A bitmap fill's picture is a game tag (246/243), and its matrix
scales the picture to the shape.

### Texts

733 `DefineEditText`; **all** are read-only, none is an input field, all use outlines. 342 wrap and are multiline, 435
aren't selectable, 42 are HTML. Alignment: left 508, centre 142, right 82, justify 1. The font is a font reference
(251) by ID with a height in twips: Roboto Light 569, Thin 63, Medium 50, Roboto 49, Arial 1, the Chinese font 1.
The starting text is a placeholder; the code sets what the player reads.

The HTML (`feutext.parse`): paragraphs `<p align="center|left|right">` with runs
`<font face size color letterSpacing kerning>`; entities are the usual ones. Nothing else occurs.

### Scaling grids

`DefineScalingGrid` (410): u16 character ID, a RECT in twips (`feuread.read_scaling_grid`): the nine-slice rectangle
of a sprite or shape, inside its bounds. It is a stretch rule for the Flash player and doesn't change the file's
drawing.

### Sprites and timelines

3,607 sprites. 2,462 have one frame, 1,145 more than one (up to 1,845 frames; common lengths 20, 30, 60, 80, 90).
`feutimeline.frames` plays a timeline. A placement without the move flag puts a character on a depth, and a placement
with the move flag changes only what it names. `RemoveObject2` takes the depth, and `ShowFrame` ends a frame. All 3,607
sprites and all 89 main timelines evaluate without a depth moved or removed while empty.

**States are label ranges.** 6,897 frame labels in 34 distinct names; a label names its frame and its range runs to the
frame before the next label. The vocabulary:

| Labels | Sprites |
|---|---|
| `up`, `over`, `down` | 1,102 / 1,097 / 1,003 |
| `disabled_up`, `disabled_over`, `disabled_down` | 802 / 800 / 800 |
| `checked_up`, `checked_over`, `checked_down` | 292 / 292 / 278 |
| `focused_up`, `focused_over`, `focused_down` | 79 / 79 / 65 |
| `checked_focused_up`, `_over`, `_down` | 14 each |
| `unfocused`, `focus` | 58 each |
| `start`, `end` | 13 each |
| `ongoing`, `finished` | 4 each |
| `disabled`, `none`, `empty`, `content`, `happy`, `unhappy`, `angry`, `1up`, `1down`, `2up`, `2down`, `_up`, `_over` | 1 to 3 each |

How the runtime chooses a range from a component's state is in the runtime sheet ("States").

### Scenes and frame labels of the main timeline

`DefineSceneAndFrameLabelData` (87): u30 scene count, (u30 first frame, name) per scene, u30 label count, (u30 frame,
name) per label (`feuread.read_scene_labels`). 86 movies hold the two scenes `Scene 1` (frame 0) and
`TGFireEditTextExportScene` (frame 1) and no label; one holds the label `TestObj`. The second scene name is the export
tool's marker for the text export.

## ActionScript

`DoABC` (82): u32 flags (always 1), a name (empty, or `frame1` in 2 movies), then the byte code: **version 46.16**, no
metadata, no `DoInitABC`. Seven movies have no code (`background_black`, `background_overlay`, `background_title_overlay`,
`dark_overlay`, `foreground_overlay`, `fullscreensubtitles`, `subtitles`): plain pictures. The 82 blocks hold, in total:

| | |
|---|---|
| bytes of byte code | 65.3 MB (every block carries the whole component library) |
| classes (= scripts) | 27,817 (339 per block on average) |
| methods / bodies | 305,640 / 303,362 |
| string constants / multinames | 1,160,059 / 1,200,149 |
| method code | 25.3 MB, 11,715,812 instructions of 109 distinct opcodes |
| exception handlers | 2,000 |

`feuabcread.read` reads the whole file: constant pool (ints, uints, doubles, strings, namespaces, namespace sets,
multinames with the generic `TypeName`), methods, metadata, instances, classes, scripts, method bodies with their
exceptions and traits. All 82 blocks read without error. The reader checks every count against the bytes left before a
loop (a block that lies about a count raises `CFeuError`), and generic type names stop at four levels.
`feuabcops.disassemble` cuts a body into instructions with the length of every operand (the opcode table of Adobe's AVM2
overview; an opcode outside it raises, and none occurs) and absolute jump targets. All 11.7 million instructions of the
install cut cleanly. `feuabc` remains the small reader that changes string constants without touching the rest.

### What the code is made of

- The package names: `fire.*` (the Flash player's own components, events and utilities), `components.*`, `menu.*`,
  `utils.*`, `toolone.*` (generated frames and enums), `dataType`, `player`.
- **A generated base per frame**: `toolone.GeneratedFrames.<Frame>FrameBase` over `menu.BaseMenu` (or `MultiMenu`).
  It has `Invalidate` (calls `GetData` and passes the answer to `UpdateGameData`), `Create` (sets every field's
  default through its `Set_<Field>`) and one `Set_<Field>` per `GetData` field. 18 such bases exist in the library.
  `feuscreens.analyse` reads the fields from the base's `UpdateGameData`: a name taken from a string, the conversion
  (`Boolean`, `int`, `Number`, `String`, `Object`) and the setter it is passed to.
- **The screen class** (`menu.TitleScreen`) overrides `UpdateGameData`, reads further fields straight off the data,
  and has the `On...Clicked` methods that call back into the game.
- **A timeline class per movie**: `<movie>_fla.MainTimeline` and one `<movie>_fla.<Name>_<id>` per exported sprite. The
  authoring tool wrote one method per placed component instance there, `__setProp_<instance>_<parent>_<layer>_<frame>`,
  which writes the component's inspector parameters (below). `SymbolClass` binds sprite IDs to these and to the
  library classes (`ButtonComponent`, `IconComponent`, ...); ID 0 is the main timeline.

### The component parameters (`__setProp_*`)

1,106 placed component instances carry parameters (`feuscreens.analyse` reads them with the stack
follower `feuabcsim`, which gives every call and property write its operands). The parameters, with how many
instances set each:

| Parameter | Instances | Commonest values (instances) |
|---|---|---|
| `enable` | 870 | `true` (867), `false` (3) |
| `mouseCursorGUID` | 866 |  |
| `tooltipGUID` | 866 | `0` (818), `110351` (14), `-2` (4) |
| `tooltipHorizontalAlignment` | 866 |  |
| `tooltipVerticalAlignment` | 866 |  |
| `tooltipHorizontalPosition` | 766 |  |
| `tooltipVerticalPosition` | 766 |  |
| `localizationId` | 726 | `''` (436), `'116629'` (11), `'100032'` (7) |
| `iconID` | 580 | `''` (390), `'icon_cross'` (20), `'icon_info'` (15) |
| `label` | 539 | `''` (529), `'test'` (6), `'ui_label'` (3) |
| `checked` | 520 |  |
| `image` | 520 | `''` (520) |
| `changeIconColor` | 481 |  |
| `changeTextColor` | 481 |  |
| `checkable` | 481 |  |
| `preview` | 481 |  |
| `content` | 187 | `''` (184), `'test'` (2), `'HINT TEXT'` (1) |
| `maxChar` | 187 |  |
| `focusableWhenDisabled` | 138 |  |
| `focused` | 138 |  |
| `neighbors` | 138 |  |
| `resizeMode` | 79 |  |
| `labelField` | 41 |  |
| `ButtonProperties` | 39 |  |
| `defaultIconID` | 39 |  |
| `defaultLocalizationID` | 39 |  |
| `DropDownElementTextColor` | 39 |  |
| `listDefaultItemClassName` | 39 |  |
| `clamp` | 38 |  |
| `horizontalAnchor` | 38 |  |
| `horizontalAnchorMode` | 38 |  |
| `horizontalResize` | 38 |  |
| `keepAspectRatio` | 38 |  |
| `parentFrame` | 38 |  |
| `verticalAnchor` | 38 |  |
| `verticalAnchorMode` | 38 |  |
| `verticalResize` | 38 |  |
| `amount` | 35 |  |
| `GUID` | 35 |  |
| `isApplicable` | 35 |  |
| `MaxAmount` | 35 |  |
| `productivity` | 35 |  |
| `soundClickGUID` | 21 |  |
| `ScrollDirection` | 6 |  |
| `UnitRatio` | 6 |  |
| `buttonsVisible` | 4 |  |
| `scrollTarget` | 4 |  |
| `currentSelection` | 3 |  |
| `defaultItemClassName` | 3 |  |
| `firstVisibleIndex` | 3 |  |
| `itemSpacing` | 3 |  |
| `showSelectionOnFocus` | 3 |  |
| `uiContainer` | 3 |  |
| `visibleItemCount` | 3 |  |
| `soundClickCheckedGUID` | 3 |  |
| `soundClickUnCheckedGUID` | 3 |  |
| `increment` | 3 |  |
| `max` | 3 |  |
| `maxPixelBoundary` | 3 |  |
| `min` | 3 |  |

Every `__setProp_` method first writes the marker `componentInspectorSetting = true`. The table leaves it out.

`localizationId` is a text ID of the game's text database. It is `''` in 436 of 726 instances (the code sets the text)
and a number in the others. Those numbers join the English `texts_english.xml` for 227 of 228 numeric IDs, and the one
ID that doesn't join isn't in the file. An `iconID` is the name of an atlas entry (96 distinct names, e.g. `icon_cross`).
`image` is always empty, because the code loads pictures by name, and `videoId` is empty. `tooltipGUID` 0 means no
tooltip, and the others are tooltip GUIDs of the game's data. `neighbors` is the focus graph (the runtime sheet). The
parameters are the component library's inspector fields.

## From a movie's name to a file

This section repeats [`anno2205-ui-format.md`](anno2205-ui-format.md), "From a movie's name to a game file", and adds
what the program does.

- The game loads a file by a **resource type** [R]: 0 picture (the `PNGs` folder dropped, below `data/ui/`), 1 font
  descriptor, 2 movie (the bytes, no prefix), 3 sound, 4 video (no prefix), 5 atlas table [I], 6 a file by its path at
  run time. A `.png` is always type 0, a `.feu` always type 2.
- **The renderer draws the `_0.dds` texture** [R]; the `.png` path is only a name. So a replaced picture needs its
  texture (`feuassets.rgba_dds`), not only its PNG.
- **`pngsizes.dat`** lets the game lay out a picture at its listed size before its texture has loaded [R]. A replaced
  picture of another size must be listed with its new size, or removed from the table.
- The atlas table (`.bfd`) and the atlas picture are as in the older page. The matrix of an entry is
  `20 * atlas size / image size`, and `feuassets.SAtlasEntry` handles a turned entry.

## Font descriptors (`.ffd`)

There are seven files, all little-endian, read by `ffdread.read`. Each is a small header, **a complete Flash
`DefineFont3` tag** and the glyph pictures' table.

| Part | Content |
|---|---|
| header | u8 version (9 in all seven; 7 to 9 accepted); u16 em size in twips (9600 for the Roboto weights, 320 for the bold placeholder, 160 Arial, 360 the Chinese font, 2560 Thin); u8 picture count (1); u16 glyph count (296, 291 for Arial and the Chinese font); u16 n and n bytes (32: a hash, not used) |
| font tag | u32 length, then a `DefineFont3` body: font ID 4093, flags (`0x84` = layout + wide codes; `0x85` bold on the placeholder), language, name (`Roboto Light`), glyph count, offset table, code table, **ascent, descent, leading** (21460, 5560, 6540 in Roboto), **advance table**, bounds, kerning count (0 in every file) |
| pictures | the picture file names, NUL-terminated (`Roboto_Light_Default_1.png`) |
| glyphs | per glyph 27 bytes: u16 character, u8 picture page, four f32 (the glyph's rectangle in the picture, 0 to 1: left, top, right, bottom), four i16 (x, y, width, height) |
| end | u16: 1 on the three Roboto weights (regular, Light, Medium) that the runtime's distance-field table lists, 0 on the others |

- **Advance widths** are in 1/20480 em [R]: Roboto Light `A` 12800, `m` 18160, space 4980. They are what text layout
  uses. Kerning isn't used (count 0).
- **The glyph boxes** are in pixels at an em of `size / 20` = 480 pixels, and the game subtracts 2 from x and y [R]. The
  picture holds the glyphs at 1/8 of that size [R].
- **The distance-field settings** a text field gets (`isDistanceField`, `thickness` 0.5, `gradient` 0.1, inner and outer
  size, gradient, offset and colour) belong to the runtime, not the file. Edges lie at thickness plus or minus half the
  gradient, and the inner and outer parts only where their size is above 0 [R]. The runtime sheet has the table.
- **`roboto_bold_default.ffd` is a placeholder**: a font tag with three glyphs (`a`, `o`, `r`), the bold bit, em size 320
  and a 64 x 64 picture; no movie uses it.
- The family a reference names is the font tag's name, and the reference's name agrees with it.

## What the readers cover

| Reader | Reads | Writes back | Tested against the install |
|---|---|---|---|
| `feuread` | container, tags, texts, placements (all fields), images, atlases, fonts, symbols, scaling grids, scene labels | yes (`feuwrite`, byte for byte) | 89 of 89 movies |
| `feutimeline` | frames and label ranges of any tag list | no | 3,607 sprites, 89 main timelines |
| `feutext` | the HTML markup of 42 texts | no | 42 of 42 |
| `feushape` | shapes: fills, outlines | no (not needed) | 1,393 of 1,393 |
| `feuabc` | string constants | yes (changes them) | 82 of 82 |
| `feuabcread`, `feuabcops` | the whole byte code, every instruction | no | 82 of 82 blocks, 11.7 million instructions |
| `feuabcsim`, `feuscreens` | call arguments, screens' calls, listeners, parameters, fields, the screen table | no | all |
| `feuassets` | size table, atlas tables, dependency lists, DDS | yes | all |
| `ffdread` | descriptors, font tag, advances, glyph records | no | 7 of 7 |

The tests are `tests/formats/test_feu.py`, `test_feutimeline.py`, `test_feuabcread.py` and `tests/suite/widgets/test_gamefonts.py`;
each has a synthetic part that needs no game file and a part that runs over the install when `ANNO2205_DIR` names it.

## Open points

- **[open]** What tag 246's flag 1 does (a guess: filtering when scaled [I]).
- **[open]** Whether a placement that replaces a character keeps the old transform when it names none. The timeline
  evaluator keeps it, following the Flash file format description. The game's player is not checked.
- **[open]** The movies' `EnableDebugger2` and `ScriptLimits` tags. The debugger tag is a leftover of the authoring
  tool, and the limits (recursion 1000, 60 seconds) are the Flash defaults.
- **[open]** What the player does with `DefineScalingGrid`. The preview draws none, and no runtime code
  path for it is read yet.
- **[open]** The bold font. No movie uses it, so it isn't known what the game draws for a bold text.
- **[open]** Which of the 82 code blocks differ in more than the library classes they carry. A movie's own classes are
  the ones named `<movie>_fla....`. The shared library is identical in code, but it isn't compared byte for byte.

See also: [Anno 2205's UI movies (`.feu`) and the files around them](anno2205-ui-format.md), [Fire runtime: how Anno 2205 plays its interface](anno2205-fire-runtime.md), [The Flash UI app for Anno 2205](../apps/flash-ui-editor.md).
