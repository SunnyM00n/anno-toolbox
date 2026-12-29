# The UI app: the interface files of every game

The Toolbox's **UI** app has one page for each kind of interface file, chosen by the game that is opened.
The first page, described here, opens the Phoenix files that Anno 117 and Anno 1800 build their interface from (scenes
and widget files in `data/ui/studio/generated/`).
It previews them with sample values in place of the game's.
It shows their bindings as a node graph, and it edits them with undo.
It keeps the changed and new files in the open project, whose build puts them into the mod.
Before it writes a file it checks the file's references to itself (`uiengine/innerrefs`: a binding or data object through
an instance the file no longer holds, an animation track on a moved or wrong end, a use count that does not add up) and
refuses a file with an error that the edit made, naming each in the error box. Problems the file brought when it was
opened (a shipped file's, or one an older Toolbox wrote) do not refuse: they are said once as a warning and the file is
kept as it is.
The same check goes on across files (`uiengine/crossrefs`): each end of a binding is read through the file it places,
its widget type and the built-in properties, each custom property's default against its declared type, and a plain
assignment between two kinds of value is noted.
A Self path into a component the file's own root lacks is an error (the game fails the whole scene over it), and the
rest are warnings; all are listed as findings of kind `reference` in the Layout checks (the Problems dock counts them). A constant or a number typed into a value must be one the game can hold (a
finite float32). Removing an instance takes with it the bindings that reach
through it (a group's children), the animation tracks on it, the ends and data objects only they used, and the values
other instances hold that name it (an infotip's button), and keeps the other tracks on their ends. Taking a component or
an effect off an instance takes the bindings, tracks and values on its properties the same way. A paste into another
file leaves off the values that name instances of the file it came from. The Mods app's mod lint runs the same check as rule `U07`. An orphaned group template is only noted.
The widget constructor, the contract view and the goal meters are built. What is planned is a way of working that
follows how Phoenix is built: the interface table, the arrange commands, a component's creation and the compare dock
([What is planned](#what-is-planned)).
Anno 2205's Flash interface is the app's other page: [The Anno 2205 page](#the-anno-2205-page).
The format of the files, their bindings and their binding operators is in
[`../formats/phoenix-scene-format.md`](../formats/phoenix-scene-format.md); the glyph data of the fonts they use is in
[`../formats/slug-font-format.md`](../formats/slug-font-format.md); the Lua classes their game objects come from are in
[`../formats/lua-api.md`](../formats/lua-api.md).

**Nothing the UI app writes has been loaded by a game yet.**
The codec's output is known to load (changed files and new widget files).
The editor's edits on top of it are currently unverified.

## Starting it

- `anno-toolbox --app ui` starts the Toolbox's window on it.
  In the Toolbox it is **UI** in the app switcher (Ctrl+4).
  The page follows the game that is opened, and the app opens on the page it had last.
- The start page has a button for each game whose folder is set, or **Set the game folders...** (the settings window, Games and folders page). File > Open game takes the game's folder from the Toolbox's settings (File > Settings, the Games and folders page).
  The first opening indexes the game's UI files (117: about 6 seconds).
  The index is kept in the game build's folder of the cache root; the one install folder `Settings.index_dir` names is
  used by every app of the Toolbox per game.
  The workspace's `game-index/<game>/ui/field-names.json` is still where a newer table of field names is read from.
  The editor then reads in the background which instance names each widget file, so the file list can show widget
  files by those names.
- File > Open a folder of loose files reads an unpacked game or a mod folder instead.

## The Anno 2205 page

The second page, **Anno 2205**, is the Flash UI editor.
It lists Anno 2205's interface movies (`data/ui/*.feu`) and opens them as a tree of their elements with a preview.
It edits texts, pictures, icons, fonts and positions, saves the edit file, and builds or installs a mod.
It opens the 2205 folder of the Toolbox's settings and keeps its edit file in the open project
(`ui-edits/anno2205.json`); the project's build adds the files it changes.
Its window, commands (`python -m annotoolbox.flashui`), edit file and build are in
[`flash-ui-editor.md`](flash-ui-editor.md).
The format is in [`../formats/anno2205-ui-format.md`](../formats/anno2205-ui-format.md).
The two pages share nothing but the project and the app's place in the switcher, and each editor is as described in its
own guide.

## The window

Eight docks stand in three regions round the canvas; an edition with the comparison has its dock as a ninth, below.

| Where | What |
|---|---|
| Left, **Files** | the scenes by their name (a scene is named after the UI state that shows it), the widget files by the names their instances give them (or their GUID), the other kinds (images, text styles, components ...) when the filter finds them; a `*` marks a file the project holds |
| Left, **Gallery** (a tab beside Files) | every widget file of the game and the project as a thumbnail, the four basic kinds, and the Phoenix Widget Library the game ships (`data/ui/pwl/`): the components, widget types, effects, enums and game objects, each with its description; by group and search; a tile is dragged into the preview or added by a double-click ([The Gallery](#the-gallery)) |
| Left, **Outline** (under Files) | the open file's instances and groups (a group's instances under it); a container names the widget file it places; a hidden element is greyed; the elements of a placed widget file are listed under its container once the selection goes there, greyed until the file is entered ([Selecting in the preview](#selecting-in-the-preview)) |
| Middle, **the tabs** | one tab for every open file, the ones opened from Files and the widget files entered from them; a dot before the name marks unkept edits; a click shows the file, a middle click or the cross closes it (unkept edits are asked about first) |
| Middle, **the canvas toolbar** | Select and Pan, the zoom (a menu of steps) and Fit, Design and Play, the language of the texts, the window shape, the scene behind, the outlines, the click areas and the hidden widgets ([Visibility and input](#visibility-and-input)); every entry is in View too (the tools, the zoom steps and the outlines under View > Zoom and tools) |
| Middle, **preview** | the file drawn at its reference size (1920 x 1080 for every scene) by the backend of View > Drawing, in the window of View > Window shape ([The preview](#the-preview)); wheel zoom, middle drag (or Alt drag, or a drag with Pan) pans, F fits; above it the breadcrumb from the open file to the entered widget file |
| Right, **Inspector** | the selected element in sections (name and kind, layout, appearance, text, its widget file's properties, components, effects, the bindings that name it), then every stored field by its name (or by its hash where the format has no name; absent fields greyed) and the built-in properties a binding can reach; a filter over the rows; a value is edited in place by an editor of its type, and one that is not the game's is marked ([The Inspector](#the-inspector)); for an element of a placed widget file a note above the rows names that file and how many places use it |
| Right, **Preview data** | two panels under their headings: the Preview settings (what the preview assumes of the player's game) and the Sample values (the values the preview read where the game would give one, below) |
| Right, **Data sources** | the view models: what the file can bind to (below) |
| Bottom, **Bindings** | the bindings as a node graph (below) |
| Bottom, **Animation** | two panels side by side: States and events (the timeline of the file's animations and of its tweens, the design view switch, the events and actions) and the Sequence editor (the open animation's keys on a timeline, the file's tweens, below) |
| Bottom, **Problems (n)** | three panels side by side: References (what the preview could not resolve: a widget file or picture the game does not have, fonts that did not load, how many values are placeholders) the Layout checks (texts past their box, pictures past the frame, pieces over each other, with the preview's picture; [Layout checks](#layout-checks)) and the Build rules ([Build rules](#build-rules)); the title counts all three |

The docks before the merge map like this: Elements is the Outline, Properties the Inspector, View models the Data
sources; Sample values and Preview settings are the Preview data; States and events and Sequence are the Animation;
Checks and Layout checks are the Problems.
The older names still stand in this guide where a section describes one panel.

- **Sizes.** At the first start the left region is 300 pixels wide, the right one 360 and the bottom one is closed to
  its title and tab strip [I]; the sizes are applied when the window is first shown, with its real size.
  A panel that cannot be as narrow as its region is asked to be widens the region.
- **The bottom group folds.** A click on one of its tabs opens it (260 pixels high [I], or as high as it was left);
  a click on the tab in front closes it to the strip again. Anything that shows one of its docks opens it.
- **The layout is kept.** Where the docks stand, which are hidden and whether the bottom group is open is kept in
  the settings when the window closes and laid out again at the next start. **Window > Reset layout** brings the
  first start's arrangement back and forgets the kept one. A kept layout of another version of the docks is left alone.
- **Files of the session.** Window > Back and Forward (Alt+Left, Alt+Right) walk the files visited, as a browser
  does; Window > Next and Previous open file (Ctrl+Tab, Ctrl+Shift+Tab) go round the tabs; File > Close file is
  Ctrl+W.
- **Outlines.** View > Zoom and tools > Outlines (kept) hides the selection's and the pointer's outlines and the
  outlines of empty places, to see the picture alone. With Pan chosen a drag moves the view and a click picks
  nothing.
  The previous and next object of an object menu moved to Alt+PgUp and Alt+PgDown.
- **No game open.** The docks are closed and the window shows one card, "Open a game's interface files", with a
  button for each game whose folder is set; with none set, one button that opens the folder settings.
- **A game open, no file.** In place of the canvas: the files opened last for that game (six at most [I]), the
  game's scenes as thumbnails (drawn as the Gallery's are, each when it comes into view; a click opens the scene)
  and three lines on how the canvas is used. Each dock that shows a file's content says what fills it.
- **Screen readers.** The preview, the binding graph, the key canvas and the tabs carry accessible names; the
  preview's description says its keys.
- **Status bar.** At its right end a count of the open file's problems; a click shows the Problems dock.
- **Undo and Redo** in Edit name the step they would take ("Undo rename Headline").
- **Errors.** An edit that could not be made and a file that does not open are said in a box with what failed,
  why and what to do; the technical text is behind "Details".
- **A long layout.** While a layout runs longer than a second, the picture shown stays, dimmed, under "Laying
  out..." and the seconds it has taken.

The code is `uiedit/uidocks.py` (the docks, their sizes, the hints), `uiedit/doctabs.py` (the tabs, the visits,
closing a file), `uiedit/canvasbar.py` (the toolbar), `uiedit/startpage.py` (the two start pages), `uiedit/problems.py`
(the Problems dock's notes and count) and the core's `suite/widgets/docklayout.py` and `suite/widgets/emptystate.py`

Note: built and tried offscreen only, in the tests. Not seen on a real screen: the widths there, the
folded group's look, the dimmed picture. The test platform's font draws the Preview settings' footer wider than 360
pixels, so the right region is 450 pixels wide in the tests; on a screen this was not measured.

## The preview

The preview composes a file as the game assembles it.
It handles these parts:

- the reference space;
- anchors (nine points of the parent's computed size);
- pivots (also as a fraction of the size through the `ProportionalPivotPoint` component);
- scale as a multiplier of the natural size (a picture's size, a label's text, a container's content; a size a binding
  writes is the size itself, and a size a binding reads is the box times the scale);
- the modes that cancel the ancestors' scale and the aspect ratio;
- the containers' sizes (their fixed size, `SizeOverride`, else the union of the children that count for it, hidden
  ones too, from its smallest corner; a group is as large as what it holds, by the same rule);
- stacks (`StackLayout` with its spacing, margin and inverted order, the children's `PaddingUtility`);
- nine-slice pictures;
- colour tints with palette entries;
- alpha down the tree;
- the blend modes normal, add and multiply;
- masks (below);
- labels in the game's fonts;
- the widget files a container places, as deep as they go.

**Composition**: a placed widget file is evaluated with what its instance passes in (its `PropertyValues` and what the
placing file's bindings write into it).
The placing file reads back what the placed file computes.
A binding such as `Popup_Base.Content_PositionCenter-.x` gets the value the popup's own bindings produced.
A value a file only declares (its default) counts as unknown, so the reader keeps its own stored value.
So an animation's start state does not hide a whole scene.

**Bindings run in the preview**: each template's bindings are evaluated with its operators.
A label shows the text a custom property gives it, a size follows a hub property, and a value flows from a scene down
into its widgets.
Where the game would fill a value (a scene's data object, a list's elements), the **sample values** stand in.
Where none is set, a **placeholder** is made up (below).

**Lists**: a widget file whose widget type is a list or grid places its one item child once per element of its data
source.
The list and grid types are `List`, `Grid` and the game's scrollable grid, the dynamic widget.
The elements are the files' own preview elements, the elements the sample values hold, else three placeholder
elements.
A list lays the copies along its axis with its spacing and visible count.
A grid lays them in rows of its visible column count, capped at its visible cells.
Each copy is bound to its element (`DataMode` 4) and is its own item (`DataMode` 3).

**Masks and effects** (the game's UI shader):

- A mask covers the siblings that receive it and are drawn after it, with their whole subtrees.
  A run of masks is moved in front of the siblings it covers, and `ZIndex` sorts from the first child that has one
  (`layout.draw_order`).
  A mask must be a picture or a shape, and it takes no input in the preview's picking.
- A hard mask clips to its rectangle.
- A **soft mask** multiplies the covered pixels by a smooth step of its picture's alpha (from its `AlphaThreshold` over
  its `AlphaGradient`).
  Outside its rectangle nothing shows unless `ExclusiveMask`.
- A picture's **effects** are applied in the shader's order:
  whiten; glow (inner and outer, from the 5 x 5 texels round each texel, three blend modes); drop shadow (the alpha
  moved by `Strength` texels in `Direction`); alpha test; colorize (contrast, brightness, grey scale, a multiply by a
  mix of two colours, alpha gamma).
  The described brightness, saturation and colour templates are mapped onto colorize.
- The picture effects of a blur (nine taps), a distance field (alpha as a distance: soft edge, inner colour, outer
  glow), a blink and a texture scroll follow the shader's formulas too.

**The 3D scene behind the UI** (View > Scene behind the UI > Show the 3D scene; off by default, the choice is kept; the
submenu holds the five commands below): a still of a 3D scene is laid behind the preview, and the effects that read the world draw from it.

- A widget with the **background blur** shows the scene averaged over 5 x 5 pixels, opaque wherever its picture has
  alpha.
- The **world darken** shows the scene multiplied by the effect's colour in linear light by its intensity.
  Alone, it shows the unblurred scene, darkened; with the blur, the scene is blurred and darkened.
- The **island shading** turns an island picture's blue channel (the distance to the coast) into hatching, a border and
  a contrast in the effect's colours.

The scene is one of four things:

- a made-up **stand-in** (sky, sea, an island with roofs);
- **a picture you select** (View > Scene behind the UI > Select a picture for it: a game screenshot, the viewer's "Save the
  picture", the Islands app's view);
- **a model of the game the renderer draws** (View > Scene behind the UI > Draw it from a model of the game...).
  This is a building's or a ship's config, drawn offscreen by the game's own shaders as the viewer draws it, with no
  file in between.
  It needs a Direct3D or OpenGL device;
- **an island of the game the Islands app's renderer draws** (View > Scene behind the UI > Draw it from an island of
  the game...).
  The island file is opened read only as the Islands app opens it, and drawn by its view in the game's look.
  The first picture of an island takes minutes.

View > Scene behind the UI > Use the stand-in scene goes back.
Save the preview as a picture includes the scene.
With the switch off, a widget with such an effect draws as its picture does.
The scene is already tone-mapped, and the hatch pictures are a stand-in.

**Text** is drawn in the game's own fonts.
A text style's localized font is followed to its font file (`data/fonts/...`, the language's exception where one is
set) and loaded.
Where the chain cannot be read, the first font of the game stands in.
A 117 font with glyph data is measured from that data, as the game measures it: each glyph's advance and the
kerning of each pair.
A label with `Html` on is measured without its tags, and a key cap or a picture inside its text counts at its own
size: a key cap is the widget file its tag names, placed by the preview.
Its text expressions show a line of the game's texts where they name one, and a placeholder otherwise.
A label wraps at its text plane's width (a word wider than the plane breaks inside the word).
It breaks at blanks and at zero-width spaces (U+200B).
The Chinese, Japanese and Korean texts mark the breaks between their words with these.
A zero-width space draws nothing and takes no room, nor do the zero-width joiners and the soft hyphen.
It cuts by character or with an ellipsis as its overflow modes say, and keeps the whole lines that fit vertically (with
an ellipsis in that mode).
Its first line is as high as the font, and every further line adds the style's leading times its size.
A 117 label's line spacing and letter spacings change nothing, as in the game.
An older game's label keeps its line spacing as a factor, but nobody measured it there.
Outlines are drawn under the glyphs and shadows below them.
The label's size follows its sizing mode (the plane, the shown text, the larger or the smaller).
A box of the text's size starts where the text is aligned to.
All of this is the game's own behaviour.

**Drawing** (View > Drawing; the choice is kept).
The preview is drawn by one of the UI engine's backends:

- **Automatic** (the default): the GPU where the machine has one that holds the reference backend's picture, else
  the reference.
- **GPU**: the game's UI shader rule on an OpenGL context, into a floating-point target in linear light.
- **Reference**: the same rule on the CPU in linear light and floating point, with no display and no GPU needed.
- **Qt painter**: the quickest, in display colours.
  It is how the preview drew earlier.

The GPU and the reference blend in linear light, lay the UI over the scene behind as the game's composite does and
draw a text from its glyph curves where its font has glyph data.
Both draw a picture of the preview's size off the window's thread, and Qt's painter draws in the meantime.
The status bar names the backend that draws.
The first use of the GPU draws a small test picture with both backends: where they differ by more than the tolerance
(a driver that draws otherwise), the reference draws instead.
A game without glyph data (1800, the History Editions) draws its texts from the font file through Qt in every backend.
File > Save the preview as a picture saves it at the reference size as the chosen backend draws it.

**Window shape** (View > Window shape; the choice is kept).
The file is placed in a game window of that size: the reference (1920 x 1080), 16:9 at 1080, 1440 and 2160 pixels,
21:9 (2560 x 1080, 3440 x 1440), 32:9 (5120 x 1440), 16:10 (1920 x 1200, 2560 x 1600) and 4:3 (1600 x 1200).
The root stretches to the window's ratio, and the cancel modes that keep a widget's size divide by the window's height.
So a 16:9 window larger than 1080 pixels changes those widgets too .

**Fonts** (the same on every page of the app and in the Texts app).
Every font is read from the install at run time and registered with Qt for the session (`suite/widgets/gamefonts.py`).
This happens once per file content, and a font is never copied into a project, the repository or the tests.
Where one cannot be read, the page draws a system font and says why.
The 117 and 1800 pages say it in the Checks list, and the 2205 and old-interface pages in a tooltip on the preview.

| Game | The fonts | How the UI names one | Draws in |
|---|---|---|---|
| 117 | `data/fonts/`: LisboaSans, AlbertusNova, a hieroglyph font, Roboto, DF Chinese and Japanese files, Noto KR and TC, Meta, Salford, Heuristica and Kelvin in four weights each | a label's `TextStyle` -> `LocalizedFont` -> the font asset's `FontId` file, a language's exception and fallbacks | the game's file; all 1,028 labels of the shipped widget files with a style resolve to Lisboa Sans Pro, Albertus Nova or the hieroglyph font |
| 1800 | `data/fonts/`: Meta Offc Pro, Meta Serif Offc Pro, Roboto, Heuristica, Kelvin, the Asian files | the same chain (four of its localized fonts have a script of their own, read by pattern) | the game's file; all 4,717 labels resolve to Meta Offc Pro or Meta Serif Offc Pro |
| 2205 | `data/ui/*.ffd` glyph pictures, plus Roboto Light and Regular as TrueType in `data/ui/chromium/` | a movie's font reference names the `.ffd` and a family; no movie holds `DefineFont` | Roboto Light and Regular in the shipped TrueType files (618 of the 733 text fields); Thin and Medium in the nearest weight; Arial and the Chinese font in system fonts ("Font descriptors" in [`../formats/anno2205-ui-format.md`](../formats/anno2205-ui-format.md)) |
| 2070 | `data/loca/<language>/fonts/`: DejaVu Sans Condensed and MagistralTT Bold | the font table of `properties.xml`, a widget's `FONT` | the game's file (396 of the 406 widgets that name a font); the console font is a Windows family |
| 1404 | `data/loca/eng/fonts/georgia.ttf` | the `<Font>` entries of `localisation.xml`: a name, a family (Times New Roman, Arial, Courier New), a size and a weight | the table's Windows family from the system; the shipped Georgia is the `GameFont` entry, and which texts it draws is not known |
| 1701 | `georgia.ttf` the same; `data/ui/studio/fonts/` holds more files (Meta, Chinese and Japanese), none of them named by its font table | the `<Font>` entries of `localisation.xml` (per resolution: `Name_1024`, `Height_1024`; the file is not well-formed XML) | the table's Windows family (Times, Arial, Courier New) from the system |

117's text styles carry `Bold` and `Italic` flags.
Of the 35 shipped styles, none is bold and two are italic.
Both italic styles are on Lisboa Sans, which has no italic file.
So the weights are the preview's own: it widens the glyphs for bold and leans them for italic, and where a text has no glyph data Qt does it.
Heuristica and Kelvin ship bold and italic files that no text style names.
The 2070 table's weights (500, 600, 700) are applied as Qt weights.
The Texts app shows a text's source and target boxes in the game's font of the picked text style.
That style is the one of the labels that show the text, else the most used one.
For the games without text styles it is their default font: Roboto Regular, DejaVu Sans Condensed, Georgia.

**Group rules and loaders** (inferred from the editor's descriptions):

- A stack puts its children one after another and aligns each across its axis.
  The group's `ChildrenAlignment` gives begin, middle or end, and a child's `AlignmentUtility` overrides it.
- A background layout stretches the group's first layer round the others that count (hidden ones too) plus its
  margin.
- A stack gives a hidden child that counts its room.
- A group's box is the one its stack or background layout sets, else the union of its children; a pivot fraction is
  a point of that box from its start.
- An info tip widget stands at its `ReferenceWidget`'s rectangle, as large as it, and counts for no size.
- A list of tabs opens on its first entry, and in the design view what that starts runs: the construction menu's
  first category shows its building row.
- A video is as large as its video asset's `Resolution` times its scale.
- An enum loader places the children whose `EnumEntry` is its current value (and those with none).
  Its value is the `CurrentEnumValue` its placing stores until a binding gives one; without either it places no
  entry, as the game does, and the design view outlines it as set at run time.
- A game object loader places the child made for its object's data class where the game's data says the class (the
  options scene's page), else its first.
- A radial list or wheel puts its items on an arc.

Note: the group background, info tip and first-entry rules were added, checked against the game's own state in
152 scenes.

A layer the author hid in the editor (`IsHidden`) starts hidden unless a binding shows it.
View > Show layers hidden in the editor draws it.
A chain of bindings runs until no value changes, so a value several links away from its source arrives.
A picture a binding gives a size is scaled to it with its pivot.

**The design view** (on by default, States and events): elements an animation fades in (stored alpha below 0.01) are
shown.
That holds only where the file writes the element's alpha (a binding's target, or an animation track's end).
An element stored at alpha 0 that nothing fades in is a helper the game never shows, and it stays hidden.
The object menus' `ui_mask`, tinted magenta in the game's editor, is one; earlier it covered the menus.
A negative `UVScale` mirrors a picture round its centre, a nine-slice one as a whole.
What only a widget state's animation fades in stays hidden too (a button's maroon selected overlay).
A state animation is one whose name holds the word `Disabled`, `Enabled`, `Locked`, `Press`, `Pressed`, `Selected` or
`Deselected`, or is `Select` or `DeSelect` (the word list is inferred).
`Enabled` counts although a widget at rest is enabled: it is the way back from `Disabled`.
Without it the shipped disabled overlays (`Base_Disabled`, the grey button texts) would show; 34 alpha ends of 117's files hang on the word (read).
A widget at rest is not in such a state, and the game's own state holds those elements at alpha 0.
`Default` and `Unlocked` are the rest look, so what they fade in shows.
A state the opening does start, by the game's data or a sample value (a locked button's `IfTrueAssign`), still
writes its values.
Checked against the game, 27 shown elements changed with this rule, and all 27 now agree with it.
A scale or size a binding sets to zero is left as stored.
A wrap width below two font sizes (the game binds the real one at run time) does not wrap.
Switch it off to see the file as it starts in the game.

**The timeline**: select one of the open file's animations, or "the file's tweens, started together", and scrub or play
it.
Its tracks write their values as the game's animator would, each key easing to the next by its interpolator.

**Pictures**: an image asset's `ImageId` names a `.png`.
The game stores it as `<name>_0.dds` beside it, and the `data/ui/fhd/` pictures under `data/ui/4k/`.
A picture the game does not have is drawn as a flat grey rectangle and listed in Checks.
A picture the game names at run time with no sample value shows a real picture of the game (`Pictures.sample`).
That is, in this order:

- the portrait or emblem of the character its slot names (below, "What the preview assumes about the player");
- else an icon whose file name shares the longest word with the slot, taken from the folders the game draws for a
  widget of that name, the first of its folders that holds an icon (an `Icon` from the generic and attribute icons, a
  `2DHolder` from the generic, goods, attribute, religion and building icons, a `Portrait`, a `Profile` or a
  `2DHolder_Cover` from the portraits);
- else one picked by the slot's name, always the same.

A slot the binding does not name takes the name of the image it fills.
Only a game with no icon files gets the light placeholder tile with the slot's name, and Checks lists the slot ("no
icon in the game's files").

Note: the icon folders were seen in the game.

**Wrong pictures** were fixed after a report of "the wrong icons":

- A slot named only `picture` drew any icon of the game, the hippodrome's phase icons in the HUD among them.
  It now uses the image's own name and the game's folders for it.
- The governors' bar drew the Egyptian portrait frame, because its `PlayerRegionInfo` stores Egyptian.
  It now uses the player's region, Latium's mosaic as in the game.
- Every lock icon showed, since a lock flag was made up as `true`.
  Now all are unlocked by default.

**Sharpness and transparency.** A picture is decoded for the device pixels it covers: its widget's size, times the
scales above it, times the zoom and the screen's pixel ratio.

- A nine-slice picture is read for at least its asset's size, since its border keeps that size.
- A name under `2kimages` takes the `4kimages` copy first; a small drawing size reads a small level of it.
- The picture grids of the Preview settings decode for the screen's pixel ratio.
- A mask's picture is sampled in floating point at each pixel, and its soft step runs from `AlphaThreshold -
  AlphaGradient` to `AlphaThreshold + AlphaGradient`.
- A mask without the soft-mask effect cuts by its picture where that is a shape (more than 5 % clear), else by its
  rectangle [I].
- A nine-slice's parts are drawn without smoothed edges, so no seam shows between them.

**Deep zoom.** A picture of a whole frame is at most 4,096 pixels on its longer side [I].
Past that, the GPU and reference backends draw only the part in view, with a quarter of the view round it, at the screen's own pixels.
A part is at most 4,096 pixels on a side and 12 million pixels [I].
It is made off the window's thread; the last picture of the whole frame, enlarged, shows round it until the part arrives.
A short pan inside the margin keeps the part drawn.
With a 3D scene behind the UI the whole frame is still drawn, because the scene's effects read places in it.
Text at a deep zoom is computed from its glyph curves at the full size, a whole line also where part of it is outside the view: a part full of large text takes some seconds. The GPU path used to cost most of that in the text pictures: each text was drawn into a picture padded by its own box on every side and uploaded whole. Only the part that holds ink is converted and uploaded (`gpucanvas.ink_of`; the pixels drawn are the same): 40 labels on a 1920 x 1080 frame took 2.1 s at that size and 4.2 s at 4096 x 2304 before, 0.09 s and 0.35 s after (measured, one machine, synthetic labels).

A soft mask with a threshold of 1 passes only the fully opaque texels of its picture, so a stretched mask with a curved edge shows steps (the object menus' body mask); whether the game shows them is not checked.

**Loaders whose value is set at run time** place no entry: neither the placing stores a `CurrentEnumValue` nor a
binding gives one, and no first entry is picked.
The design view outlines such a loader's box dashed, named as set at run time. The outline is the editor's own mark
and not part of the screen; Play mode and the checks see nothing there.
A loader with a stored value shows that entry.

**Lists the game never filled** draw nothing, as the game showed them.
The design view outlines such a list: the list file's rectangle dotted, and its item template at the first place dashed and named as not shown by the game.
A click on the template selects the element of the open file that holds the list.
Play mode, screenshots and the measures do not show it.

Note: built, after a report of blurred pictures and light fringes; the deep zoom and the outlines the same day.

The fhd and 4k names resolve as the game's.
117 ships one picture set (`data/ui/4k/`, `data/ui/2kimages/`, `data/ui/4kimages/`; no `data/ui/fhd/` file), and every
`fhd` name is found under `4k`.
Atlas entries were not checked.

What differs from the game (open).
Every property, component, widget type and operator the game's files use, with its status in the engine and the ranked fixes:

- **Text**: a label's box and its text's place in the plane follow the game's own behaviour (sizing 0 the plane, 1 the
  shown text, 2 the larger, 3 the smaller; `AlignmentY` top, centre, baseline, bottom).
  In the design view a plane of 0 (set at run time) takes the shown text's size.
  The box always starts at the label's origin.
  Justify is drawn left.
  The GPU and the reference draw a 117 text from its glyph curves, with the glyphs, kerning and ligatures it was
  measured with; Qt's painter draws it with the font file's outlines and advances, so a line may stand up to a pixel
  off its measured width there.
  Bold and italic, a style's or a markup run's, are the same glyphs widened or leaned, by amounts of our own.
  A `<font color>` run has its colour, and a picture inside a text is drawn as the widget its tag places.
  An `img` tag is not drawn.
- **Drawing**: a picture's part follows `UVScale`, `UVOffset`, `UVRotation` and `TextureAddressingMode`, and a scale of 0 draws one row
  or column of texels across the box.
  The painter draws a turned part, or a clamped or clear one past the edge, from pixels read one by one.
  A `UVScale` that a file copies from the picture's own `Scale` takes the scale the layout gave it, so a stretched
  pattern repeats.
  `DynamicImageSizing` is not applied: a picture set at run time fills the designed box.
  The multiply blend over nothing shows nothing, by the shader's rule.
  A picture is read at the stored level its size on screen asks for (below, "Sharpness").
- **Effects**: the screen offset is not drawn.
  The background blur, world darken and island shading are drawn when View > Scene behind the UI > Show the 3D scene is on,
  over a stand-in scene or a picture (below).
  A texture scroll and a blink run over time (View > Play the effects over time, on by default; off freezes them at
  time zero; the clock runs only while the open file has such an effect).
  I inferred how the drop shadow's, the soft mask's and a container's effects reach the shader (a container's drawn
  effects apply to each picture below it).
- **Composition**: these rules are inferred (above): a stack's cross-axis alignment, a background layout, loaders (one
  child), radial lists (zero degrees up, clockwise) and the layers hidden in the editor.
  A container whose children reach into negative coordinates reports the largest right and bottom edge, which can be
  half the width the game gives it (the romanization centre piece).
  A mask that comes after the widgets it should cut covers nothing.
- **Animations**: the numbering of a key's interpolator is inferred (0 holds, 1 linear, then the Widget Library's ease
  types from `Sine_In` on).
  An event track key that calls a tween component's action only writes the value.

### Animations, their events and Timers

An animation's actions and events work as in the game:

- `Start` plays from 0, also while the animation plays, applies its first keys at once and fires `Started`.
- `Stop` holds the values the widgets had and fires `Stopped`.
  It does not fire `Completed`.
- `Pause` keeps the time and `Resume` plays on, each with its event (`Paused`, `Resumed`).
- A natural end fires `Stopped` and then `Completed`.
- A binding that reads an event runs when the event happens, so chains run in time order: a fade out, then a hide;
  one animation after another.
- A key of an event or action track fires its event or action at its time.
- A `Timer` component copies `TimeInterval` and `ExecutionCount` at its `Start`.
  A count of 0 never starts, a count below 0 never ends and an interval of 0 never elapses.
  Each interval fires `OnFire`; the last one then fires `Stopped` and `Completed`.

A chain that feeds itself (a 0 s animation its own `Completed` starts again) is cut off after 400 events [I].
The clock then stays at the last event played, and the Checks list notes the cut-off.
Where a `PositionConverter`'s output still moved in the last placing allowed, the list notes that the placing did not settle.

The code is `uiengine/animationclock.py` (the time) and `uiengine/animationrun.py` (the bindings).

**In the design view** the file stands as once open.
The preview runs what the opening starts: `AddedToScene`, a flag it starts from through `Assign`, `IfTrueAssign` or
`IfFalseAssign`, and the scene's show event.
It plays at most 10 s [I], so a Timer of that length has fired.
These rules are the Toolbox's own [I]:

- A change from false to true of a flag the preview made up starts nothing.
- A value that hides (an alpha of 0, `Visible` off) is left out where an animation that did not run shows the same
  property again: a game event is still to come.
- An animation or Timer that has run through once does not start again, and an endless Timer fires once.

Checked against the game's own state over 2,081 files: 370 shown alphas differed
before and 359 after, and 679 own visibilities before and 680 after.
The one new difference is a preload picture that a 1 s Timer hides in the preview and the game shows.

**In Play mode** what the input starts plays from the change, events and Timers included.
The clock runs up to 30 s after a change [I].

## Layout checks

The Layout checks panel (in the Problems dock, beside References) runs the UI engine's layout checks on the open file as the preview placed
it, in the window shape the View menu sets:

- **text**: a one-line text wider than its box (a wrapping or cutting label is not judged);
- **outside**: a picture past a screen-sized frame by more than a glow;
- **overlap**: two pieces of one screen over each other where neither holds the other (two placed widget files, a
  placed file and a label, two labels, or a label and a picture), a picture judged where its pixels show;
- **reference**: what the open file's bindings and properties lead to in the files around it (`uiengine/crossrefs`, see
  the start of this page);
- **loader**: a child of an object loader that has no game object class, which the game is likely not to build, and a
  child made for the same class as another child of that loader, of which only one is likely to be built. The row names
  the child.

A text the preview made up ("Lorem ipsum") is not judged.
Run the checks with the dock's button, or tick "After each change" to run them after every layout (kept in the
settings).
The checks run off the window's thread.
The findings stand beside the preview's picture, with what each judged outlined in red.
Picking a finding outlines its rectangles in yellow, on the dock's picture and in the preview.

An extension of the Toolbox can add checks of its own; their findings follow these, under their own kind.

## Build rules

The Build rules panel (in the Problems dock, beside the Layout checks) runs the rules that stop a scene from loading
without a message: the game accepts the file and the scene fails. They read the open file and the game's schema only,
run after each edit off the window's thread, and list each finding with its rule and what would happen:

- **B1**: a value written onto the wrong type (a float onto a whole vector, a text onto a whole number);
- **B2**: an operator given types it does not take (a division of a float by a vector);
- **B3**: an operator given more or fewer inputs than it takes, or a stored input count that differs from the
  binding's. Only an operator whose input range the game's own files hold (48 of 64 are measured over them) is judged;
  for the others a binding outside the guessed range is a note, which never stops a save;
- **B4**: an enum constant that names no enum asset;
- **B5**: a data provider that does not resolve (a step of a list item reached through the wrong mode);
- **B6**: a typed list without its element class, a binding through a list's item or element without the dynamic
  flag, a dynamic count that differs from the flagged bindings;
- **B7**: a path into a component the file's root lacks (run where the game's components are known);
- **B8**: a `ValueChange` binding onto a target that is no event, beyond the ones the opened file already had;
- **B9**: the file itself: its lists and binding ends are in range (the "no end" marker some of the game's files hold
  in a binding is no end and is left alone), no object GUID twice, no place beyond any screen. That a file decodes and
  writes back byte for byte, and that none places itself, are checked by the mod build, not by the panel.

A finding with a fix shows it in its row. **Apply the fix** (Edit > Apply the fix of the finding, Ctrl+.) makes the
edit as one step, which Undo takes back whole. The title of the Problems dock counts the findings.
Saving a file into the project is refused, with the findings named, when an edit of the session brought a rule that
stops a scene; what the file came with is said and kept. A finding is told from the opened file's by its rule, file and
subject, not by the words of its message.

Tried over all 3,377 files of the installed game: none is refused, and none stops a scene. A file that passes every
rule can still fail in the game; no rule here has been checked against the game's own loader beyond what its files
show.

Note: built and tried offscreen on synthetic files only. A file that passes every rule can still fail in the game; no
rule here has been checked against the game's own loader beyond what its files show.

## Bindings

A binding reads one or more **sources**, runs them through an **operator** and writes its **targets**.
The graph draws each binding as a row: the sources on the left, the operator in the middle (coloured by family; a `*`
marks one whose behaviour is known from its stored fields only), the targets on the right.
An end is written as the element it starts at, then its path: `Caption.Text`, `self.GameContext.<2b2357a9>`,
`own.Title`, `constant 0.5`.
`.x` / `.y` / `.z` is one axis of a vector.
By default the graph shows the bindings of the selected element; View > Show all bindings shows the file's.

- **Right-click an operator**: change the operator, or remove the binding (an end that no other binding uses goes with
  it).
  The families are Assign, Numerical, Maths, Casts and text, Comparison, Logical, Events, Enum and Arrays, with 63
  operators and what each computes.
- **Edit > New binding** (Ctrl+B): a source (one of the file's own custom properties, a built-in property or event of an
  element, or a constant), an operator, a target.
- The ends of a template are one index space in the file: the property paths, then the custom properties' containers,
  then the constants.
  The editor keeps it whole when ends are added and removed.

## View models

- **This scene's data**: the scene's data class as the game's script type files describe it
  (`data/script/types/generated/rdui/gameobjects/*.lua`), guessed from the scene's name (`maintitlescene` ->
  `CMainTitleSceneData`).
  Its fields, child objects and arrays open as a tree.
- **Field ids this file reads**: the paths through game objects that the file's bindings read.
  The ids are the game's; the type files give the names but not the ids.
  Right-click a class's field > **Name an id** gives an id a field's name.
  The names are kept in the project (`ui-edits/<game>-names.json`), and every path then shows them.
  Right-click a read path > **Bind it to the selected element's property** makes a binding from it.
- **UI data classes**: every class of the type files, found by the filter.
- **Script readouts**: **Load a script list** reads a `script-api.json` (a script library's functions).
  A readout can be added to the file as a custom property of its type, which the library can then fill.

## Sample values and placeholders

Every value the preview read where the game would give one is listed with its path.
Write a value, and the preview shows it at once.
The files' own preview data for lists (`DataSource` values) seeds the list.
The values are kept in the project (`ui-edits/<game>-samples.json`; the keys start with the file they belong to).

**Placeholders** (View > Fill unbound data with placeholders, on by default): where a binding reads a game value that
has no sample value, a value of the kind the binding needs is made up.
It is kept with the samples and marked as generated (grey and italic in the panel).
The kinds are:

- a text whose length suits the target (a header short, a description long);
- a plausible number (a percentage 75, a count 12, money 1500);
- a real icon of the game for a picture named at run time (a light tile named after its slot where the game has no icon
  files).

Each binding gets the placeholder of the kind it needs, also when another binding reads the same game value as another
kind.
For example, a label's text and a picture's visibility from one value get a text for the one and `true` for the other.
So what the preview shows does not depend on which part of the scene was placed first.
The panel lists the value the first one made.
Write a value to keep your own; right-click > Reset to a placeholder drops it again.
With the fill off, the scene shows only the values set by hand.
An enum nobody knows then stays unknown through the operators: no entry is picked, what its bindings would write
keeps what the file stores, and the design view outlines each such widget as set at run time (as a loader without a
value). A value from a binding that does not depend on it clears the mark.

**The typical state**: the placeholders make one coherent state of the scene, by evaluating the bindings with them,
never by the widgets' names.
A flag takes the state its name says (`state_for`).
A lock is off (unless the preview's settings lock it), and an error, a warning, an invalid or empty value and an edit
mode are off.
A designer's test switch is off too (a whole word `Test`, `Debug` or `Dummy` in its name: `ActivateTest`).
The game never turns one on, and its magenta "Holder" stand-ins stay hidden.
Their opposites are on.
Where the flag's own name says nothing, the name of what it feeds says it, through the operator (a flag inverted into
`IsUnlocked` is false).
After that come the other bindings of the file that read the same game value (one value, one state).
Last comes the flag the target stores (a layer the file keeps hidden, such as a drag hint, stays hidden).
A flag none of these says is not made up: nothing is written, and what it feeds keeps its stored or declared default.

**How long a list is.** The first of these that says something counts:

1. elements named by a value set by hand;
2. the game's data, where it holds the list;
3. the count the baseline recorded for the list (also in Play mode);
4. the rows the files store (preview values);
5. one element, the item the list's file stores.

The same coherent state follows these rules:

- An enum loader given a value none of its children has shows none of them, as the game does (a lock loader set to
  "unlocked").
  It shows no entry while the value is unknown.
- A component's property that the widget does not store reads the default its component file declares (a UI scale of 1,
  no gamepad).
- A computed component gives what the game works out from its inputs: `Math`, `NumberToString`, `ImageSizeInfo`,
  `IconTypeInfo`, the list index exposer and the selection pair
  (UI reference, its components page, "Computed components").
- What a placing file writes into a field of a placed file's object (a text file's text plane, alignment and sizing)
  reaches that file.
- A label's alignment, sizing and overflow follow what its bindings write.
- One entry of a group is selected, the first.
  This is a list's first element, or a menu's first access button (the options scene's first tab, the construction
  menu's buildings).
- A two-way binding between a widget's state and the game's data starts from the data.
- A game object is one object in every file that holds it.
  A field any of them writes reaches the others, down, up and between sibling files (an options tab's text width, an
  object menu's background height).
- A label's shown text and its size are read as laid out.
- A list's `ValueCompare` gives every item the smallest and largest value of all items (the widest tab).
- An enum nobody knows reads its first entry (a popup closed), as a placeholder: it is kept with the samples under the
  binding's source and marked as generated, and a value written there is used instead [I].
- An intro animation has run.
  A panel that slides in stands at its end, and an animation the scene's show event or opening starts is run where it
  fires, with what its events then start ("Animations, their events and Timers").
- A page an animation fades in counts as shown .
- A hover overlay stays hidden: the pointer starts its animation, and whatever else starts it waits for a game value
  to change (the online status bubble).

Values held from a running game win over all of it.

The typical state holds these rules: list lengths by evidence (not a fixed three), no made-up flags (not `true`) and the
pointer's own events in the hover rule.

## Numbers and variables in the preview

**Variables of a game text.** A line of the game's texts may hold variables. The forms in 117's texts are:

- `{expression}`, a value the game computes (`{AssetData(...).Text}`);
- `{expression ~Format}`, a number with one of the game's number formats;
- `{}` and `{0}`, holes the game fills;
- `{:.0f}`, a hole with its own number format (one line: "Saved {:.0f} minutes ago");
- `[...]`, an older form.

No line uses `%d`. The preview shows a variable as the text writes it, in the scene's language: "Vor {:.0f} Minuten
gespeichert". Another line named by `{Text:GetText(id)}` is read in.

**View > Sample values for variables** (off by default, kept with the editor's settings) fills a variable whose kind the
text itself states: a number format, or `{:.0f}`. The words, their order and their spacing stay the language's. Every
other variable stays as written. The layout checks keep stand-ins of their own.

**Fields typed as numbers.** A text that would get a filler, for a field the game's data classes declare `integer` or
`number`, shows a sample number instead, with the switch on or off. It stays a placeholder, and the baseline may
replace it. Any other field keeps its filler.

The sample digits are fixed: `123,456`, `1,234.5`, `45%`, `12:34:56`. Each convention comes from:

| Convention | Source |
|---|---|
| Thousands separator | the language's texts: the mark most of their grouped numbers use |
| Percent sign and the blank before it | the line `-6914956557277510909` |
| Duration units and their blank | the lines `-6905965016664578727` (minutes) and `-6917256706937648016` (seconds); two units, as the `Duration` format of `UIConfigTextStyles` (22483) is described |
| Clock | `HH:MM:SS`, as the `Time` format is described |
| Digit limits and signs | the format's name, as `UIConfigTextStyles` defines it |
| Decimal mark | no text shows it: the mark the grouping leaves free, else a point for English and the Asian languages and a comma for the others [I] |
| The blank between two duration units | the Toolbox's own choice [I] |

**Numbers the baseline recorded.** A plain number the recordings hold for a label is never shown. The preview keeps its
shape: as many digits and decimals (up to six), its signs and marks (`/`, `:`, `%`), written as the language writes
them. `+40 %` shows as `+12 %`, `1.416` as `1.234`. It is a typed placeholder. A recorded text, picture or flag is
shown as before. Over the 195 scenes, 18 widgets in 10 scenes take such a sample.

`TimeStamp`, `RomanNumeral`, `Speed`, `Multiply100` and `RoundedEstimation` stay as written: their results are not
known.

Measured over the 195 scenes: no drawn label holds a variable in the design view. Three fields get a typed number, all
`integer`, and one of them is drawn (the Hall of Fame's fame). Nearly every other filler stands for a field declared
`string`, which says nothing about numbers.

Note: built; the recorded numbers' shapes the same day (before, the recorded value was shown).

## What the preview assumes about the player

Where a scene shows the player's game, the preview assumes Anno 117's campaign in its late game.
The player is Marcia, with everything unlocked and researched, mouse and keyboard, every DLC of the install, and single
player in Latium.
The values are `uiengine/previewdefaults.py` (`Defaults`); what each setting can take is read from the game's assets
(`uiengine/previewcatalogue.py`).
**Live values and recordings win over all of them**, and so does a sample value set by hand.

How a value reaches the preview:

- **Components the game fills from the player's state** get the player's value instead of the one stored in the file.
  `PlayerRegionInfo.CurrentRegion` gets the region (Latium: `halo.Province` Roman).
  `Platform.IsGamepadModeActive` and `Platform` get the input (mouse: false, PC).
  `PortraitResolver.PortraitImage` gets the portrait of its `PortraitGuid`, else the player's (the
  UI reference, its components page).
  This holds for a component on a widget file's own root as well: the hairlines and deco borders of 117's panels read
  their region there, so they are Roman in Latium and Egyptian in Aegyptus.
- **Placeholders by name**: a made-up value whose source or target names a value of the player's game takes it.
  This covers a character's name (`PlayerName`, `EmperorName`, `RivalName`), money, a stock, the emperor's reputation,
  and a gamepad, multiplayer or DLC flag.
  A run-time picture whose slot names a character gets its portrait or emblem.
  The slots are `PlayerPortrait`, `EmperorPortrait`, a bare `Portrait` or `Portrait_Encounter` (a rival's, as the game's
  governors' bar and diplomacy show other participants there), and `logo` (the player's emblem).
  `2dPortrait` is an icon, not a face.
- **Locks**: a lock flag is off while everything is unlocked.
  A lock flag under a game object shows when an asset GUID given under that object (a sample value) is in the locked
  list.
  Below the late game (campaign start, a tier), a lock of an asset the preview does not know shows.

| Setting | Default | Source |
|---|---|---|
| Player | Marcia (participant 41 `Profile_Human_00`): portrait 38962 `portrait_marcia.png`, emblem 125990 (Secretive Sphinx), colour 91304 Lapis Lazuli (38, 97, 156), no title | the Portrait and PlayerLogo assets; the colour's `ParticipantUIColor`; confirmed by a campaign save's slot 0 (name Marcia, colour, logo, portrait, start session 3245) |
| Banner | logo colour 91307 Celtic Green, shape 92736, pattern 92738, background 92740, stripes 92742 | the campaign save's slot 0 |
| Emperor | Emperor Lucius Augustus (31721), portrait 33070, emblem 77590, colour 91314 Falernian Red; reputation 0 (Casual), Peace | the campaign's start emperor, act 1 (`setup.SetupStartEmperor`, as a Marcia save has him); chosen. Gnaeus Firmius Calidus (31637) reigns from act 2 on and in the endless game, Julia Augusta (31722) is the third; all three stay in the catalogue's emperor list |
| Rivals | Tarragon (31100, Latium), Athr Iorgwyn (31102, Albion), Concordia (31104, Latium): portraits, `CompanyIcon` emblems and `DefaultColor`s of their participant assets; Peace [I] | the campaign's quests name them (act 2's Athr side quest, act 3's Saturnalia with Tarragon and Concordia) |
| Pirates | Caeso Regulus Syracus (37495, Latium), Voada of the Scathach (37494, Albion), Kandis of Kashta (153069, the Nile region: portrait 153091, emblem 153101, colour 158239; Aegyptus DLC); War [I]. A scene in a region first shows that region's pirate | `Difficulty Preset Campaign` (41206) lists Caeso and Voada, Kandis is the Aegyptus DLC's pirate; absent from the catalogue's pirate list when the DLC is not installed |
| Progression | late game, all unlocked; every tier reached with late-game residents [I] (Latium 1,500 / 1,200 / 800 / 400 ...) | chosen; the tiers are the `PopulationGroup7` levels |
| Research | all researched, a repeatable node once | chosen |
| Input | mouse and keyboard | chosen |
| DLCs | every DLC the install has | chosen; the list is the `DlcController`'s |
| Session | single player; the campaign's setup: `Difficulty Preset Campaign`, map type 43182, seed 211, start in Latium (3245), each `Setup...` option as the campaign save holds it (taxes Spare, ...) | chosen; the save's `header.a7s` |
| Region | Latium | the campaign's start province [I] |
| Season and weather | the game's default | [I] |
| Island | a large one of the player's | [I] |
| Object of an object menu | the residence menu: Patrician Residence (3145); the production menu: Jeweller (3192); every other menu: the first object of its kind in the install | [I] |
| Money and goods | 250,000 and 500 of each good | [I] |

**The store** (`previewdefaults.CStore`, one per open game, `window.preview_store`): nothing of a user's save is needed
or read.
The user's changes are kept per game in the Toolbox settings (`apps["ui"]["preview"][<game>]`), or in the project
(`ui-edits/<game>-preview.json`, `keep_in_project(True)`), which then wins.
Only what differs from the campaign is kept.

- **Read**: `previewdefaults.current(ctx)` gives the `Defaults` of a preview (`layout.Context.defaults`).
  On it are `player()`, `cast(role)` (player, emperor, rival, pirate), `option("setup.<Tag>" | "banner.<Part>" |
  "title.<...>")`, `region_name()`, `reached()` (tiers and residents), `is_locked(guid)`, `researched(node, tier)` and
  `portrait_of(guid)`.
  `placeholders.is_locked(ctx, key)` is the lock rule.
- **Write**: `Store.set(name, value, play=False)` with a field of `Defaults` (`input`, `region`, `progression`,
  `locked`, `tiers`, `characters`, `player_name` ...) or `options.<name>`.
  `is_play_mode=True` marks a choice made inside a scene, which `reset(is_played=True)` undoes.
  `reset(name)` puts one value back, and `reset()` puts all of them back.
- **Change signal**: every change calls `Store.listeners` with the new `Defaults`.
  The window's listener gives them to the preview, drops the placeholders made under the old ones and lays the preview
  out again.
- **Choices**: `previewcatalogue.read(game)` reads an opened asset game, off the window's thread (the window keeps it as
  `preview_catalogue`).
  It gives the characters by role, the profile customization's portraits (20), emblems (45, the game shows 41 of them),
  colours (12), banner parts and title words, the provinces, the tiers by region and the DLCs.
  It also gives the assets locked at the start (`DefaultLockedState`: 47), the research nodes by category with their row
  (211, 14 repeatable) and every `Setup...` option with its values.

What the data does not say: which building a tier unlocks.
A `FeatureUnlock` names a population count, but nothing names the `FeatureUnlock`.
So a tier preset sets the tiers and leaves the locked list to the user.

## Game data in the preview

**View > Fill from the game's data** (on by default, the choice is kept): where a scene shows what the game fills at
run time, the preview takes it from the installed game instead of a placeholder.

- The quick tools wheel shows the eight tools and buildings pinned for the player's region, with their icons.
- The religion scene shows the patrons (Ceres, Neptune, Mars ...) with their icons, artwork, devotion effects and the
  "Exalted Patron" texts.
- The options scene shows one tab per options page and the entries of the open page.
- The construction menu shows the region's categories: infrastructure first (the crane), then one per tier with its
  residents' portrait and tier number, each with its buildings.
- Every object menu (`om...scene`) shows the name, icon, category and fields of the object the Preview settings chose
  for its kind ("Object menus" tab).
  The kind is the game's own: the selection type of the objects that open the menu.

A list shows as many entries as the data holds, up to what the list shows.

- **Which value wins**: live values and recordings, then a value set by hand (or the file's own preview data), then
  the game's data, then the baseline of the values the game showed (below, where the preview would otherwise make a
  value up), then a placeholder.
  A list is the exception: the rows a list file holds for the editor give way to the game's list, and only a row set
  by hand keeps the file's own list.
  The baseline gives no text to a label a tooltip's data fills (above).
- **Where a value came from**: Properties lists, on top, what the selected element is given by the open file's
  bindings and where each value came from.
  The sources are live from the game, recorded, the game's data (the asset and its field), a sample value or a
  placeholder.
- **How it works**: the preview follows a binding's path of fields from the scene's data object.
  It names the fields (by the game's field table in the index folder, where there is one, and by the names given in
  View models).
  It reads the asset that path stands for: the scene's own config asset (`QuickToolsScene`, `ReligionScene` ...), the
  element of a list, or the object an object menu shows.
  A run-time value (money, a patron's belief) comes from the Preview settings or from a typical value of the game's
  data.
  
- It reads the game's asset index (the Assets app's, built once and kept in the workspace) off the window's thread
  when a game opens.
  The preview lays out again once it is there.
  A scene with game data places more of its parts apart (a quick tools wheel about 5 s, the options scene about 40 s,
  the first time).

## The baseline: what the game showed in many sessions

Without a running game, the preview makes a value up wherever a scene reads one at run time.
The **baseline** (`uiengine/baseline.py`, the shipped file `uiengine/data/ui-baseline-117.json`, **View > Use the game's
typical values**, on by default, 117 only) fills such a value with the one the game itself held most often.
It never replaces a value the preview computed: where the two differ, the computed one is shown, and
**Layout checks** lists the difference as a `recorded` finding.

**Where it comes from.**
The source is 5,181 recordings of the widgets of the running game, mostly in German.
They are kept per widget file and widget (its name CRC, as live values match).
Where the placing context (the container that places the file) changes the value, they are kept per context too.
For each, the baseline keeps the value held most often across the recordings, with its share.
Several widgets of one file in one recording (a list's items) share that recording's one vote.
So a widget that shows a different text per item is not given one of them.
Two game builds are among the recordings: update 3.0 (3,821 recordings) and update 3.0.1 (1,360).
None is of update 3.0.2.
A game update changes texts, pictures and visibilities, so where at least two recordings of the newest build hold a
value, that build alone decides it, and the older recordings count only where the newest has too few.

Held out against the newest recordings, the build rule raised the texts the baseline gets right from 106 to 156 of 295
and its wrong pictures fell from 619 to 482 of 10,421 (see "Measured" below).

**What it holds** (references and plain values, no game content: a text id is not its text, a picture is a path, no
picture is stored).
The file is regenerated from the recordings by a script of the maintainers' tooling.
It names the build, the dates and the counts.

| Field | Value | Kept when its share of the recordings is at least |
|---|---|---|
| `t` | a label's text as the id of its line (the line is read in the language of the preview) | 50 % [I] |
| `n` | a text that is no line and has no letter (`0 %`, `12/20`; the preview shows its shape only, "Numbers and variables in the preview"), and "" for a label the game left empty | 80 % [I] |
| `r` | a label that showed a campaign character's name: the character's role and place in it (the cast of the Preview settings gives the name) | 50 % [I] |
| `i` | an image's `DynamicImageId`: a game path, or "" (the game showed none) | 50 % [I] |
| `p` | an image that showed a character's portrait or logo: role, place, which (the Preview settings give the picture) | 50 % [I] |
| `v` | whether the widget is visible | 60 % [I] |
| `c` | how many items a placed list or grid held: its most frequent count while it held any, 0 where it never did; used only where nothing is known of the list's items | none |

Left out on purpose:

- a text with letters that is no line of the game (a player's, island's or quest's name, a number with a unit);
- run-time pictures (`rtt_<n>`);
- visibilities from a recording of a scene that was loaded but not shown (under 5 % [I] of its widgets shown), or below
  a hidden widget.

**Own values of a widget file** (the section `own` of the file): per widget file and own property, an
enum entry's id (kept at 50 % [I]) or a plain number whose property name says nothing of the player (80 % [I]; names
with money, amount, count, price, time, index, id and the like are left out). The preview starts the file's own
property with it where the placing file gives nothing, and a binding that read only a value the preview made up
(a sample) no longer writes over it. One rule of precedence: **what the placing file gives > what the recordings held >
what the preview makes up**; a value any other binding computes from known values still wins over the recorded one.
A text, a colour, a vector and an object are never kept, and a flag is not either: measured, a file's flag hides what
another placement of the file shows (the religion scene lost 161 of the 284 elements the game shows with them on).
The counts of the shipped file are 1,986 widget files, 11,494 widgets with 16,043 values, and 708 context entries,
and 6,479 own values of 1,355 files (790 enum entries, 5,689 numbers).
The values are 10,060 visibilities, 5,255 pictures, 302 texts, 268 item counts, 141 plain texts and 17 characters.

**How the preview uses it.**
The order of sources is:

1. live values and recordings;
2. a value set by hand;
3. the baseline, where the preview would make a value up;
4. the Preview settings' campaign data, for what is per player or per session;
5. the game's data;
6. a placeholder.

The baseline fills three things and reports two:

- A label's text that would be a filler, or none, shows the baseline's: the line of its id in the preview's language, or
  the plain text.
  A stored designers' text such as `!Reset` counts as a filler here.
- An image that would draw a stand-in for a picture the game names at run time shows the baseline's picture, or none
  where the game showed none.
- A list or grid that neither the files nor a value set by hand give any item has as many as the game held (`c`). A
  list the game never filled then shows none, so a scene that is nothing but such a list draws nothing (the on-screen
  bubble, banner and multi-screen area scenes). Set an element's value by hand, or switch the typical values off, to
  see its item.
- A visibility a binding computed that the game held otherwise is **reported**, not replaced.
- A list's count from the files or the game's data that the game held otherwise is **reported**, not replaced.

A value the game's data, a file or a binding gave is never replaced.
The game's data and the baseline agree where both exist, and the game's data is exact for the open scene.
A baseline value that does not resolve on the install is skipped (a line or picture another build or DLC set does not
have).
Play mode, live values and recordings win over all of it.
The Properties "where a value came from" list is not changed, because the baseline is the preview's own fill.

Note: formerly the baseline also replaced computed visibilities and list counts. The counts measured below
were made with that behaviour, so they are no longer what the preview does.

**What is per player or per session** comes from the Preview settings' campaign data, not from the recordings.
This is the player's name and portrait, the rivals, the emperor and the pirates (`previewdefaults`).
The baseline keeps only the role of a character a widget showed.
The preview also takes a name field the player types into (`Text_Input`, `NameInput`), a character's, session's or
province's name, and the number of players from there.

**Measured**, on 117's 195 scenes, in English, with the default Preview settings and no recording.
The count is the same before and after.
It differs a little from the table below it, which also counts empty texts.

| What the preview draws | before | after |
|---|---|---|
| texts drawn | 1,834 | 1,630 |
| filler texts | 1,057 | 875 |
| picture slots (a stand-in icon) | 1,112 | 811 |
| pictures the game names that this install has | 7,557 | 7,906 |
| pictures the game has no file for | 7 | 11 |
| stored texts of the files (`!Headline`) | 55 | 68 |
| picture items drawn | 37,234 | 36,290 |

The Preview settings' part alone takes 2 more fillers off (1,057 to 1,055).

**Measured**, against the newest recordings (update 3.0.1, 21 scenes), with the baseline made from the
recordings before them, so it did not see them.
The table counts the values the recordings hold for a widget and what the baseline holds for it.

| Value | version | right | wrong | no entry |
|---|---|---|---|---|
| texts | all recordings together | 106 | 8 | 181 |
| | newest build decides | 156 | 24 | 115 |
| pictures | all recordings together | 9,477 | 619 | 325 |
| | newest build decides | 9,621 | 482 | 318 |
| visibilities | all recordings together | 5,854 | 100 | 125 |
| | newest build decides | 5,851 | 81 | 147 |

What is still wrong is mostly a widget one placing styles differently: the construction menu's button backgrounds
(a round or a square shape) and the region's hairlines (Roman or Egyptian).
Their placing context does not name the style.
The preview's own bindings give these where the file's own properties are filled.

**What is left.**
875 fillers and 811 slots stay.
They are where no recording holds a value the game showed in at least half of its sessions:

- a script's text (a quest objective, a headline);
- a name or a count that differs per game;
- a list's item icon (the asset the item stands for: a plan per scene would give it);
- 46 scenes that the recordings do not cover.

The fewer texts drawn are labels the game showed empty or hidden in nearly every recording (the construction menu's
nine filler labels).
Two scenes show no picture at all now: the two gamepad prompts, which the game hides on a mouse.
The **stored texts** went up because a label the game showed is now visible.
Not built: the check against the game for 1800 (no reference of its state exists).
Also not built: flags beyond visibility.
What a count or a flag is in a typical state is `placeholders`' and the Preview settings'.

**Measured**, over the 195 scenes in English, with list lengths by evidence, no made-up flags and the
hover rule, against the state before them: placeholders 15,134 to 12,282, filler texts 917 to 710, stand-in pictures
666 to 651, draw items 34,168 to 30,487. The object menus' headers sit on their bodies, without the loose entry bars
three made-up buffs and footer entries drew.

## Interface size

**View > Window shape > Interface size** places the file as the game does at each size of its interface-size option (the
choice is kept; 100 % is the default). The sizes are the presets of the game's own scaling asset, listed by name with their
factor, read from the opened game and not built into the editor. The game has six; a size cannot be added, and the menu
says so. The game's options menu has an entry for five of them, so the last one is marked as not offered there.
**Take a mod's size changes** reads the operations of a mod folder over that asset by the mod loader's rules and shows the
changed factors, with the game's own beside them and the mod that set each. The kept size follows the preset it was
chosen as, so a changed factor moves the preview. Whether the game applies a mod's change this way is inferred.
The preview scales what the game scales: the files that read the option copy it into the scale or the size of their
widgets, and some bound it (a bar takes the option up to 125 %).
Texts scale with it, a full-screen scene or a version label does not.
Window shape and interface size are independent: the shape stretches the whole scene, the size scales single widgets.

## Sizes the game computes from its data

Some sizes in a scene are not designed but computed at run time from the data a scene shows.
The clearest case is an object menu: its header is designed 366 wide, the running game shows it 284 wide, because the
menu's background reports its width (300) and the header takes that.
The preview does the same: the controller's write into the header's data reaches the header, so an object menu opened
as a scene shows the game's header width.
Open the header file on its own and there is no menu, so it shows the designed width.
Other cases are the rows of an object menu (buffs, footer, production lines), list item counts, and texts and pictures
the game fills.
The preview uses the recorded values of the baseline where it has them, and a sample otherwise.
Where neither is there, an element keeps its designed size and shows as off in the layout check.

What the preview does not do yet: build sample data shaped like the game's data for each scene (an object menu's
object, a list's items) and let the bindings compute the count from it.
Until then, such a count is a sample or a recorded value, and a mismatch there is not a mistake of the file.

## What the preview fills, and what stays a sample

Counted offscreen over every scene of the installs (117: 195 scenes; 1800: 303), in English, with the default
preview settings and no recording.
A **filler** is a text the preview makes up ("Lorem ipsum ...").
A **picture slot** is a picture the game names at run time, which the preview stands in for with an icon of the game
picked by the slot's name (not the picture the game shows).

| What the preview draws | 117 before | 117 after | 1800 before | 1800 after |
|---|---|---|---|---|
| texts drawn | 2210 | 2195 | 7616 | 7624 |
| filler texts | 1266 | 1058 | 4538 | 4217 |
| text ids shown raw (`[id]`) | 0 | 0 | 576 | 0 |
| stored texts of the files (the designers' own, `!Headline`, `asdsad`) | 125 | 95 | 1166 | 756 |
| pictures the game has no file for | 737 | 86 | 4072 | 18 |
| of which a filler text taken for a picture name | 651 | 0 | 4054 | 0 |
| picture slots (a stand-in icon) | 414 | 1114 | 237 | 4291 |

What changed, each rule read from the game's files (`labels.py`, `scope.py`, `placeholders.py`, `uifiles.py`):

- **A label with a text id shows its line.**
  The game shows the line a `LocalizationId` names, and the label's stored `Text` is only what the editor showed.
  The preview used to show the stored text first (`!Pyramid Restored` for the line "Pyramid Restored").
  The line wins over any text a binding writes as well, a filler or a designers' text such as `!Game is paused`.
  Every label of the game's recordings that held both a text id and a text showed the line (202 labels).
  A binding that writes an empty text id clears it, and the label shows its text then.
- **1800's text ids resolve.**
  1800 numbers its texts (`<GUID>5998</GUID>` in `data/config/gui/texts_<language>.xml`, the id a decimal number).
  The preview used to read 117's tables only, and drew 576 labels as `[5998]`.
- **A text property that ends in a picture is a picture slot.**
  This covers a string property a file binds into an image's `DynamicImageId`, or hands on to a placed file that does.
  It also covers a string property named like a picture (`Icon`, `Portrait`, `Model2D`, not `IconText`).
  These used to get a filler text, and the picture they fed was a grey box named "Lorem ipsum dolor sit amet" in
  Checks.
  Now it is a picture slot: a game icon (or the game's data where a scene plan gives it).
- **A game field's name names its filler.**
  A filler used to take its kind from the target alone.
  Now the source's game name (`Amount`, `PlayerCount`, `IsLocked`, `Icon`) is read from the field table.
  So a count is a number, an id is a number, a flag has the state its name says (a typical state, see above), and a
  field that is the target's text id stays unfilled.
  About 470 image layers fewer are drawn in 117's scenes than before, because flags that were `true` by default (a
  visibility) take their name's state.
- **A game object is no text.**
  A list's reference reaching a label drew `SGameObjectRef(...)`; it is empty now.

**What stays a placeholder, and why.**
This is about 117.
Every one is a value the game has only while running, or one the files do not map to an asset.

- *Texts, 1058 of 2195.*
  The leaf names, by count, are:
  `Text` of a text object (760: a headline, a description, a button's line, set by the scene's script), `ButtonText`
  (84), `Value` (56), `ButtonAction`, `FeedbackLabel`, `CurrentValue`, `TimerValue`, and a name typed by the player
  (`Text_Input`, `Name`, `IslandName`).
  The values are the running game's state, a script's choice of a text line or a player's input, and no file names
  which line.
  The texts a scene's config asset or the five plans (`gameplans`) hold are filled.
  No other scene has a plan.
- *Picture slots, 1114.*
  An `Icon` of a list element (a good, a building, a research node) is the asset that element stands for.
  It is known only with a plan for that scene.
  The stand-in is an icon of the game's own folders for the slot's name, never a blank tile.
- *Stored texts, 95.*
  A designers' text the label keeps and no line replaces (`asdsad`, `!Subline`).
- *Pictures the game has no file for, 86.*
  These are image assets and widget files the shipped game does not carry (the scenes' notes say "not in the game"),
  and the DLC category picture of an uninstalled DLC.
- *Numbers and flags.*
  A count, a progress, a timer or a selection is a typical value by its name (see above).
  Only a recording or the Preview settings give the real one.
- *An object menu's object.*
  every object menu (`om...scene`) shows its object's name, icon and texts: the object the Preview
  settings chose for the menu's kind.
  The kind is the game's own table of selection types.
  Until then only the residence and the production menu did, so the counts above still hold fillers for the other 23.
  only the object's own fields take its name, icon or GUID: the header's headline and icon, the unit's
  overview icon, a generic or defensive menu's icon and the header's info corner.
  Its buttons, tabs, goods and popups keep their own texts, and a widget file's own property is not the object.
  The sub-headline is the category the asset names, and empty where it names none.
  The footer's upkeep and a production's inputs, output and by-products are the asset's lists (`FactoryBase`,
  `Maintenance`); a list the asset leaves empty is empty, not three made-up rows.
- *Options entries, the explainer popup, the pause menu, the construction menu's pins.*
  an options entry takes its class from its `Element/Template` and shows its label's text, the info
  panel shows the first entry's headline, description and picture, the explainer popup is its first asset (topic,
  pictures, texts, the speaker's portrait), the pause menu's list is the ten buttons the install names (the stored rows
  of the list file give way to the game's list) and the construction menu has its three pin groups and its ornament
  category.
- *Portraits.*
  A portrait picture takes a character where the path of its field names says whose it is: the emperor's, the other
  participant's of the diplomacy scene or the player's.
  A building's, a trader's or a war side's portrait stays a stand-in.
- *Typical states added.*
  An info corner popup stands closed (`IsVisible` off, `Data.InfotipGUID` 0).
  A tooltip's text is not given the one text the game showed in many sessions, because it changes with every hover.
  A blur strip's colour (a designer's green) is not drawn where the scene behind is off: the game never draws it.
- *Measured over the 195 scenes* (English, campaign Preview settings, against the state of the same
  morning): placeholders 14,511 to 15,607 and values from the game 10,555 to 9,586.
  The object menus alone: 4,649 to 5,118 placeholders and 4,844 to 3,624 values from the game.
  The drop is the point: 1,345 values were the object's name, icon or description where the game shows something else.
  Another cause is that the construction menu now holds its pins and ornaments (141 more values, 582 more
  placeholders: each button has its flags).
  After the changes the frames hold 859 filler texts and 683 stand-in pictures.

Open (not built): a plan for the scenes whose lists are assets (the goods, the research nodes, the shop's packages).
Also open: 1800's field table.
Its fields stay unnamed, so a filler there takes its kind from the target alone.

The counts above were taken before the changes listed with them. The rule about text ids was seen in the game.

**Held against the game.**
18 of the most seen scenes were placed in German (the HUD bars, the construction menu, six object menus, the
notifications, the minimap, the info tip, the quick tools, the governors' requests, diplomacy, the trade routes, the
goods transfer and the options).
Each was held against the newest recording of the scene in which it was shown.
Per widget file and widget, the values the recording holds were counted against the values the preview gives the same
widget, every placing of it counted.
These are the texts of a game line and the pictures of the widgets the game showed, and every visibility.
The preview's region was set to the one the recording shows.

| | texts | pictures | visibilities |
|---|---|---|---|
| before | 16 of 125 | 4,090 of 7,314 | 10,463 of 18,367 |
| after | 22 of 125 | 4,140 of 7,314 | 10,464 of 18,367 |

What the preview still gets wrong, by cause (after):

| Cause | texts | pictures | visibilities |
|---|---|---|---|
| a list's items the game fills at run time that the preview does not place (markers, goods, routes, a category's buildings) | 47 | 2,969 | 7,526 |
| a made-up value (a filler, a stand-in picture) | 26 | 99 | - |
| a style one placing gives (a round or a square button) | - | 59 | - |
| a style of the region (Roman or Egyptian hairlines) | - | 0 (42 before) | - |
| a designers' text where the game's line has no id in the files | 13 | - | - |
| another value (the session's state, another item, another building) | 17 | 47 | 377 |

What changed, each rule read from the game's data or its recordings:

- A component on a widget file's own root takes the player's state as one on an instance does: the region's hairlines
  and deco borders.
- A label's text id wins over any text (above).
- The construction menu holds its categories with their own pictures and tier numbers .
  The infrastructure category has no tier number, and the preview shows none there either.
- A field that names another asset (`InfotipGUID`) is no longer given the node's description.
- The object menus other than the residence and the production menu no longer show the jeweller's name.
  The residence and the production menu show the building's category under its name.

What stays a placeholder, and why:

- *Run-time lists*: the minimap's markers, a warehouse's goods, the trade routes, the diplomacy partners.
  These are the session's state, which no asset lists.
- *A category's buildings*: the game shows the selected category's buttons by an animation that its list selection
  starts.
  The preview's list does not select an item yet, which is the layout's part.
- *The HUD bars' attribute rows*: their files read paths that start at the file, not at the scene's data object, so no
  plan reaches them.
- *The other object menus' objects*: built since (above, "An object menu's object").

The measuring driver was scratch code and is not kept.

## The language of the game's texts

The **Preview settings** panel's **Game language** picks the language of the game texts the preview shows.
The twelve languages 117 ships are English, German, French, Italian, Spanish, Polish, Russian, Brazilian, Japanese,
Korean, Simplified Chinese and Traditional Chinese.
The choice is kept per game with the other preview settings.
The default is English.
The game keeps the player's own choice with the account, which the Toolbox does not read.
It is not the Toolbox's own interface language.

- Every text the preview takes from the game follows it: a label's text id, the game's data (asset names,
  descriptions, effect texts) and the hints a scene names.
- **Fonts**: a label draws with its localized font's face for the language, as the game does.
  Chinese, Japanese and Korean use their own faces (no empty boxes), and the Latin and Cyrillic languages use the
  default face.
  No shipped language is written right to left.
- Wrapping, widths and cut-offs follow the label rules, so a longer language wraps where the game would.
- Live values and recordings keep the language the game had when they were taken.
  Where a recording carries its language and it is not the one shown, the status bar's note says so ("live: German").
  A recording carries it (`language`) when the game's answer names one.
  Today's link helper names none, so the note shows for a recording that was given one by hand or by a later helper.

Note: corrected: the `language` field used to be read from nowhere.

## Play mode

The **Design** / **Play** switch sits in the canvas toolbar and the View menu (F5 plays, Shift+F5 goes back to Design).
In Play mode the preview behaves as the game would, and nothing selects, moves or edits the file.
The View menu's **Show scene** and **Hide scene** raise the scene's `ShowSingle` and `HideSingle` calls, run the
animations each starts to their end and say in the status bar whether the file answers with `ShowCompleted` or
`HideCompleted`. A hide that nothing answers is reported, as the game would wait for it for good.
A scene that draws nothing at rest and reads lists or world data says that the game fills it at run time.
The pointer and keys work as follows:

- **Pointing** at a widget gives it the hover the game gives it (a mouse handler's `IsHover` and `OnMouseEnter`, a
  button's `OnMouseEnter`).
  **Pressing** adds the press, and **releasing** over it adds the release.
  What the scene's bindings start with them shows: a hover animation plays over time from the moment of the change (in
  the nested files too), a flag, a toggle, and what the animations' events and Timers then start ("Animations, their
  events and Timers").
- **A click** does one of these:
  - selects a tab (its bar's `SelectedTabID`; the pages bound to it switch);
  - flips a checkbox;
  - steps a toggle over its entries (`SwitchChoice`: the left half back, the right half on; the entries from its data,
    else its field's enum);
  - opens a combo box (its list shows under it, its entries from the game's data where the resolver has them; a click
    on one picks it and closes the list);
  - picks a radial wheel's segment.
- A **drag** moves a slider in its steps, a scroll bar's handle (the list bound to its `ScrollInfo` scrolls with it, or
  the content of the scroll panel the bar belongs to) and a draggable button (within its range; `DragStarted` while
  dragging, `DragStopped` at the end).
- The **wheel** scrolls a list (a grid by a row) and a scroll panel's content, no further than it overflows its mask.
  Ctrl+wheel still zooms, and the middle button or Alt still pans.
- **Pointing** at a widget with an info tip shows the tip at once (the game has no rest time), as the game's definition
  builds it, placed as its alignment says ("Info tips and sounds in Play mode"); an enabled `Blocker` in front hides it.
- **A button that opens another screen**: where its release goes into a field named `Open<Name>`, the scene
  `<name>scene` opens in the editor (still in Play mode).
  Otherwise the status bar names the field the click fires, or says that the screen it opens is not a scene file.
- **The scene's start**: the open file's animation that its `AddedToScene` event starts plays once and holds its end.
- **The keyboard**: Tab and Shift+Tab move the focus over the widgets that take a press (outlined in green), in drawing
  order.
  (The 2070 page's Tab key walks by the game's own rule instead, per parent by `TABINDEX` then `ZORDER`.)
  The arrow keys move it to the neighbour the widget names (`NeighborUp` and the others), else to the nearest widget
  that way, as a gamepad does.
  Enter or Space presses.
  Left and Right move a focused slider and step a focused toggle.
  Every key goes through the game's focus rules: the
  widget's `Focus` component or its type's focus properties, its focus group, and the highest `Priority` first.
- **The D-pad**: View > Arrow keys as the D-pad in Play mode (off by default, the choice is kept) makes the arrow keys
  the pad's D-pad.
  A scene whose `FocusNavigationConfig` switches the D-pad off then ignores them, as the game does.
  The editor reads no gamepad itself.
- **The interaction components** (the code is `uiengine/components/interactions.py` and one module per
  component, the rules inferred from the component names unless the coverage page says otherwise, "[I]" there):
  - A widget's **`HitArea`** shapes where the pointer reaches it (rectangle, rounded rectangle, ellipse, none).
  - A press outside a popup with an **`AutoClose`** gives it its `Close` event while the press lasts, unless it lands on
    or inside the popup or a widget with an **`AutoCloseException`** for the popup's `ID`.
  - A press on a widget with an enabled **`Drag`** that has a type is a drag (`IsCurrentlyDragged`) until the release; each
    **`DropZone`** whose `AllowedDragType` is the drag's `DragType` is valid and the first valid one under the pointer
    the current one; a release over it fires `DropSuccessful`.
    A press that never moved is still a click; the ghost is not drawn.
  - A popup's **`FocusRestore`** saves the focus that entered it or left it, and `RestoreFocus` gives it back
    (`RestoreOuterFocus` while the focus is inside, `RestoreInnerFocus` while it is outside).
  - The wheel over a **`Zoom`** map steps its target (`ScaleTarget`) by `MouseWheelZoomStep` within its limits and
    `CycleZoomSteps` goes to the next step (both inferred); `Scale` then glides to the target by 2 a second (the game's rule) on the Play clock, `Position` keeping the point under the pointer all the way, and a notch during a
    glide counts from the target.
  - The pointer over a widget with a **`MouseHandlerPosition`** gives `RelativeMousePosition` its place in the widget as
    a fraction of its box (within 0..1; at rest the declared value); `IsLeftMouseDown` and `IsRightMouseDown` are on
    while that button is held after a press on the widget, which gets it as the topmost widget with a mouse handler [I].
    A `Generate` of a **`RandomValueGenerator`** draws `RandomValue` between its bounds from a seeded generator of
    the preview's own (the game's is seeded from the clock) and the status bar says so.
  - **`RequestScrolling`** of a **`ScrollRequest`** scrolls the nearest panel to the widget's place in the content; a
    **`ScrollGroup`** marks the content a panel scrolls.
  - **`ListAnimation`** and **`SpriteAnimation`** run on a 100 ms clock from their start events (a sprite animation
    with `AutoStart` from the start of Play mode).
    An item's list animation fires `CountdownFinished` after its delay (and `LastElementFinished` for the last item);
    the file's bindings start the item's animations.
    A sprite animation stands at its first sprite and then shows the sprites on its picture (`UVScale`, `UVOffset`),
    keeping `CurrentSprite` and `Completed`; the Design view keeps the stored cut.
  - **`OpenURL`** of a **`Hyperlink`** does nothing in the game, so the status bar names the address and nothing opens.
    A right press on a widget with an enabled **`ContextMenuMarker`** turns its `ShowsContextmenu` on (the file's
    bindings draw the menu), and the next left press turns it off.
  - Pointing at a widget with a **`WidgetMarker`** shows the object it names, as a stand-in for the world object's tip.
  - In pad mode (the D-pad switch) a **`GamepadCursor`** takes the state of the widget with a mouse handler under it,
    the focus that takes a **`GamepadButtonPrompt`** shows the text of the first prompt that is set, from that widget
    outwards, in the status bar, and a focused widget with **`InputGamepad`** that consumes the pad's events keeps the
    D-pad from moving the focus on.
    The prompt widget fires its `Trigger` when it is released.
  - A **`DynamicWidgetRemoval`** on a list item that a binding waits on (`StartRemovingFromWidget` is read) starts its
    removal with the Delete key (the item with the focus, else under the pointer): the event fires, the file's animation
    runs, and the item leaves its list once the animation has set `RemovingCompleted`; the items after it move up
    (in the game the list removes the slot when its item array shrinks, which the preview's lists cannot do; the
    event `RemovingCompleted` finishes it).
  - A **`GamepadButtonPrompt`**'s `ButtonFeedback` is the key of its entry in the pad's hint strip [R] (that it says
    which button or action the strip shows is inferred [I]; no rumble): the status line adds it as a hex id, the strip
    is not drawn.
- **Text entry** (`uiengine/textentry.py`): a press on a **`TextField`** or **`SearchInput`**, or Tab onto
  it, gives it the focus and a caret at the end of its text; a press elsewhere takes the focus away.
  Typing writes the text live per key into `Text` and `DisplayedText` (stars with `PasswordMode`), a search box into
  `SearchText` (its `DeleteButtonVisible` on while there is a text, `TextInputFocused` while it has the focus, and its
  `DeleteButtonReleased` empties it); a two-way binding passes it on as a Preview setting like any control.
  The keys follow the game [R], except Backspace and which clipboard Ctrl+C, X and V use, which are inferred [I], and
  the last hop from the field's text to the widget, which is inferred too [I]: Left and Right, Home and End (the
  line's ends; with Ctrl the whole text)
  move the caret (Shift grows a selection), Up and Down a line in a `Multiline` field, Right at the end of a text
  field runs Enter's accept step [I], Ctrl+Left and Ctrl+Right jump over the letters and digits next to the caret (a
  blank is not skipped), Delete and Backspace erase (Ctrl+Backspace cuts the word), Insert
  switches to overwriting, Ctrl+A selects all, Ctrl+C, X and V use the field's own clipboard, Ctrl+Shift+C and V the
  system clipboard where `AllowSystemClipboard` is on, and a typed character stops at `MaximumCharacterCount`.
  Inferred, since the game's rule is not known [I]: Enter fires `AcceptTextInput` and lets go of the focus (`KeepFocusOnEnterKey`
  keeps it; with `Multiline` it is a new line), losing the focus accepts too (`AcceptTextOnLostFocus`),
  `NumericInputOnly` with `AllowNegativeNumbers`, `TimeOnly`, `SkipInvalidFilenameCharacters` and `AllowSquareBrackets`
  (off by default) filter the keys, and `InvalidInput` is on while the last key was refused.
  The text with the caret (`|`) and the selection (`[ ]`) shows in a line under the field, not in the field; a click
  puts the caret at the end (the mouse does not place it or select) and the caret does not blink.
  A search box takes Up, Down and Enter while it has the keyboard: Up picks the last entry (none picked) or the previous
  one, Down the first (none picked) or **also the previous one** (a quirk of the game, [R]),
  both wrapping, among the entries of `SearchEntriesVisual` [I: which list]; the picked entry's number shows in the line
  under the field and Enter's event for it is not fired (what the game does there is not known [I]).
- **Scroll panels** give the bindings that read their `ScrollInfo` real values: `Position`, `ContentSize` (the content's
  placed extent plus `Margin`) and `VisibleSize` (the viewport), each a vec2 [I for the unit].

**Choices the game keeps.**
Some controls write their value back into the game's data through a two-way binding.
These are an option, a difficulty, the profile's customization, a key binding and a tab the game remembers.
Play mode writes such a value into the Preview settings (`Store.set(..., is_play_mode=True)`).
It is named by the field's path of names (`play.optionsscene.GameContext ...`), never by the widget.
Every open preview and the Preview settings then show the new value, as the game would after the change.
The Preview settings list them under the tabs.
**Reset Play mode choices** (View menu, or the button in the Preview settings) clears them and what the session set.
A value no binding writes back (a tab of a page, a slider of the preview only) stays for the session.
Design mode never writes to the store.

**Smooth.**
Input changes Play mode's values on the window's thread.
The layout runs off it, one at a time, with the newest values winning and the last finished frame shown meanwhile.
A change places again only the lowest placing it reaches, at its place, and puts its items into the shown frame.
The file around it is placed again only where the placing's size or outputs changed.
A choice drops only what read that field and places the file once.

The times below were measured with the game's data.
Each run used the same steps: a tab hovered, clicked, left, a second tab hovered and clicked, the first hovered again.
The machine was loaded meanwhile.
A whole Design layout of `optionsscene` took 29 s in the quietest run and 60 s in the busiest.

| Step | `optionsscene` before | now, quiet | now, busy | `quicktoolsscene` now |
|---|---|---|---|---|
| first hover | 6.0 s | 0.54-0.63 s | 1.5 s | 0.18-0.22 s |
| click | 5.1 s | 1.8-3.0 s | 3.7 s | no change (the hover set it) |
| leave | 0.6 s | 0.10-0.37 s | 0.7 s | 7-10 ms |
| next hover | | 0.12-0.41 s | 1.1 s | 0.09-0.11 s |
| next click | 0.85 s | 0.20-0.58 s | 1.2 s | |
| hover again | | 0.11-0.28 s | 0.57 s | 10-12 ms |

On a loaded machine the times were:

- a hover took 0.30-0.43 s;
- leaving and hovering again took under 10 ms;
- a tab click took 3.8 s with the page it opens.

The click now selects the tab and switches the page .
The rest of a hover is the bindings of the files on the way, evaluated with the new values.
These are a tab's file and its button's, each run again for every step of its size bindings.
A click on an options tab widens the tab bar, so the bar's file is placed again too.
A tab's selected look in the options scene is checked against the game.
The code is `uiedit/playmode.py` (the switch and the window's side), `playinput.py` (what each input does) and
`playstate.py` (the values in the layout, the placing again).

### Info tips and sounds in Play mode

Added; nothing here was seen in the game.
A rule of our own is marked [I] with its reason.

- **The tip.**
  The widgets under the pointer are taken front to back (read from the game): the first with an enabled
  `InfoTip` that names a tip shows the definition `InfoTipGUID` names in the game's `data/infotips/export.bin`, alone;
  an enabled `Blocker` on a widget with none hides the tip.
  An `InfoTipArea` is no source: it is where a tip whose `InfoTipID` is one of the area's `ID_1` to `ID_10` that are on
  hangs [I: the ids and the flags share the ten names].
  A widget whose tip names no definition the game has shows the name and description of the asset it is about, or its
  text line.
  With no tip the game shows the hovered world object's tip; the preview has no world object, so a `WidgetMarker`
  shows the object's name as a line, marked as a stand-in.
  There is no rest time: the tip shows as soon as the pointer is on the widget.
- **The texts.**
  A text is the line of the game's tables its id names, or the literal text of the element.
  `AssetData(RefGuid).Text` (or a number for the asset) is the asset's name, and `GetInfoDescription` its description,
  both from the game's data.
  Any other expression reads the running game (a selection, a count, a decision) and stays as written; the card's last
  line says how many.
  No value is made up.
  The game checks each element's visibility before it builds it (the check is not known [I]), so every element
  shows here and the card's last lines say how many carry a condition.
  The card is at least as wide as the `InfoTipBalancing` asset's `InfoTipMinWidth`.
  The rows are the element kinds: the headline, the subheader and subline, paragraphs, label and value lines, the rules
  and gaps, a template's included tip.
  Images and progress bars are not drawn.
- **Where it hangs.**
  The tip's `InfoTipAlignment` names the point of the tip (an edge's middle, a corner, the centre) that sits on the
  anchor [R]: `Top` is its top edge middle, so the tip hangs below the anchor.
  The anchor is the pointer for a tip with `ShowOnMousePosition`, else the `AreaAlignment` point of the area [I];
  `AreaOffset` shifts the box and `AreaSizeAddition` grows it [I].
  A tip with none of these names hangs below and right of the pointer.
  The tip is kept inside the preview [I].
  The look of the card is the Toolbox's own [I]: the game's tip scene draws with its own pictures and styles.
- **In the design view.**
  View > Zoom and tools > Show the info tip of the selected element (off by default, the choice is kept) shows the tip of the selected
  widget beside its box, the same way.
- **The sounds.**
  Each `Sound` component whose `Play` turns true while Play mode runs posts the `Audio` asset `SoundGUID` names.
  The list in the preview's bottom left corner shows the last twelve: the widget, the asset's name and its Wwise event id
  from the game's data.
  With View > Play the UI sounds on (off by default) the first clip of the event in the game's banks is decoded off the
  window's thread and played through the Toolbox's clip player.
  A sound the data does not name, one no bank holds, a clip the editor cannot decode and a missing audio module each
  say so in the status bar.
  The event is played as one plain clip [I]: the game's switches, states and mixing are not run.
- **What it needs.**
  The tips and sound names need the game's data (View > Fill from the game's data).
  The code is `uiengine/infotipdefs.py`, `infotips.py`, `infotipplace.py`, `components/infotiparea.py`, `components/tipshow.py`
  and `components/sound.py`, and `uiedit/tipcard.py` and `soundplay.py` for the window's side.

### The backdrop a scene asks for

A scene with a `BackgroundController` asks for a blurred and a darkened backdrop ([I], not seen in the game).
The preview places the game's `blurscene` and `darkenscene` and draws them under the scene, in the design view and in
Play mode.
The first scene of the stack that asks decides; the preview has one scene, so `UnderThisScene` and `UnderLastScene` give
the same picture.
The darken level goes into the `-Intensity` property of the darken scene's blocker widget, and that file's own bindings
give the alpha: Level1 and Level2 0.6, Level3 and Level4 0.9, None nothing (read from the game's file).
The blur scene draws its blur from the 3D scene behind the UI (View > Scene behind the UI > Show the 3D scene); without it the
widget draws as its picture.
A backdrop scene that does not lay out is noted and the scene shows without it.
The code is `uiengine/backdrop.py`; the window gives it to the preview (`uiedit/tipcard.install`).

### Preview settings

View > Preview settings opens a dock that shows and changes everything above, on top of the store.
There is no second store: every control writes through `Store.set`, and the preview is laid out again at once.
The choices are read from the game's assets off the window's thread.
Until they are there, the panel says so and offers the campaign's own.
A small reset button beside each value puts that value back to the campaign's (it is off while the value is not
changed).
Every control has a tooltip.
The labels have access keys, and no two of them clash (the tabs and the buttons below take theirs first).
The tabs are:

- **Player**: name, portrait, emblem and colour as grids of the game's own pictures (like the profile customization),
  the banner's parts (logo colour, shape, pattern, background, stripes) and the title's prefix and suffix.
  The emblems are white pictures, so their grid has a dark ground.
- **Characters**: the emperor (one reigns), the rivals and the pirates as lists with portraits and names.
  The ones checked take part.
  With none changed, the campaign's cast stays, a pirate of the region first.
- **Session**: the difficulty preset, the start province, the seed and every `Setup...` option with its values (a search
  line filters them).
  "Campaign setup" puts all of them back.
- **Progression**: the preset (everything unlocked, the campaign's start, up to a tier), and the tiers reached per
  region with their residents.
  A tier set by hand wins over the preset; with none checked, the preset decides.
  It also has a searchable checklist of the assets locked at the start, grouped by their template (the data does not say
  which menu shows them), with "Lock the shown" and "Unlock the shown" for the search's result.
- **Research**: the research tree by category, each node researched or not, a repeatable node with a count.
  The presets are everything (the default, a repeatable node once), nothing, and up to a row.
  A preset drops the nodes set by hand; only what differs from the preset is kept (`options.research.<node>`).
- **Platform**: the input prompts (mouse and keyboard, Xbox, PlayStation), single or multiplayer and the owned DLCs.
- **Object menus**: the object each kind of object menu shows (residence, production, warehouse, ship, slot ... : the
  game's selection types), picked from the install's objects of that kind with their icons.
  A search line filters them by name or GUID.
  The kind follows the object menu open in the editor.
  The buttons beside the list, and View > Previous object (Alt+PgUp) and Next object (Alt+PgDown), step through the
  objects of the open menu's kind, so a menu can be checked building after building.
- **Values**: season, island, money, the stock of each good, and the game's language.

Below the tabs are **Keep these settings in the project** (`keep_in_project`; off when there is no project), **Reset to
the campaign defaults** and **Reset Play mode choices** (`reset(is_played=True)`).
A note shows while live values or a recording are shown for the open file, since they win over these settings.
The code is `uiedit/previewpanel.py` (the panel), `previewsections.py`, `previewsetup.py` and `previewprogress.py` (the
tabs) and `previewwidgets.py` (the picture grids).
`Store.set_many` keeps several values and tells once (a preset that sets a node each).

## Selecting in the preview

A scene holds one to three elements of its own; everything else it shows lies inside the widget files its containers
place, several files deep.
The preview therefore selects through those files.
What the pointer is over is outlined with its name before any click.

| Gesture | Result |
|---|---|
| Hover | the outline and the name of what a click would select |
| Click | the topmost element of the current level: of the open file, or of the widget file that is entered |
| Double-click a container | its widget file is entered and the element under the pointer in it is selected; the breadcrumb grows by one step |
| Double-click a label | its text is edited in place ([Editing a text in place](#editing-a-text-in-place)) |
| Ctrl+click | the deepest element under the pointer, its file entered |
| Ctrl+double-click | the deepest element under the pointer; a label's text is edited at once |
| Alt+click, or a second click on the same spot | the next element below, round to the topmost |
| Right-click > Select | everything under the pointer, the topmost first, indented by its depth |
| Enter | the selected container's widget file is entered; a selected label's text is edited |
| F2 | the selected label's text is edited |
| Esc | up one level, the container left selected; at the top, no selection |
| A click on an element outside the entered file | that element, the levels below left |
| A click on nothing | no selection; the level stays |

- **What can be picked.** The open file's own elements are picked by their boxes.
  Inside a placed widget file the pick reads the areas the layout records while it places the file: every container,
  every item of a list, every instance with a component (a mouse handler, a tab, an info tip), and every plain label,
  picture, video, shape and group.
  The plain ones are recorded for the design view only, in the same pass and in draw order; the areas Play mode's
  input reads are the same as before.
  A mask takes no click, a hidden element takes none, and a point outside the masks over an element does not reach it.
  A group is drawn under what it holds, so a click reaches it where none of its instances lies.
- **The selection's key** is the path of the placing instances' GUIDs with the element's own GUID (a list's copy with
  its index).
  It names the same element after every new layout, so a selection survives an edit, an undo and a view switch.
- **No layout runs** for a hover, a click, entering or leaving: they read the last frame.
- **The followers.** Elements makes the selected row current, expands to it and scrolls to it without building its
  rows again.
  Properties shows the element, or the entered file itself while nothing in it is selected.
  Bindings shows the bindings of the file the selection stands in, those that name the element.
- **Whose file an edit changes.** An element inside a placed widget file belongs to that file.
  The note above Properties says "In the widget file X, used in N places" (N from the index of who places which file;
  no count before that index is read).
  The edit, its undo and redo go to that file's document.
  The breadcrumb's step and the window's title show `*` while it holds edits the project does not, and Save keeps it
  with the open file.
  Every place that uses the file changes with it.
- **Move and size by dragging** stay with the open file's own elements; an element of a placed file is edited in
  Properties.
- An element dragged in from the Gallery, or added there by a double-click, goes into the file that is entered (the
  open file at the top), or into a group of that file under the pointer ([The Gallery](#the-gallery)).
- A file's animations, view models and new bindings (Edit > New binding) are the open file's, whatever is entered.

The outline colours (orange for the selection, light blue for the hover, grey for the entered file's box), the
3 pixels within which a second click counts as the same spot and the handle's size are the editor's own choices [I]: no
game draws a selection.
The code is `uiengine/designpick.py` (the pick, the path and the gestures), `uiedit/previewpick.py` (the pointer in
the preview) and `uiedit/designselect.py` (the window's side).

Note: with the plain labels and pictures recorded, four scenes of Anno 117 (`achievementsscene`, `maintitlescene`,
`loadingscreenscene`, `optionsscene`) hold 110 to 621 areas, where the input's areas alone were 62 to 387.
The hit test under the pointer took 0.02 to 0.11 ms per pointer move on them (0.01 to 0.07 ms before), and the areas of
a new frame are read once, in 2 to 10 ms.
A layout from nothing took 0.35 to 2.69 s with the record and 0.32 to 2.64 s without it, the least of three runs each:
between 6 % faster and 9 % slower per scene, which is within what the runs differ by.
The layout after an edit took the same with and without it (0.001 to 0.02 s).
On a made-up frame of 1,186 areas the hit test took 0.11 ms.
Measured, on one machine.
Not tried by a person on a real screen yet.

## The Gallery

The Gallery is the dock beside Elements.
It offers only what the game's files and the project's hold; no entry and no category is made by hand.

| Group | What it holds | Where it comes from |
|---|---|---|
| Widget files by name | every widget file of the game and the project, by the name its instances give it (its GUID where none names it) | the generated UI files |
| Widget files by use | the same files, the ones most scenes show first | the index of who places which file: a scene counts when it shows the file through any chain of files that place it |
| In this project | the widget files the project holds a copy of or added | the project's `ui-edits/<game>/` |
| Recently used | the widget files added last from the Gallery, the newest first (20 at most [I]) | a tool feature, kept in the settings |
| Basic elements | image, label, container, video | each is added as a copy of an instance the game ships: the first one of that kind in the file it is added to, else in the first widget file (by GUID) that has one; the tile's tooltip names that file of the game once it is looked up, and the status bar names the file used after the add |
| Components, Widget types, Effects, Enums, Game objects | the Widget Library's items with their descriptions | `data/ui/pwl/` |

A group that would be empty is not offered.

- **Layers.** The Gallery says which layer an entry belongs to: the shared library, the game's own, or the Toolbox's own.
  A library item's tile starts with `[L1]`, its group header ends with "Library", and the first line of a tooltip names the layer.
  The layer list under the group list shows one layer or all.
  A widget file counts as the game's unless the library describes its GUID.
  The layer comes from the library's descriptions in the game's files, never from a path or an id.
  A library item that extends another lists its parent chain in its tooltip, each link with its layer.
  The Toolbox layer stays empty until the catalogue of Toolbox items exists.

The widget-type grouping waits for the type reference to be read from the files; until then a file's widget type is
searched, not grouped by.

- **Thumbnails.** A widget file's tile is the file drawn by the preview's own engine with sample values, cut to what it
  draws and made no larger than the tile (144 x 96 pixels [I]; a smaller picture is not blown up).
  A tile whose picture holds a made-up value carries the word "sample" in its corner.
  Basic kinds and library items have no picture: none is made up for them.
- **When they are made.** Only the tiles in view, one after another, off the window's thread, after the view has
  rested for 80 ms [I]; scrolling on or changing the group asks for the new ones, and a picture that comes late for
  tiles no longer shown is dropped.
  The pictures are drawn on files of their own (the game's tree with the project's kept files over it), so they run
  beside the window's layout and never read a file while it is being edited.
  They show the kept state: an edit shows in a thumbnail once it is saved into the project.
- **The cache.** A picture is kept beside the game's index (`ui/thumbs/`) under the file's key, the language of the
  texts and the tile's size.
  Its record names every file it was drawn from (the file and the files it places) with a digest of each one's
  content, and a kept picture is used only while every one of them still has that content.
  So a change of a placed file redraws the files that place it, and nothing else.
- **Search** reads a file's name, its GUID, the widget type it declares and the scenes that use it; every word must
  be found.
- **Drag a tile into the preview.** Its picture follows the pointer, and what the drop lands in is outlined: a
  group of the entered file under the pointer, else the entered file's container, else the whole open file.
  The drop makes a container that places the file, at the pointer, in the units of what it lands in (its anchor is
  the top left corner and its pivot is zero, so its `Position` is that point).
  Nothing is asked: its name is the one most instances of the game that place the file carry (`NewContainer` where
  none does), and it is selected, so F2 renames it.
- **Double-click or Enter** on a tile adds it at the centre of the preview's view, by the same rules.
  A component or an effect goes onto the selected element instead; the other library items are shown for their
  descriptions.
- **A tile's menu** (widget files): Open; Show the scenes that use it (a list to open one from); Copy GUID.

The Gallery's own numbers are tool choices [I], since no game file gives one: the tile's size, the 80 ms of rest, the
20 files of "Recently used", the 12 scenes a tooltip names before it counts the rest, the 60 % at which a dragged
picture is seen through, and the 4,096 units past which a thumbnail shows the file's own size instead of what it draws.

The code is `uiengine/galleryentries.py` (the entries, the groups, the search), `uiedit/gallerythumbs.py` (the
pictures and what keeps them), `uiedit/gallery.py` (the dock and the adding) and the core's `suite/widgets/thumbgrid.py` (the
grid and the cache, for any app).

Note: on Anno 117's 3,182 widget files (one run on one machine) the entries were made in 0.03 s and the
3,182 tiles shown in 0.03 s; a search took under 1 ms.
The first screen of 18 tiles (a dock of 640 x 700 pixels) was drawn in 4.2 s by name (a median of 88 ms a tile, the
longest 1.4 s) and in 0.2 s by use (the most used files are small parts that share their work); the same screens came
from the cache in 0.13 to 0.17 s.
Not tried by a person on a real screen, and nothing added this way has been loaded by a game yet.

## Editing a text in place

A double click on a label, or F2 or Enter with a label selected, opens an editor over its box.
Ctrl and a double click does it from anywhere: the deepest element under the pointer is selected first, so a text seen
in a scene is edited with one gesture although its label lies several widget files down.
What the edit writes follows what the label shows, in the order the preview decides a label's text
([What the preview fills](#what-the-preview-fills-and-what-stays-a-sample)):

| The label shows | The edit writes | Undo |
|---|---|---|
| a line its `LocalizationId` names | that line, for the preview's language, into the project's text edits (`text-edits/<game>.json`, the Texts app's file); a chip under the editor says "Text <id>, <language>, shown in every place that uses it" | one step of the file the label is in; it puts the project's line back as it was |
| its stored `Text` | the `Text` field of the file that owns the label (the open file, or the entered widget file) | that file's undo |
| a text a binding writes, or one held from the running game | nothing: a note says "This text comes from the game's data", with **Change the sample value** (it shows Sample values) and **Show the binding** (it shows Bindings, filtered to the label) | - |

- **Keys.** Enter commits a one-line label, Ctrl+Enter a wrapping one (Enter breaks the line there).
  Esc cancels, and a click outside commits.
  An unchanged text writes nothing and makes no undo step.
- **As written.** The editor shows the line or the text as the file writes it: expressions `{...}` and markup are not
  filled in.
- **A line is global.** Every label that names the line shows the new words, in this scene and in every other.
  Other languages keep their texts: only the preview's language is written (View > Preview settings picks it).
  A text shown in another language is edited by switching the preview's language first; the chip names the language.
- **The line is the Texts app's.** The UI app asks the core for it and never reads the Texts app's file itself
  ([`text-editor.md`](text-editor.md), "Lines other apps write").
  The line is in the project's file at once, and the Texts app shows the changed row at once when it has the game open.
  A line typed back to the game's own words takes the project's line away.
- **No file of the mod changes for a line**, so the label's file stays "saved": its undo stack holds the step, but
  the step does not count as an unsaved edit.
- **One layout per commit**, none per key: the preview takes the project's lines again and places again only what
  read that line.
  Undo and redo of a line lay out once each.
- **Alone in a window of its own** (`uiedit` without the Toolbox's window) no app answers for the project's lines: a
  line is not edited then, and the status bar says why.
  A stored text is edited there as everywhere.
- A label whose `LocalizationId` names no line of the game in the preview's language shows its stored text, and that
  is what the edit writes.
- **On a movie's stage** (the Flash page): a double click on a text field of the picture opens the same editor over
  the field; a commit is the movie's text edit, one undo step, and an unchanged text writes nothing. It works on the
  first frame and on an element's own picture; a frame the shared canvas draws (the frame list's later entries) records
  no fields, and a double click there says so. A field with no text and a turned field (picked by the box that holds
  it) behave as the picture shows them. The editor shows the text as the movie stores it, markup included.

The preview shows the project's lines over the game's from the moment a game is opened, also the ones the Texts app
wrote.
A line another app writes while the UI app is open is shown after one layout.
The editor's least size (160 x 26 pixels) is the editor's own choice [I].
The code is `uiengine/labeledit.py` (the decision), `uiedit/textoverlay.py` (the editor and the note),
`uiedit/textinplace.py` (the window's side) and `suite/textlines.py` (the lines).

Note: tried offscreen on synthetic files (`tests/uiedit/test_textinplace.py`); not tried by a person on a
real screen, and no game has loaded a line or a text written this way yet.

## The Inspector

The Inspector shows the selected element (with nothing selected, the file itself) in sections, top to bottom:

| Section | What stands in it |
|---|---|
| Where the values come from | with the game's data on: the origin of each value the element is given |
| Name and kind | the element's name (typed over, it renames the element), its kind, its GUID as text |
| Layout | `Position`, `Size`, `RotationAngle`, the anchor fields, `PivotPoint`, `ConsiderSize`, `ZIndex` |
| Visibility and input | `Visible`, `IsHidden`, `AlphaTint`, `Scale`, the HitArea's shape, "Takes clicks?" and the flags that show the widget ([Visibility and input](#visibility-and-input)) |
| Appearance | the picture, shape or video it shows, `ColorTint`, `BlendingMode`, the mask and texture fields |
| Text | `LocalizationId`, `Text`, `TextStyle`, the alignment, spacing, overflow and sizing fields |
| Its widget file's properties | a container's values of the properties its widget file declares |
| Components, Effects | as before, each with its properties |
| Bindings of this element | every binding that names the element: its operator, its sources, its targets |
| Fields | every field of the object as the file stores it, closed until it is opened |
| Built-in properties | the ends a binding can reach |

- **On the old interface's stage:** a double click on a text opens the same editor over it when the text is one the dialog stores itself and the widget has an id; the stage draws the new text at once, and Ctrl+Z takes it back. A text that is a line of the game's texts is edited in the Texts app (the status line says so); a text of digits is refused, as the game reads it as a line's number. The old interface page also lists the open dialog's widgets as a tree under the file list; a row selects the widget on the stage and a pick on the stage marks its row. Each edit is written to the open project's dialog edit file (`gui-edits/anno2070.json`) and read back when 2070's old interface opens, so it is not lost on closing; for 2070 only, and a file that does not read leaves the page not editable and untouched. The project's build reads it too and writes the dialog files with the edit applied. An edit that names a widget the game no longer has is skipped (the status bar says so) and the rest of the dialog still applies.
- **Which section.** A field stands in a section by its name in the game's schema
  (`formats/phoenix-schema.json`); which names a section holds and in which order is
  this tool's choice [I]. A field the table does not name is in "Fields" only, and every field is there too. A
  section none of whose fields the element has is left out.
- **Editors by type.** A number opens a number box, a whole number a box with its type's range, a vector one box
  for each number, a yes-or-no and an enum whose values are named a list, a text a line. A colour and a reference
  the editor can list files for open a line with a button beside it: the colour dialog, or the list of files.
- **`AspectRatio`** carries a note in its row's tooltip that says what the chosen value does: 0 keeps the stored scale
  however the window is shaped, 1 keeps the proportions by the window's smaller side (the value the game's own files
  use), 2 follows the width factor and 3 the height factor, one scale on both axes in the last two.
- **A wrong value** is not written: a line over the rows says what was typed, for which kind of value and why it
  was not taken, and the editor opens again on what was typed. Esc keeps the old value.
- **The filter** over the rows shows only the rows whose name or value holds every word typed, with their
  headings; a heading that matches keeps all its rows. It stays while the selection changes.
- **Changed values.** A stored value that is not the one the game's own copy of the file holds has its name in
  bold; its tooltip names the game's value, and "Revert" at the end of the row (or in the row's menu) writes it
  back as one undo step. The mark compares with the game's file, not with the project's copy; a file only the
  project has is not marked. Where the game's copy does not store the field there is no "Revert" (writing a value
  would not make the field absent again).

The code is `uiedit/inspector.py` (the rows and the edits), `uiengine/inspectdata.py` (the section table, the
editor of each type, the game's copies, the files a reference field lists) and the core's `suite/widgets/inspectorkit.py`
(the widgets) with `suite/document/inspectormodel.py` (what a row says about its editor).

Note: built and tried offscreen only, in the tests. Not seen on a real screen: the editors' look
inside the rows, the swatch, the width of the "Revert" column.

## Visibility and input

Whether a widget shows and whether it takes a click are two things in Anno 117, and the game's files say neither in
one place. The Inspector answers both for the selected widget, and the preview can show them.

Built and tried offscreen only.

### The marks

A line that states a rule or a value carries a mark in the Inspector's third column, with a tooltip that says
what it means (the marks are the project's evidence rule):

| Mark | Meaning |
|---|---|
| `[F]` | read from a file of the game |
| `[R]` | the game's rule, not yet seen in a run |
| `[I]` | this tool's reading or choice: no source says it |

The section headings Layout, Appearance, Text and Visibility and input carry `[I]`: which field stands under which
heading is this tool's choice. A field's own value has no mark: it is the file's.

### The Inspector's section

| Row | What it is | Edited as |
|---|---|---|
| `Visible` | the widget's own bit | a field (list of false / true); changed mark and Revert as every field |
| `IsHidden` | the layer the author hid in the editor | a field |
| `AlphaTint` | the widget's alpha | a field (number) |
| `Scale` | the multiplier of its natural size | a field (one box for each axis) |
| HitArea shape | the shape of its `HitArea` component: Rect, RoundedRect, Circle, None | a list; written as the component's property value, with the changed mark and Revert against the game's copy. A widget without the component says so (the whole rectangle takes the pointer) and how to add one (Gallery, Components) |
| Takes clicks? | a verdict with its reason (below) | read only |
| Shown in game when | one row for each flag that writes its `Visible` or `Scale` (below) | read only, with "Toggle in preview" |

`Visible`, `IsHidden`, `AlphaTint` and `Scale` moved here from Layout and Appearance; each field stands in one
section.

### Takes clicks?

The verdict follows the game's hit test, in its order; the
first rule that decides gives the reason. The rules themselves are the UI engine's (`playstate`, `playinput`,
`components/hitarea`): the line asks them, it holds no second copy.

| Order | Rule | The line says | Mark |
|---|---|---|---|
| 1 | nothing of it was laid out and its own stored `Visible` is off; or it was laid out with a `Visible` a binding wrote off | No: it is hidden | [R] |
| 2 | nothing of it was laid out and a widget above it stores `Visible` off (in its file, or a container that places its file) | No: a parent is hidden, with the parent's name | [R] |
| 3 | the preview laid nothing of it out although no stored `Visible` is off | Not in this preview: a binding hides it or something above it | [I] |
| 4 | a `Scale` axis of its own within 1e-7 of 0 | No: a Scale axis is 0 | [R] |
| 5 | its own `HitArea` is None | No: its HitArea is None | [R] |
| 6 | a widget above it has a `Scale` axis of 0, or is a container whose `HitArea` is None | No: a parent has a Scale of 0 / a parent's HitArea is None, with its name | [R] |
| 7 | its box does not touch the box of a widget above it; or a part of it reaches past one | No: it lies outside a parent's box; or Yes, only where it lies inside that box. The parent is named where the layout left a record of it | [R] |
| 8 | it is a container | Yes, where something it places is hit | [I]: the game's callers ask for no containers; the preview keeps a container that had a child hit, for its mouse handlers |
| 9 | masks cover it | Yes, only inside the masks over it | [I]: every mask is taken to intersect |
| 10 | its alpha is 0 | Yes: alpha is ignored by the game | [R] |
| 11 | none of these | Yes, inside the box of every parent | [R] |

A widget the preview laid out is judged by what it was laid out with: one the file hides and a binding shows in
the current sample values is shown, as the preview draws it. The stored `Visible` decides only where nothing of the
widget was laid out.

Whether a click then does anything is another question (a mouse handler, a button): the line says what the hit
test reaches, not what reacts.

### Shown in game when

A widget's `Visible` (or `Scale`) is often written by a binding whose operator is one of `IfTrueAssign`,
`IfFalseAssign`, `IfTrueFalseAssign`: a flag of the game's data picks what is written (`ConnectionIsVisible` is
such a flag). For each such binding of the selected widget's file the section has a row:

- "Shown in game when <flag> is on" (or off) where what the binding writes is a constant, so that the line can be
  read off the file [F]; else "Visible follows <flag>" with the operator's name.
- **Toggle in preview** (in the row's last column) turns the flag over for the preview: it writes a sample value
  ([Sample values and placeholders](#sample-values-and-placeholders)), never the UI file. The row shows the value
  the preview has now. Where the last layout read no value for the flag (it is an own property, or the binding
  was not reached), there is no toggle and the row says so.
- Which input of the operator is the flag (the second, the third of `IfTrueFalseAssign`) is the UI engine's
  table; which sample the flag reads is found among the values the last layout read, by the flag's path [I].

### In the preview

Two switches, in the canvas toolbar and in View > Zoom and tools, both kept:

- **Click areas.** While it is on, the widgets the game's hit test reaches under the pointer are outlined and
  numbered: 1 is the one the test meets first (the last drawn), as Play mode's input finds them
  (`playinput.under`). It works in Design and in Play.
- **Hidden widgets.** While it is on, the widgets of the open file that are hidden and the widgets that take no
  input for a `Scale` of 0 or a `HitArea` of None are drawn as dim dashed outlines with their names. A click on one
  selects it, so its `Visible` can be put back in the Inspector. A hidden widget is outlined with the box the
  layout kept for it; where that has no size, with its stored `Size`, else as a square of 48 units [I], and a
  widget a `Scale` of 0 squeezed away as such a square at its place [I]. Hidden widgets inside a placed file
  are not outlined: the layout leaves no record of them.

### 2070's old interface

The old interface's Inspector gets a group of rows for the pieces built (the scroll bars, the card
flips and the tilt of the old interface's engine); each row shows its mark.

| Widget | Rows |
|---|---|
| an effect panel | the tilt: `XROT`, `YROT`, `ZROT` (radians [I]), the rotation centre `XROTCENTER`, `YROTCENTER` (an offset from the panel's centre [I]), `ZVALUE`, `VANISHINGPOINTWINDOW` (a window's `UNIQUEID`; 0: the panel itself [I]) |
| a scroll box, a box layout | for each bar its mode (`SCROLLBAR_VERT` / `_HORZ`: 0 never, 1 always, 2 when needed [F]) and its step (`SCROLLBAR_*_STEP_SIZE`, 100 where the widget names none [F]; that it counts pixels is [I]) |
| a card layout | the transition (`TRANSITIONTYPE` with its meaning [R]) and its time (`TRANSITIONDURATION` in ms [F]) |

The rows are read only, as the old interface's Inspector is.

The code is `uiengine/clickrules.py` (the verdict, the flags; no Qt), `uiedit/inputsection.py` (the section's rows
and the preview's toggle), `uiedit/clickview.py` (the two overlays of the preview) and `guiold/inspectrows2070.py`.

Note: built and tried offscreen only, in the tests. Not seen on a real screen: the marks' column,
the overlays' look and their numbers, the dim outlines. The hit test's rules follow the game's rules and were
not seen in a run of the game.

## Keys

| Key | What it does | Where |
|---|---|---|
| Arrow keys, Shift+arrow keys | move the selected element by 1 unit, by 10 units [I], in its parent's units | the canvas |
| Tab, Shift+Tab | select the next, the previous element beside the selected one, round the ends | the canvas |
| Enter, Esc | enter the selected container's widget file or edit the selected label's text; leave a level | the canvas |
| F2 | rename the selected element in the Outline; on a label, edit its text | the canvas, the Outline |
| Del, Ctrl+D | remove, duplicate the selected element | the canvas, the Outline |
| Ctrl+C, Ctrl+X, Ctrl+V | copy, cut, paste elements | the canvas, the Outline |
| F | fit the file into the view (View > Zoom and tools > Fit the preview also works from anywhere) | the canvas |
| Wheel, Space+drag, middle drag, Alt+drag | zoom; move the view | the canvas |
| F5, Shift+F5 | Play, Design | the window |
| Ctrl+P | go to a scene or a widget file by its name (a list with a search) | the window |
| Ctrl+. | apply the fix of the picked finding of the Build rules | the window |
| Ctrl+S, Ctrl+Shift+S | save the open file into the project; save every file with edits | the window |
| Ctrl+W, Ctrl+Tab, Ctrl+Shift+Tab, Alt+Left, Alt+Right | close the file; the next and previous tab; back and forward | the window |
| Alt+PgUp, Alt+PgDown | an object menu's previous and next object | the window |

- **Where a key acts.** Del, Ctrl+D and the three clipboard keys act only while the canvas or the Outline has the
  focus, so a text field, the Inspector and the file filter keep their own Del and Ctrl+C; the Edit menu's entries
  work from anywhere.
- **Copy and paste.** Copy holds the selected element as it is then (inside the editor, not on the system's
  clipboard). Paste adds a copy with new GUIDs into the file the selection stands in, beside the selected element
  (in its group) or at the file's top, 10 units right and down of the original [I], and selects it. A copy can be
  pasted into another file; where that file stores one of its types in another layout version the paste is
  refused and the status bar says so. Cut is Copy and Remove: the bindings that name the element go with it and do
  not come back with a paste.
- **Not bound.** Ctrl+1 switches apps, so it is no key for 100 %; fit is F, and the zoom steps are in the canvas
  toolbar and View > Zoom and tools. Ctrl+0 is the Toolbox's key to reset the zoom of a view and no app takes it for
  anything else.
- "Save preview picture" has no key any more: Ctrl+Shift+S saves all.

The code is `uiedit/editkeys.py`; the canvas' own keys are in `uiedit/previewpick.py` and `uiedit/preview.py`.

Note: built and tried offscreen only, by sending key events in the tests. Not tried by a person at
a keyboard: whether the focus is where one expects it after a click, and Space+drag with a real mouse.

## Editing

Every edit goes on the undo stack (Edit > Undo, Ctrl+Z; Redo, Ctrl+Y) of the file it changes: the open file, or the
widget file that is entered ([Selecting in the preview](#selecting-in-the-preview)).
The window's title shows `*` while the open file or an entered one has edits the project does not hold.

- **Fields**: double-click a value in the Inspector ([The Inspector](#the-inspector)); the editor that opens fits
  the value's type.
  Where a line of text is typed, numbers, `x, y, z` vectors, `true` / `false`, an enum value's name or number, a
  GUID for a reference (empty: none) and `r, g, b` for a colour are accepted.
- **Values of a widget file's or a component's properties**: the same, under "Its widget file's properties" and
  "Components".
  A value the instance does not set yet is added.
- **Colours**: type `r, g, b` (each 0 to 255), or press the button beside the line (or right-click the row >
  **Select a colour**) for the system's colour dialog. A colour's row shows its colour as a small square.
  This works for a colour field, a colour property's value, a custom property's default and, with the file's own
  element selected, a binding's colour constant ("Colour constants of the bindings").
  A boxed colour is written back as the files store it.
  An edit writes a plain colour: a palette entry the colour named is cleared, as it would otherwise stand over it.
- **Move and size** in the preview: drag the selected element of the open file to move it (its `Position`, in its
  parent's units), and drag the square handle at its corner to size it (its `Scale`).
  An element of a placed widget file has no handle: its values are edited in the Inspector.
- **Add**: from the Gallery ([The Gallery](#the-gallery)), a widget file of the game or the project as a container
  that places it, or an image, a label, a container or a video as a copy of one the game ships (a label keeps its
  text style that way).
  Nothing is asked: the name comes from the file, and F2 renames.
  A component or an effect goes onto the selected element.
  **Drag** a tile into the preview to place it where it is dropped.
- **Rename**: F2 with an element selected edits its name in the Outline (a label's F2 edits its text instead).
- **References**: press the button beside a reference field's line in the Inspector, or right-click the field
  (`Image`, `TextStyle`, `Template`, `LocalizedFont`, a palette, an effect, a component or a widget type) > Choose.
  This lists the files of that kind by name, with a filter, instead of typing a GUID (the first match is selected, and
  Enter takes it).
- **Duplicate** (Ctrl+D) copies the element; Ctrl+C, Ctrl+X and Ctrl+V copy, cut and paste ([Keys](#keys)).
  **Remove** (Del) deletes it, and the bindings that name the element go with it.
- Edit > **New custom property** adds a custom property.
- **New widget file** (File, Ctrl+N): an empty widget file whose GUID follows from the project's id and the name given.
  Place it with a container's `Template`.

New objects are written in the layout version the file already uses for their type, else the newest the game's files
use.

### Names and ids

An edit never repeats what the file holds already, however often the file was saved and opened again.

- **GUIDs and UniqueIds** of new instances, copies, components, effects and custom properties are checked against the
  whole file and made new where they are taken.
- **Names**: an instance keeps one name in the file (the live link finds widgets by name).
  A paste, a duplicate, an added element or a rename that would repeat a name takes `<name>_2`, `<name>_3` and so on.
  Only the copied element is renamed: the names of the elements inside it stay.
- **Custom properties**: a name the file has is refused, as two of one name share a UniqueId and a binding reads the
  first.
- **Group instances**: a duplicate or a paste copies the group's template, with new GUIDs, into the file's `Groups`
  (into another file too), as the game's files keep one template per instance.
- **Bindings** to an element inside a group take the path the game takes: a group step for each group above it, then the
  element.
- **Templates**: a container is refused a widget file that is its own file or that places it, at any depth (by the index
  of who places which file, so only saved files count), for the Template field, a drop from the Gallery and a paste.
  Giving a container another widget file clears the values it gave the old one's properties.
- **Plain container** (Gallery, "container"): places no widget file and carries no component.

## The sequence editor

The Sequence dock shows the animation picked in States and events.
It has one row per track (named after the binding end it drives), its keys as diamonds, and the play head at the
timeline's time.

- **Select** a key: its time, value and interpolator show below.
  Change them and Apply.
- **Drag** a key along its row to move it in time; the keys stay in time order.
- **Double-click** a track's row where it has no key to add one there, with the value the track has at that time.
- **Del** removes the picked key.
- **Interpolators**: Constant (hold), Linear and the Widget Library's ease types (`Sine_In` to `Bounce_InOut`).
  The preview eases between keys with them.
- **Tweens**: the table below lists the tween components of the file's elements (Animator, AlphaTween, ScaleTween,
  PositionTween, RotationTween).
  It shows their start and end values, duration, delay, ease, loops and yoyo.
  Write a value to change the instance's own value.
  "The file's tweens, started together" in the timeline plays them from 0.

Every change is an edit on the undo stack and is written with the file.

## Recipes

A recipe is a record that says how to make one kind of widget file from nothing: the root and its widget type, the
instances, the components, the custom properties and the bindings, in the order they are made.
Every step carries a tag and a reason.
The tag says how well the step is known: **read** (read from the game's own files), **carried** (carried by N of M of
the game's files of the type) or **inferred**.

- A recipe runs on a new document and gives the same file each time; the same recipe on the same game gives the same bytes.
- A recipe that is checked before it runs lists what is wrong with it: an unknown step or tag, a step with no reason, a name used twice, a binding that names an instance or property not yet made, a parameter that is not declared, no final step.
- A step may run only where the install knows the types it uses, so an install without them leaves it out instead of failing.
- The first recipes are the button, the button with a right click, the dragged button, the picture holder and the tooltip.
  The label and the list item come with the editor: plain widget files with a text property bound to the text, every step
  marked inferred.
- The text field is built as the shipped ones are: the game's text field type at the root, the Focus and UIScaling
  components, and the three children the engine looks up by name (`ui_selection`, `ui_caret`, `ui_textInput`, the last a
  label that the field draws into). Each step says whether it was read from the game or only agrees across the shipped fields
  ("carried by N of 6"); the style of the label is chosen in the Inspector.
- Two checks run when a new file is saved. A file that takes input (it declares an event or an action) and holds no Focus
  component is reported, since the pad and the highlight cannot reach it (inferred); the text focus needs no component. A
  binding that asks a field for the focus (its own `RequestFocus`) with nothing tying it to the field being shown is reported:
  the game refuses to focus a field that is not in the scene yet. Another widget's or a game object's `RequestFocus` is not
  checked.
  They write the same files, byte for byte, as the code they replace.
- The steps are: the root (with a widget type where it has one), an instance (a child, its fields and its picture, which
  is a parameter the caller gives), a component on the root, a custom property, a binding (one or more sources and a
  target; an end is an own property, a constant or a property path of the root or an instance) and the final step that
  writes everything into the root.
- With a game open and no file shown, the start page lists the recipes under "Make a new widget". A recipe's button
  says what it makes and what its steps rest on. Choosing it asks for the new file's name and the recipe's parameters,
  saves the file into the project and opens it.
- **File > New widget from a recipe…** offers the same recipes with a file open, and **File > A new Toolbox item…**
  (Ctrl+Shift+N) starts the path to a new item.
- Once a file made from a recipe is in the project, it is checked for a scene call whose answer the scene never
  writes (the screen is likely never to finish) and for a list file that places other than one item (the game draws a
  list from exactly one). What is found is told in a message; the file is kept. These checks run on files a recipe has
  made only, not on files edited and saved afterwards.
- Rules registered by an extension run over the new file once it is saved. What they find is told in a message.
- The preview marks a widget that carries a component whose value only the running game decides. The amber square sits at
  the widget's corner and names the component and what the preview keeps in its place.
- A recipe stays marked inferred until a start of the game has shown that its file loads and works.

## Flow of the bindings

**View > Show the bindings as a flow** turns the Bindings dock into a flow: events, states, animations, timers and flags
as boxes, and the bindings between them as curves, left to right. It is read from the file's bindings and animations and
changes nothing.

- A box is an event (a pointer event or a custom property of the event type), a state (a custom property that holds a
  value), an animation, a timer (a component of the library named as one), a flag (a widget's visibility) or a plain value.
- A curve is one source of a binding to one target, named by its operator. An animation has a curve to each property it
  animates. A plain value with one curve in and one out is folded into a single curve that names it.
- The flow shows what the selection touches, with everything those boxes lead to and come from. **Show all bindings**
  shows the whole file. A box's menu shows **everything this starts**, **the path to this flag** (what leads to the
  widget's visibility) or everything; the choice lasts until another element is selected.
- A file may hold hundreds of bindings, so at most sixty boxes are drawn and the dock says how many were left out.
- Clicking a box selects its binding. Editing stays in the Bindings graph and the sequence editor.
- What starts an animation is not drawn yet: the flow shows an animation only with the properties it animates.

## The game build of a file

A UI file kept in the project notes the game build it was saved against, in a file beside the project's UI files. When the
game's data has been read at a later open, the status bar says how many kept files were saved against another build, so
you know which of them a game update may have changed. Where the build cannot be told, nothing is noted and nothing is said.

## The Contract dock

**Window > Contract**, beside Problems, shows what the game asks of the open scene and how much of it the scene carries. A
scene of the game is not only its picture: the game's state writes fields into it and waits for answers, shows lists over
arrays and reads values. The dock holds the open scene against the scene the game ships under the same name.

- A section each for **writes**, **reads**, **lists**, what the **items of a list** read and write, and the scene's own
  **answers**, with how many the open scene carries of how many the original has.
- A missing write, a missing list or a missing item write is a **refusal**: the game waits for it, or a data source has no
  one to show it. A missing read is only **available, unused**, never missing.
- A group at the top, **The engine waits for these**, lists the missing writes that make the engine likely to wait:
  `GlobalPosition`, `GlobalPopupPosition` and `DropSuccessful`, which come back as fields of the scene's files.
- The first line says whether the scene carries the whole contract.
- It reads the scene again only after it changed, and only while the dock is open. A file that is not a scene, a game
  with no contract provider and a contract that cannot be read are each said in a line.
- What triggers each write is not shown yet, and neither is a write marked as carried in form only.

## View model and signals

The Data sources dock has three tabs. **Data sources** lists the game's data classes as before. **View model** lists the
fields of the Toolbox's own, the ones a screen binds to before the game writes them, and **Signals** lists the readouts of the script
list you loaded.

- **Declare a field** adds a custom property to the open file and records the field, its type and the signal that should
  set it. The editor never writes the helper library: **Copy the request** puts a line on the clipboard to hand over.
- A field is **declared** (a sample stands in), **wired** (its signal is in the loaded script list) or **seen working** (you
  marked it, with the game's build and the date). A field the game fills itself is shown as **game data**.
- **Keep the values as a set** names the sample values of the open file; **Use set** puts a set under the open file, so a
  screen is judged before its data exists, and a set from one file stands in for another of the same shape.
- **New binding** offers the game's own fields in the scene's context first, then the file's own properties. **New field…**
  beside the list opens the same questions as the View model tab's declare, with the path you typed as the name, and selects
  the field once it is declared.
- **Open in its own tab** (right-click in the View model tab) shows the view model alone beside the open files, with no
  preview: you can declare a field into its file, copy a request or remove a field, and nothing else. The tab closes with
  its file.
- Wiring states from the script list are inferred; the library's own manifest is not read yet.

## The goal meter and Replace with our own

The **Goal** tab of the Contract dock counts the files of the game that the open file still reaches, through the files of
yours it places. They are grouped by kind, each with the file that names it.

- The count of files covers references to files. Beneath it, the texts, pictures (by id) and sounds (by asset) the file
  names by value are listed by kind with the widget that holds each, for those the game's own data holds. A text you wrote
  over is not the game's. Names a start builds at run time cannot be seen, and the first line says so, so the figure is a
  lower bound.
- A file of the game that is a widget file has **Replace with our own** in its menu. It swaps the containers of the open file
  that place it for a file of yours, one edit that can be undone.
- The choice lists the table's pick, your items and the widget files of the project, those that fit first. A file fits when
  every property id the open file uses on the container, every binding path that goes through it and every value given to it
  exist in it with the same type. One that does not fit is refused with the reasons; a value that still fits stays.
- The containers must be in the open file: open the file that names it first. No replacement table is mapped yet.
- **Count the whole project** (in the tab's menu) counts every scene and widget file of your project together, each file and name once, with the open file as it is now.

## Toolbox items

A Toolbox item is a template or a composition of shared parts that Phoenix lacks. It lives in the project and is the
only layer you can edit; the library and the game's files stay as they are.

- Every item has a manifest: its name and GUID, one sentence on what it adds, the gap search made before it, the shared
  parts it is made of, what it needs of the helper library (recorded as a request), the UI sources it serves, the
  evidence tag of its recipe and the dated result of a start of the game once one is entered.
- The manifests of a project and game are kept in one file in the project. A GUID that the library, the game or another
  item holds is refused, and so is a manifest with no gap search or no sentence on what it adds.
- **A new Toolbox item** on the start page starts the path. You say what the item adds. The editor lists what the library,
  the game's files and your own items already offer for it. If one fits, the path ends there and nothing is made. If none
  fits, you choose a recipe, the new file is made and opened, and the item is registered with its manifest.
- The Gallery lists the files of your items in the group **Toolbox items**. They carry the layer L3, their tooltip says what
  they add, and the layer filter can show them alone.
- Items made before manifests existed are offered by an extension and carry no gap search; they say so.
- The used-in index lists the files that place an item.
- A recipe stays marked inferred until a start of the game has shown that its file works.

## Provenance

A widget file has no place to say which node of another game's screen an instance came from. A conversion therefore keeps
a **provenance sidecar** beside the converted scene: for each instance, its name, the source's key, the source's file and
the node in it, and how well the link is known.

- The sidecar answers both ways: the source node of an instance, and the instances made from a source node (one node can
  become more than one instance).
- A node with no provenance gets no link. A scene with no sidecar, a damaged sidecar or one of another layout has no
  links, and what reads it links nothing.
- The sidecar is kept outside the mod, so it never ships.

## Saving and the mod

- **File > Save into the project** (Ctrl+S) keeps the open file whole under `<project>/ui-edits/<game>/<game path>`.
  A file without edits is written as its original bytes.
  An edited one goes through the codec, which writes every shipped 117 file byte for byte (and 93 % of 1800's; the
  status line says when the open file is one of the others).
- **File > Revert file to the game's version** deletes the project's copy.
- **File > Check project references**: every file the project's UI files name must be in the project or the game
  (the game fails a whole scene over one missing file).
- **The mod**: the Toolbox's Project window builds every app's share into `build/<mod id>/`.
  The UI files go in as loose files at their game paths.
  After a build the loader lint (rule `U01`) repeats the check for the files the mod names, and `mod lint` (rule `U07`)
  checks the references inside each file without a 117 install.
  Neither one runs the game's scene build, which fails silently.
  Install as for any project.

**Live reload of a scene.**
With the live link connected ([`../guides/live-link.md`](../guides/live-link.md) section 10.1), saving a scene or widget file of the project
announces it to the running game (`reload.scenes`).
The game leaves and enters the screens that show the file again, so the edit shows without a restart.

## Live values

With the live link connected and the game showing the open file, **File > Take the live values from the running game**
asks the game what the file's widgets show now ([`../guides/live-link.md`](../guides/live-link.md) section 17).
For a scene file it asks for its own widgets.
For a widget file it asks for the widgets of its first instance in a scene the game has open.
The preview then shows, matched by the instance's GUID or its name:

- a label's text in place of its sample text;
- an element hidden or shown as the game has it;
- an image's picture as the game names it (an icon, a portrait), read from the installed game;
- a placed file's own property values in place of the values its instance stores.

The game sends only these values.
The sample values stay as they are, and a widget the game does not answer keeps them.
**View > Show the game's values in place of sample values** (on by default) switches them off and on.
The status bar names where the values came from: the game build and the time.

**Recorded for later.**
Every answer taken is recorded on this computer, per game and per file (`ui-values/` in the workspace, nothing in the
project or the mod).
Taking the values again replaces the recording.
With no game linked, opening the file fills the preview from its recording.
**File > Use recorded values** reads it again.
When the file changed since, the status bar says how many recorded widgets no longer match an element (stale).
Those keep their sample values, and the rest still fill.
**File > Clear the recorded values of this file** and **Clear all recorded values...** delete them.
The recordings stay until then, across restarts.

**What the game assigned.**
**File > List what the game assigned...** lists the assets, icons and portraits the held values name.
A property value that is an asset's GUID is listed with the asset's name and icon from the installed game (the asset
editor's index, built once).
Each picture the widgets draw is listed with the file it is in the install.
A picture with no file in the install is marked so.
It is either one the game makes at run time (an id such as `rtt_166413`, a render target or a composed portrait) or an
id the editor does not resolve.
The preview draws a stand-in for it.
No picture is stored: everything is read from the install when it is drawn.

Note: built, not tried with a game.

## The game mirror

**View > Game mirror...** opens a window of its own that shows what the running game shows.
It shows every UI scene the game has open (the HUD's parts, an object menu, the construction menu, a popup), stacked as
the game stacks them, each filled with the game's live values.
It follows the game through the live link ([`../guides/live-link.md`](../guides/live-link.md) section 18).
When the game opens a scene it appears in the mirror, and when the game closes it, it goes.
The editor's own window stays as it is: following never changes the file open in the editor.

- **The scenes.**
  Each scene is laid out by the preview's own code at the game window's shape and height (the size the game reports)
  and drawn into a picture of its own, off the window's thread.
  The picture is drawn as the editor's preview draws (View > Drawing), with no scene behind it.
  The mirror then lays the pictures over each other in display colour; the game composes its scenes in one target.
  The mirror puts the pictures over each other, the scene the game opened last on top.
  Only a scene whose values or file changed is laid out again.
- **The list of open scenes** beside the picture names each scene with its layer (1 is the bottom) and its parent state.
  Untick a scene to hide it for a look at what lies under it (the game is not told).
  Double-click a scene in the list, or click it in the picture (the topmost scene that draws something there), to open
  its file in the editor.
- **Live values.**
  While it follows, the mirror asks the game for the values of the scenes it shows, one request at a time and at most
  four a second, slower while nothing changes.
  Each answer whose values changed is recorded as **Take the live values** records it, so the editor's preview of that
  scene shows the same values afterwards.
- **Size**: the game's resolution, or scaled to fit the mirror's window (the default).
- **Pause** stops following: the mirror keeps the last picture and asks the game nothing (no subscription, no request).
  **Resume** asks the game for every open scene again.
- **The status line** says `following the game: <scene>` with the scene opened last, or `paused`, or why it cannot
  follow (no game linked, a game that does not send scene events).

**Send edits to the game** (an option of the mirror, off by default) closes the loop of live editing:

1. edit a scene or a widget file in the editor that a scene the game has open shows;
2. after a moment with no further edit (1.5 seconds), or at once with **Send now**, the file is kept in the project as
   **Save** keeps it and written into the installed copy of the project's mod, and the game is asked to reload the
   scenes that show it (`reload.scenes`);
3. the game reloads the scene;
4. the mirror takes that scene's values again and shows the result, in the game's layering.

Sending writes only into the project and into the project's own mod folder in the mods folder.
It writes there only when that folder holds the project's mod, so install the project once first.
A scene the game does not have open is not sent.
A refused or failed reload (the game is busy, the scene is not open, a widget file is missing) is said on the status
line, and the mirror shows the game's scene as it is.
A reload of a scene the player is using resets its state (the scroll, a typed text).

Note: built, not tried with a game.

## Anno 1800

1800's files are read with its own layout versions (the format note, "Layout versions").
All 6,870 of its files open, the earliest editors' among them ("Read from the bytes" there).
1800 keeps a widget file's custom properties in another field than 117 (`CustomProperties`).
They are read and written there, so its 515 bindings of an own property run in the preview.
1800 ships no Lua type files, so the view models are empty there.
1800's scenes are drawn in 1800's own font files.
Its text styles' font chain does not always decode, and the first font file of the game stands in then.
1800 ships no Widget Library (`data/ui/pwl/` is empty), so its Gallery lists only the widget files and the basic kinds, and its components
are named from the files.

Seen offscreen: 1800's scenes open and are drawn (its achievement scene with its designers' placeholder texts).
Nothing of it was edited or loaded in the game.

## The History Editions (1404 and 1701)

Anno 1404 and Anno 1701 as re-released (the History Editions) ship a Phoenix interface of their own beside the old one.
`data/ui/studio/gamedata/` holds 732 files named by GUID.
They are 294 widget files, 271 images, 41 text styles, 30 widget types, 28 enums, 18 scenes, components, effects,
fonts, a palette and more.
The scenes are the files with a `.scene` suffix: `mainmenu`, `credits`, `settings`, `infotip` and so on.
The files are delivered in `ahe/a4he0.rda` (1404) and `ahe/a3he0.rda` (1701).
`data/ui/studio/` holds the editor's own JSON documents of the same objects (807 files: scenes, widgets, images, enums,
game objects), with every class and field by name.
The two games' files are identical.

File > Open game lists both games.
The Files list shows the scenes by name (the `.scene` suffix dropped).
The Widget Library comes from `data/ui/pwl/data/` and `data/ui/studio/` (22 components, 32 widget types, 31 enums).
Pictures are the plain `.png` files at the image asset's name.
A project keeps changed files under `ui-edits/anno1404/` (or `anno1701`) at their game path, as for 117.

**What opens: all 732 files, the 18 scenes among them, each re-encoding byte for byte.**
The files are the same container (`PHX`, serializer `0x108`, flags `0x18f0`, editor version 1.16).
Nearly every type is in an older layout than 117's or 1800's.
43 type records carry layout GUIDs of their own.
Two types (the text style and the font asset) are not in 117's schema.
A container instance carries a list of typed values (`DynamicProperties`).
The codec reads them from the History Editions' own layouts, each one proven by re-encoding every file that uses it.
The preview places a widget by the older anchor constraints (left, right or centre per axis, read as 117's anchor point
and resizing modes).
It reads a label's alignment as stored as 0 to 3.

The binary files carry no instance names (only their CRC32).
The element list, the bindings and the paths take each element's name from the editor's JSON document of the open file
(`data/ui/studio/<folder>/<name>_<guid>.json`, every object by its `ObjectID` and `Name`).
This names 1,809 of the 1,847 instances of the scenes and widget files, and every name matches the file's `NameCrc`.
Five widget files (35 instances) ship no document.
An element that the document does not name, or one that was renamed afterwards (its `NameCrc` is not the name's), shows
"(unnamed)".

The bindings (7,093) are read from these games' own lists.
The preview evaluates them, the graph names their ends, and a new custom property or binding is written where these
files keep them.
The values that a container gives the file it places in `DynamicProperties` are passed in (`layout.Context.values`).
Each id is the `AtomPropertyId` of a custom property of the placed file, or of its widget type and that type's parents.
Counted on 1404's install, 1,916 of the 7,103 values are the placed file's own, 548 its widget type's, 2,721 the parent
types', and 2 are not found.
The value goes to that property's UniqueId.
A value that the instance's own `PropertyValues` give wins.
Nothing of it was loaded by a game.

**A widget's properties are its file's and its widget type's** (all games).
A widget file's `WidgetType` and that type's `ParentWidgetType` chain declare custom properties that every widget of
the type has.
The bindings read and write them as the widget's own, by UniqueId (117: 902 binding ends, the History Editions:
1,137).
The preview gives the widget those properties with their declared defaults (`scope.widget_types`; the file's own
declaration of a UniqueId wins).
Such a binding therefore reads the type's default, or the value passed in, instead of nothing.

## The old interface

For 2070, 1404 and 1701 the third tab, **Old interface**, is a read-only page.
Its game box picks 2070, 1404 or 1701, and follows the Toolbox's game choice where that is one of them.
The page shows the dialogs, templates and backgrounds of the game, a dialog drawn with its pictures and texts, and an
inspector for the widget picked.
The dialog is drawn through the same drawing the other pages use, and the page has the Layout checks dock with
*Compare with a screenshot...* ("What the three pages share").

### Play mode on the old interface

The page has the same **Design** and **Play** switch as the Phoenix page (F5 and Shift+F5).
In Play mode the mouse acts on the open dialog and nothing is picked.
A file opened while Play mode is on is played from its opening, and Design shows the dialog as designed again.

| Input | What plays |
|---|---|
| Opening | each shown widget's `Show` sequence and script, so the HUD frames slide in |
| Hover | the button's state picture with its cross-fade and text colour, the shared effects (the growing buttons, the sliding tabs) and the widget's sequence |
| Press and release | the pressed state, the bounce, then the click |
| Click on a toggle button | the checked state, one button on per group, and the card page its script or its group names, with the page's transition |
| Drag | after the start threshold the drop zones show their highlight pictures |
| Rest | the tooltip after 500 ms, by the widget's alignment |
| Right button | the `Rightclick` state while held, then its sound and event on the release |
| Wheel | the nearest scroll box under the pointer moves its content; a slider with its wheel on takes a step |
| Slider | the value follows the pointer along the slider and the arrow keys |
| Combo box | a click opens the list below the box, a row takes it; the entries come from code, so a dialog's lists are empty |
| Keys | Tab and Shift+Tab walk the tab stops (per parent by `TABINDEX` then `ZORDER`, depth first, hidden subtrees skipped, enabled not tested, wrapping), Return and Escape press the frame's accept and cancel buttons, Space the focused one |
| Main menu pages | a click whose script calls the page stack opens the dialog the page name stands for; a Back button returns to the one below |
| Sounds | listed, not played: which GUID each event asks for is in the session's list |

The game's own scripts do not run.
What it would do stays out: values written into windows, the text fields' typing and the sounds' playing.
The dialogs' Lua is not run either: only the shared effect functions and a few fixed statements are understood.
3D tilts and flips of effect panels are drawn flat; scroll bars, a slider's thumb, an open list and the keyboard focus's picture are not drawn.
Nothing of this was held against the game.
The rules, with which are the game's and which are inferred, are in the old interface's engine plan ("O6: what is built").

## What the three pages share

The Phoenix page, the Anno 2205 page and the old interface page are three views of one set of tools, so what you learn
on one carries to the others.

- **One document view, so far on the Anno 2205 page.** That page lists its movie as a tree of elements with typed
  property rows, and where the movie has states (its frame labels), tracks (a timeline's depths that move or fade) or data
  slots (the fields and events its code takes and raises) it lists them too. The Phoenix page and the old interface page
  keep their own tree and inspector for now.
- **The Layout checks dock on every page.** A page's checks are the shared ones (a text wider than its box, a picture
  past the frame) and then the page's own: the Phoenix page's references, the Flash page's unresolved pictures, large
  pictures, missing font descriptors, colliding frame labels and unread data fields (the Flash editor's sheet,
  "Frames, checks and the comparison", lists them).
- **Compare with a screenshot, on the Anno 2205 and old interface pages.** The dock's *Compare with a screenshot...*
  draws the shown frame at the screenshot's height and says how many of its elements sit where the screenshot shows
  them. A screenshot that is not the shape of what is open is refused. The Phoenix page has no such button yet.
- **The old interface drawn like the others.** The 2070, 1404 and 1701 dialogs are placed into the same draw list the
  other pages use, so the picture, the checks and the comparison behave as they do there. Play mode on the old page is
  unchanged: its page fades, blur panel and hover effects are drawn on top of that picture.
- **A timeline for tracks.** The Anno 2205 page has a *Timeline* dock beside the checks: the selected element's tracks as
  rows of keys. It is read only, and shows each key's time, value and curve when picked. The Phoenix page's own
  sequence editor edits animations; the old page has no tracks to show yet.
- **Where a page differs on purpose.** The Flash page draws a movie's first frame with its own preview picture and the
  later frames and the checks with the shared drawing, so the first frame stays the picture it always was.

## Speed

A file is opened off the window's thread (decoded and checked for a byte-for-byte re-encoding: "opening ...").
The one asked for last is shown.
A scene is placed off the window's thread too: opening one shows "laying out the preview ..." in the status bar while
the rest of the window answers.

An edit, an undo or redo, a sample value or a revert made meanwhile waits.
The editor makes it when the layout is done, in the order it was asked.
That order has these consequences:

- A file opened after a waiting edit opens after it, so the edit is made in the file it was made in.
- An edit asked for while the open waits is made in the file shown then.
- An edit reads what it changes when it is made, so two moves that waited add up.
- A view switch (the design view, the hidden layers, the timeline) is taken by the next layout.

What the layout computed is kept between edits, with the files and sample values it read.
So an edit places the edited file again and takes the widget files it places from what was kept.
That takes 0.1 to 0.2 s for the largest scenes (the construction menu, 84 s before).
The elements of a list that hold no given value share their work, so the sample panel lists the first element's
values.
A value set under an element's key separates that element.
A sample value set by hand places again only what read it, and a changed view switch starts over.

## What is planned

Not built yet. The editor is to learn how Phoenix's own developers build a component: a base from the shared library or
the game's layer, public inputs and outputs named by direction, hidden helper operators, a fractional pivot, a backing
that follows its content. The plan is in ten steps, in this order; each one comes with its tests and none has been tried
in a game.

- **An Interface table.**
  One table of a component's inputs and outputs, with the direction read from the dash naming, the three groups
  (inputs, outputs, helpers) and a warning for an input nothing reads.
  A calculation chain is made with its helper operators hidden.
- **Arrange commands.**
  Commands that give a selection the structure Phoenix uses (a plate behind a content, a stack with padding and
  alignment), each checked afterwards, each one undo step.
  The pivot is set in fractions; a component can be shown at rest and open.
- **Layer chips everywhere.**
  The layer of an item (shared library, the game's own, yours) shows on every Outline row and on a type's parent chain,
  an instance has an Inputs table with a reset, "Make our own copy" copies a read-only item into the project, and an edit
  of a placed library file is refused with the reason.
- **Make a list.**
  One command builds a typed list with its template, one item, the list's providers, the flagged bindings and the
  matching count, and a hand-made per-item binding is badged.
- **New component.**
  A dialog that asks for the component's purpose, shows the base tree with the layer chips and the use counts, writes
  the scene skeleton and refuses a GUID that belongs to the library or the game.
- **Compare shapes.**
  A strip that shows the screen in the four default window shapes side by side with the scale each one gives the root.
  A structure check on the `AspectRatio` value follows Anno 117's own convention.
  A command makes a component grow with the interface size by writing the two bindings it needs.
- **A Compare dock.**
  The old interface's screen and the Phoenix result in the same state and window shape, in four modes (side by side,
  blinking, overlaid, the difference picture), with a linked selection, a list of differences and differences accepted
  with a reason that stay in the project until the element changes.
- **Verdicts.**
  An extension can register a verdict for a screen (converted, compared, to check in the game, seen working); the dock
  shows it as a chip and says so when none is registered.
- **A Build guide.**
  A short checklist of the steps of building a component that ticks itself from the findings, first-run cards, and a
  command and palette entry for everything above.
- **The scene area.**
  Screens are laid out in a centred 16:9 area, so a 21:9 window shows one uniform scale.

Also open:

- **Old-engine quirks.**
  The check exists in the engine but no panel shows it yet.
  It flags a value or a mechanism that exists only because the source game's engine worked as it did (a value only its
  arithmetic produced, a timeline replayed frame by frame, a per-frame script, a patched effect).
  It only warns; each finding offers to drop it, to say it in Phoenix's own means, or to make it an item of yours.
- **Two views of one screen as a tab.**
  The source page and the preview are shown in separate places today; a tab that holds both at the same state with
  picking linked is planned as the Compare dock above.
- **Smaller additions.**
  An edit that changes, removes or duplicates the id of an element that other data points at (a tutorial hint, another
  file) warns first and names who refers to it; copy and move keep ids.

All of it works the same for every source game that has the concept: where a source has none (a game with no shared
library, an engine with no live signals), the part says so and shows what the source has.

## What a person should try

1. Open Anno 117, and open `maintitlescene`, `loadingscreenscene`, `romanizationchoicescene` and a widget file of the
   construction menu.
   Compare the preview with the game's screens (the design view on and off, View > Fill unbound data with placeholders
   on and off).
   Look at Checks for what did not resolve.
2. Select a label, change its `Text`, Save into the project, Build mod in the Project window, and start the game with
   the mod.
   The text must show (and `mods/mod-loader.log` stay clean).
3. Move an element with the mouse, Ctrl+Z, Ctrl+Y.
   Add an image from the Gallery and point its `Image` at another image asset's GUID.
4. In Bindings, change an operator of a binding that feeds a visible value and watch the preview.
   Add a New binding from a constant to an element's `AlphaTint`.
5. Name an id in View models and see it in the graph.
   Write a sample value and see the preview follow.
6. Play an animation on the timeline (the title's `Anim_In`).
   In Sequence move a key, add one by a double-click, change its interpolator, and Ctrl+Z.
   Play "the file's tweens" of a file with an Animator and change a tween's end value.
7. Open Anno 1800 and a scene of it.
8. Drag an image from the Gallery into the preview.
   Right-click its `Image` field > Choose and select a picture.
   Set a label's `TextStyle` the same way.
9. View > Scene behind the UI > Show the 3D scene, then Draw it from a model of the game... and select
   a residence.
   Open `statisticsscene` or `blurscene` and compare the blurred glass with the game's over a city.
10. View > Scene behind the UI > Draw it from an island of the game... with a pool island.
    Compare the blur and the darken over it with the game's over the same island.
11. Open `statisticsscene` (its files nest 24 deep) and a scene with a list fed by its file's preview values.
    Compare the list's size and the deepest parts with the game's screen.
12. With the link helper and a session running, open the HUD's scene and take the live values.
    The game's texts and icons show in the preview.
    Close the game and open the file again: the recorded values fill it, and the status bar names the build and the
    time.

## Language

The UI app's windows are in English or German.
Choose the language in the settings (General page, "Language"); it applies the next time the app starts.
Game data (asset and file names, the games' own texts) is shown as the game has it.
See [the Toolbox's guide](../start/suite.md#language).

Next: [The Flash UI editor for Anno 2205](flash-ui-editor.md). See also: [Anno 117 UI files (Phoenix, `data/ui/studio/generated`)](../formats/phoenix-scene-format.md), [Anno 117's glyph data files (Slug fonts)](../formats/slug-font-format.md), [Anno 117 Lua interface](../formats/lua-api.md).
