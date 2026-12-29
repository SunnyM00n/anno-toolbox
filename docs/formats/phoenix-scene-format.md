# Anno 117 UI files (Phoenix, `data/ui/studio/generated`)

This page is read from the files themselves (4,824 files of update 3.0 named by GUID, 185 bytes to 46 MB).
Anno 1800 uses the same UI system and container one generation earlier (6,870 files). The Toolbox's codec is
`formats/phoenix.py`. It turns bytes into an object tree and back, and it re-encodes every shipped 117 file byte for
byte, all 6,870 of 1800's and all 732 of the History Editions'. `phoenixedit.py` is the editing and construction side
(find, read and set fields, clone, insert, build new objects, widget files and bindings). What the game was seen to
accept is marked as seen in the game. The bindings haven't run in the game yet.

## Coverage

The columns are three passes over the files, each one further than the last.

| | First pass | Second pass | Third pass |
| --- | --- | --- | --- |
| types in the schema | 187 | 199 (update 3.0: 8 converters, 64-bit keys and tracks) | 199 |
| types named | 74 | 176 | 193 (Anno 1800's: all 165) |
| field entries named | 297 of 414 | 351 of 418 | 383 of 418 |
| distinct field hashes named | 209 of 297 | 244 of 297 | 272 of 297 |
| enum types named (element types of enum fields) | | 10 of 26 | 25 of 26 |
| built-in widget properties | 8 inferred from bindings | 102 read from the game's tables (7 widget classes), all 8 confirmed but one | 102 |
| converters | 1 known (pass-through) | 60 described, 66 of 69 named | 60 described, 67 of 69 named |
| 117 files re-encoded byte for byte | 4,691 of 4,692 | 4,824 of 4,824 | 4,824 of 4,824 |
| 1800 files re-encoded byte for byte | not tried (2,164 decoded) | 6,422 of 6,870 | 6,422 of 6,870 (6,464 with the History Editions' layouts, 6,737 with 1800's earliest, 6,828 from the bytes, then all 6,870) |
| History Editions' files re-encoded byte for byte | | | 307 of 732 (then all 732) |

A name is accepted only when its CRC32 equals the stored hash. Field names themselves are stored as hashes only. Seven
of the names are scoped to their widget class (such as the image widget's `DynamicImageSizing`) and are kept out of the
plain names the schema files carry. "Open" below lists what is still unnamed.

In this document **converter** is the game's own word for a binding operator (`ConverterInstance` and its subclasses,
"Converters" below).

## Container

| offset | size | content |
| --- | --- | --- |
| 0 | 5 | `PHX` + kind: `WI` widget (3,076 files), `IM` image (939), `EN` enum (126), `SC` scene (~270), `CP` component, `BE` widget type, `EF` effect, `TA` atlas, `VI` video, `PA` palette, `FT` graffiti font, `FD` font data (up to 46 MB), `TS`, `LF`, `EC`, `FF`, `LG` |
| 5 | 3 | version of the editor that wrote the file (28.7.1, 28.9.1, 24.0.0, ...); new files carry 28.9.1 |
| 8 | 2 | serializer version, `0x109` in every file; the reader accepts `0x101`..`0x109` and `>= 0x8000` |
| 10 | 4 | constant `0xBAB1F4CE`, checked when the version is `>= 0x107` |
| 14 | 2 | flags, `0x1CF0` (older versions encode it as a byte 0/1/2 mapped to `0x746`/`0x30C`/`0x1CF0`) |
| 16 | varint | number of type-table entries |
| 17 | n x (20 + varint) | type table: `u32` type hash, 16-byte schema GUID (the layout version of that type, below), varint number of objects of the type in the file |
| ... | | shape prefix, then the root object |

No compression, no encryption. Varints are LEB128 (7 bits per byte, low group first, high bit on every byte but the
last). File kind to root type: `WI` ContainerWidgetTemplate, `SC` SceneTemplate, `CP` ComponentTemplate, `BE`
WidgetTypeTemplate, `EF` EffectTemplate, `IM` ImageAsset, `TA` ImageAtlasAsset, `VI` VideoAsset, `EN` EnumAsset, `PA`
ColorPaletteAsset, `FT` GraffitiFontAsset. Every type table starts with the root type's chain, which always ends in
`Object`, `bb96607d` (ManagedObject), `Asset`.

## Names are CRC32

Type and field names are `zlib.crc32(name)`, little-endian. The field layout of every type - type code, element type,
flags, name hash, serialization order, and the schema GUID of its current layout version (`guid`) - is
`phoenix-schema.json` (update 3.0) and `phoenix-schema-1800.json` (Anno 1800, 165 types: the same hashes, older
layout versions), both as the games' own type tables give them. The schema files carry a name only where its CRC32
equals the hash. Most names aren't stored as strings
(compile-time hashing), so the unnamed rest stays hashes rather than guesses.

## Object encoding

- **Object**: `u32 type hash`, varint count of stored fields, presence bitmask (MSB first; bit 0 is the Object base
  field, never stored), then the present fields in raw field-table order along the parent chain (Object, ..., the
  type). Not stored: fields with offset 0 (computed), fields with flags `0x2000` (editor-only) and fields with the
  flag bit `0x80` (set at run time: the one is a label's `TextSizingFactor`, flags `0x2080`); fields with flags
  `0x12000` (NameCrc, name strings) are stored. The `0x80` rule is read from the files: with `TextSizingFactor`
  counted, every label field after it is four bytes off, and the 557 labels whose values the running game showed store
  them only without it.
- **Root**: 16-byte GUID (the file name, little-endian UUID layout), then the object. **Inline object**: `02 flags`,
  then the object; flags `02` means a GUID precedes the type hash (widget instances, animation instances carry their
  own).
- **Sizes**: bool (0x100) 1, u8 (0x400) 1, u16 (0x600) 2, i32 (0x700) 4, u32 / enum / float (0x800, 0xb00, 0x1000)
  4, i64 (0x900) 8, u64 (0xa00) 8, vec2 (0x1100) 8, vec3 (0x1200) 12, vec4 (0x1300) 16, ID (0x1900) 16, 0x1a00 8 (the
  key types `Int32Key`, `UInt32Key`, `Int64Key`, `UInt64Key` name the integer codes). String (0x1700): varint length, then `01` and the
  UTF-8 bytes when non-empty.
- **Lists**: the low bit of a code. 0x801 = count + u32s (PropertyIdPath), 0x401 = count + bytes (the font blobs of
  `PHXFD`), 0x4201 = count + inline objects, 0x4401 / 0x4100 = count + asset references.
- **Objects and references**: 0x4200 one optional inline object (a zero byte means none), 0x4000 an embedded object
  (inline frame, always present), 0x4300 / 0x4400 one optional asset reference (flags byte, then `u32 hash + GUID` when
  non-zero), 0x1f00 a boxed value (`u16 type code`, then the value; a boxed 0x4000 is `u32 type hash` + inline frame).
- Enum values are little-endian u32; `NameCrc` is the CRC32 of the sibling name string; `Color` is three bytes R, G,
  B. Empty lists and references cost their count or flags byte only.
- **Colours** (counted on 117's install): a colour is a `ColorType` object (`33d396c1`: a palette asset, the
  palette entry's ID, the plain `Color`). It is stored embedded (0x4000: `ColorTint`, `BackgroundColor`, a colour key's
  `Value`) or boxed (0x1f00 with `00 40 c1 96 d3 33` before the object: property values, custom property defaults,
  binding constants). All 1,912 boxed objects of the shipped files are colours. The reader gives both forms as one
  colour value (`uiengine.fields.SColor`); where a palette entry is named, its colour is what is drawn.
  It writes a boxed colour back by changing the box's `ColorType` object (`fields.set_boxed_color`): a colour with no
  palette entry written with its own value keeps its bytes (242 of 242).

## Layout versions

The shipped files were saved over the whole development, and an object's field count is the count at save time. A
type that gained fields later still has old objects with a smaller count. **The type table says which layout each
record has**: the schema GUID of a type-table entry is a per-type layout version. Every (type, GUID) pair in the
shipped files always lacks the same fields, and the current GUIDs lack none. `OLD_LAYOUTS` in `phoenix.py` lists the
21 older versions (type, GUID, missing fields), derived from the files; new fields aren't always appended at the end
(WidgetInstance `ConsiderSize` sits after `Scale`). `ALT_LAYOUTS` holds the one version that isn't a subset of the
current fields: FallbackFont in the `PHXEC` files has a 1-byte field after `Font` and no `ScalingType`.
`EXTRA_TYPES` registers `d251ac32` (34 objects), a field-less ConverterInstance subclass the schema files lack. A
subclass object uses each record of its chain in the version the table names for that record. For a GUID the tables
don't know, the decoder tries candidate layouts that must read cleanly (bools 0/1, inline objects starting with
`02`): the tail of the field list, then any single field.

**Other games' schemas are layout versions.** Anno 1800's type records carry the schema GUID of their own
layout, which 1800's files name in their type tables; the decoder takes that record's exact field list from
`phoenix-schema-1800.json` (`phoenix.version_layouts`), also where today's record has no fields at all (1800 keeps
`LocalizedFont`, `Size`, `BaseColor` in `TextStyleBaseAsset`, 117 moved them into the two text styles). A record
missing from a file's type table didn't exist when the file was saved (1800's `WidgetTypeTemplate` derives from
`Asset` directly, without the custom-properties record `068cd567`): it is left out when reading and writing. 1800's
schema has six fields 117 dropped (two lists of `ContainerWidgetTemplate`, `LanguageIgnoreItalicAndBold`, three bools)
and the binding operator `SubstractConverterInstance` (`d251ac32`), which 117's schema lacks while its old files still
use it.

New objects are written in the newest layout the shipped files use (`phoenix.layout_versions`). A label is written in
the current layout, as 1,026 of the 1,100 shipped labels are; the other 74 lack `BaselineY` (1800's labels lack it
too).

The History Editions' files are a third set of layout versions, with records whose parent differs and a field
written after the counted ones (`phoenixhistory`; "The History Editions' files" below).

## Shape prefix and type table (the writer)

Between the type table and the root object every file carries a shape prefix that lets the loader pre-allocate:
`varint kinds, (kind u8, varint total)*, varint 0, varint token count, varint token bytes, tokens, 02` (the `varint 0`
is the total of the kind `00` tokens, which only the History Editions' typed value lists make). The tokens are a
pre-order walk of the object tree: `40 01 typeIndex` for the root and every object in a 0x4200 or 0x4201 field
(embedded 0x4000 and boxed objects have none); `42 count` for a non-empty object list, before its elements; `code>>8
count` for a non-empty list of plain values (`08` for 0x801, `04` for 0x401 byte blobs); and after the object's fields
one `51 count` per such list whose field has flag 0x10000 (the PropertyIdPath lists). The totals are the sums of the
token counts per kind, in descending kind order. The type table is the same pre-order: an object adds its own type,
then walks its chain from Object down, each record added when the serialization reaches its fields, followed by the
objects in those fields; the count per entry is the number of object tokens of that type (0 for pure base classes).
Editors up to 17.19 wrote the kind totals in another, fixed order: `08 11 51 07 10 19 42 01 17` (every multi-kind
total of 1800's 4,370 such files and 117's `omtroopscene` keep it; how the old editor arrived at it isn't known). The
decoder keeps a file's order (`Decoder.kind_order`) and `phoenixwrite.save` writes it back; new files take the
descending order.

## Editing and new files (verified in the game)

`phoenixedit` works on the decoded tree: `set_field` sets or adds a plain field (an absent field becomes present),
`clone_object` copies a subtree with fresh GUIDs for instance objects and remaps references to them inside the copy
(animation tracks target instances as `ref ManagedObject <guid>`), `insert_object` adds to an object list, `set_name`
keeps `NameCrc` = CRC32(name), `set_ref` points a reference at another file, `adopt` merges the layout versions of an
object taken from another file and refuses a mismatch. Seen in the game:

- A re-encoded title menu with its `Content` rotated by 10 and scaled to 0.75 drew tilted and shrunk.
  So mods replace generated UI files, the writer's output is accepted and `RotationAngle` is in degrees.
- A **new widget file** `381bfbe6-8486-5238-9355-4284077db5e0` (GUID = uuid5 of a fixed name), a copy of the title logo
  widget with a cloned label, plus a **new instance** in the title menu pointing at it, showed as a second logo with
  the label: files that exist only in a mod folder are found by GUID.
- Coordinates of the title menu are in a 1920 x 1080 reference space; the news panels on the right cover x > ~1500
  from y ~450 down. A label with `Text` set and no `LocalizationId` shows the text as is.

## Bindings

This section comes from the shipped files (all 3,076 widget files), not from the game's own rules. None of it has been
seen in the game yet. `phoenixedit.CWidgetFile` builds the bindings.

- **Where values come from.** A widget file or scene declares custom properties (`RuntimeCustomProperties`
  `18b0dff0`, CustomPropertyInstance: UniqueId, PropertyType, a boxed DefaultValue, PropertyAccessibility,
  PropertyNameCrc = CRC32 of the name; older templates store the list in the template's record itself, as
  `CustomProperties` `d8079fd1`; they are 3,876 files of the previous generation and the History Editions' files). The property
  types (enum `CustomPropertyType`), named in the component descriptions and matched to the stored values: 0
  Boolean, 1 Int32, 2 UInt32, 3 Float32, 4 String, 5 Vector2, 6 Vector3, 9 Event, 10 Action, 11 WidgetSibling, 12
  Array, 16 AnyGameObject, 17 Enum, 18 Color, 19 ObjectReference, 22 Spacing, 23 WidgetChild. The gaps: 8 Object, 13 LocalizationId, 14 Vector4, 15 Unknown, 20
  Undefined, 21 Guid; 7 is unused and 11 is plain `Widget` there (117's `Image` and `AnyEnum` are still unplaced). Accessibility (enum
  `CustomPropertyAccessibility`): 0 Public, 1 Private, 2 Hidden (what widget files store for their hub properties), 3
  Constant. A property of type 19 holds a game object (`ObjectTemplate`, a C++ data class such as the governors bar's
  scene data; its fields have UniqueIds of their own, fixed by the game). Scenes call theirs
  `GameContext`. Labels show strings the game objects carry already formatted; 117 has no expression text in a
  label (none of the 201 labels with a `LocalizationId` uses `{...}` or `[...]`), while loca texts and the infotips
  (`data/infotips/export.bin`) carry Lua expressions in braces with a formatter, `{Area.Current.ID ~SignedRounded}`,
  evaluated by the game code that fills a game object. No Lua reaches a live scene.
- **Data objects** (`DataProviderContainers` `8fda299c`, a list of `DataProviderContainer` `b0dd1389`;
  `DataSourceObjectTemplate` `9352ec5e` names a list's element class): each a `DataProviderPath` (`15a30137`; its
  former name was `DataProvider`) of `DataProviderId`s (`7e4fae85`: DataMode, `DataProviderObject` `b25f63de`).
  DataMode is the enum `DataProviders`: 0 Widget (a child instance: reference type `bb96607d` +
  the instance GUID), 1 Self (the widget itself), 2 Animation, 3 WidgetItem (the item widget made for a list
  element), 4 DataItem (the list element), 5 Group (a group on the way down to an instance); 3 and 4 occur without a
  reference.
- **Binding ends.** One index space: the PropertyContainers (`1bb72d66`: the data object index `DataProviderIndex`
  `a86f2815`, a path of
  PropertyIds `6e5a7f0e` = (PropertyField, UniqueId), UseCount = the bindings using it), then the
  `CustomPropertyContainers` (`7ff8905c`, `9df79719`: an index into the widget's own custom properties,
  PropertyField, UseCount), then the `ConstantPropertyContainers` (`8e4aa971`, each a `ConstantPropertyContainer`
  `fb2cf8c8`: a type and a boxed value). The constants come last, not between the other two (in the 1,970
  shipped files that have both kinds, the other order would make 8,504 binding targets constants and this one none;
  `uiengine/bindings.py`). `DynamicBindingCount` (`7fefac90`) equals the number of bindings with `IsDynamic` set (in all 3,377 shipped files; the
  non-static count differs in 544 of them). A binding is marked `IsDynamic` when one end goes through a provider of mode 3
  (a list's item) or 4 (its element); only those are evaluated for each item, and a typed list needs the mark. A widget's own single-level property is
  always reached through a CustomPropertyContainer; a path through a game object or a component starts at a data
  object: `[(1, property), (1, field)]`, `[(1, component instance UniqueId), (1, component property)]`.
- **PropertyField** (enum `PropertyField`): 0 None, 1 Self (the whole value), 2 / 3 / 4 / 5
  VectorX / Y / Z / W (bindings write single coordinates of positions and scales this way).
- **Built-in properties** of a widget instance are UniqueIds from `0x80000000`, one table per widget class (the
  same IDs in Anno 1800, which lacks 55-57 and those from 68 on). The earlier guess
  `0x80000004` Scale was wrong: `0x80000004` is **Size** (vec2, how the shipped bindings size widgets), Scale is
  `0x80000035`. The other seven guesses hold. `phoenixedit.BUILTIN` (and `BUILTIN_VIDEO`, `BUILTIN_ANIMATION`) holds
  them all; every ID the shipped bindings use is in the table.

  | class | properties (ID - 0x80000000) | events | actions |
  | --- | --- | --- | --- |
  | Widget (every instance) | Position 01, PivotPoint 02, RotationAngle 03, Size 04, ColorTint 05, AlphaTint 06, Visible 07, Scale 35, BoundingBoxPosition 36, BoundingBoxSize 37, LayoutScale 3f, ZIndex 46, ConsiderSize 80 | AddedToScene 3c, RemovingFromScene 3d, RemovedFromScene 4d | |
  | CompositeWidget (containers) | ReferenceSize 3e | WidgetCollectionModified 66 | |
  | LabelWidget (also a composite) | Text 08, Html 09, LocalizationId 0a, LineSpacing 0b, LetterSpacing 0c, RelativeOffsetY 0d, AbsoluteOffsetY 0e, TextPlane 0f, FlipWhenRTL 44, DisplayedText 4f, DisplayedOffset 51, DisplayedSize 52, MaxCharCountPerLine 53, MaxLineCount 54, HorizontalSizing 55, VerticalSizing 56, BaselineY 57, AlignmentX 61, AlignmentY 62, HorizontalOverflow 63, VerticalOverflow 64, ActiveAreaType 65, Leading 67, BaseColor 68, IsOutlineEnabled 69, OutlineColor 70, IsShadowEnabled 71, ShadowColor 72, ShadowAlpha 73, ShadowDistance 74, ShadowAngle 75, Italic 77, Underline 78, OutlineAlpha 79, Strikethrough 81, Bold 82, TextSizingFactor 83, NumbersStyle 88, Fractions 89, StandardLigatures 8a, DiscretionaryLigatures 8b, StylisticAlternate 8c | | |
  | ImageWidget | DynamicImageId 2a, UVOffset 38, UVScale 39, UVRotation 3a, UVApplyRotationAfterScale 50 | LoadingStarted 40, LoadingCompleted 41 | |
  | VectorShapeWidget | | LoadingStarted 4b, LoadingCompleted 4c | |
  | VideoWidget | DynamicVideoId 3b, AutoStart 45, Volume 47, Mute 48, Repeat 49 | Started 18, Stopped 19, Paused 1a, Resumed 1b, Restarted 1c, Completed 1d, Looped 4a, BufferingStarted 84, BufferingStopped 85, SeekingStarted 86, SeekingStopped 87, LoadingStarted 42, LoadingCompleted 43 | Start 13, Stop 14, Pause 15, Resume 16, Restart 17 |
  | Animation | | Started 23, Stopped 24, Paused 25, Resumed 26, Completed 28 | Start 1f, Stop 20, Pause 21, Resume 22 |

  The IDs missing from the table (10-12, 1e, 27, 29, 2b-34, 4e, 58-60, 6a-6f, 76, 7a-7f) are in neither game. The
  table has one more: `0x8000004e` is ImageWidgetInstance's `TextureAddressingMode`. Anno 117's files store the field itself
  on 8,255 image widgets in 1,943 widget files and 42 scenes (values 0, 1, 2, and 4 twice). No shipped binding writes
  the ID, so whether 117 takes a binding on it isn't known. `phoenixedit.BUILTIN` names it for the preview's drawing,
  and the editor lists it for image widgets. Note: counted in the installed game.
- **Bindings** (`DataBinderInstances` `a4336119`, each a `DataBinderInstance` `edcf0433`): `SourcePropertyIndices`
  (`28c38074`) to `DestinationPropertyIndices` (`cec4084b`), a converter (below), `IsStatic` 1 (bound widgets carry it
  too), `IsDynamic`, a ProfileID.
- **Converters** (`ConverterInstance` `6fd1ffc4` and its subclasses; what each computes was established with
  test values). The base stores `BindingMode` (enum `BindingMode`: 0 OneWay, 1 TwoWay, only on
  TwoWayAssign), `IsDynamic` (1 when a variadic converter has more than two inputs), `570c3823` (the input count, up
  to 3; absent beyond) and `3f22df21` (the output count); files saved by older versions store `BindingMode` only. Results take the target property's type (an int target truncates). The editor names a converter's hub
  property after it, so the hub names in the files (`LogicalOr`, `SignConverter_01`, `TruetoFalseChange`) are the
  class names without `ConverterInstance`.

  | family | converters (inputs -> outputs: what) |
  | --- | --- |
  | Assign | `Assign` c346a1bd (1->1, the value; 63 % of all bindings), `TwoWayAssign` bba41a31 (the same, both ways), `EventAssign` a3de9f56 (value + events: in0 when an event fires), `IfTrueAssign` 0b2ef3a9 / `IfFalseAssign` e6623aa6 (in0 while in1 is true / false, else no write), `IfTrueFalseAssign` fa72bb0a (3->1: in2 ? in0 : in1) |
  | `Numerical` 0f7f54d0 | `Add` 97f3862c, `Subtract` 072acb84, `Multiply` d5037298 (2..8 inputs folded left; numbers, vectors, bool as 0/1), `Min` 616bee77, `Max` 4815136f (2), `AddColor` 23bf72e5, `SubtractColor` f98fa2f7, `MultiplyColor` b8770396 (per channel, clamped 0..255; multiply is a*b/255), old files' `Substract` d251ac32 |
  | maths | `Divide` b52f3dd9, `DivideColor` 4a39ee27, `Modulo` dbe093fe (integers, C remainder), `Clamp` 76af01ea (value, min, max), `Abs` c5a2db43, `SignConverter` 8bd85eca (negates: -x), `SquareRoot` a150854b, `Floor` 55bed03f, `Ceil` 22b69259, `Round` 9b18e043 (half away from zero), `Sin` 98550e35, `Cos` 38473df0, `Tan` 70b0b523 (radians), `DegreeToRadian` 3227879c, `RadianToDegree` 719fa13c |
  | casts and text | `BoolToNumber` a91becfd, `NumberToBool` 0f8445b8 (x != 0), `NumberToFloat` 4aa26b0b, `ValueToString` 19296de7 (7.0, 2.123456, 5, bool 1), `StringToValue` fb38a630, `ConcatValues` ef9a050c (2..4 string forms joined) |
  | `Comparison` 837c5320 (bool out) | `Equal` 9bd3b2dc, `NotEqual` 1bd6542a, `Greater` 14cebcc9, `GreaterOrEqual` 08ac46a1, `Lesser` 72eb91e5, `LesserOrEqual` acef0b0a, `IsInRange` 2308d788 and `IsInRangeButNotEqual` de094420 (value, min, max; an event target fires on entering the range) |
  | `Logical` d0ff2941 | `LogicalAnd` 06ac2bda, `LogicalOr` 9759e6fa (folded; integers bitwise), `LogicalXOr` cf6f7bda (2); `LogicalInvert` 111e8241 (NOT), `IsNull` 2bd13d9d |
  | events | `EventToBool` be36f265: `EventToTrue` c32c7054, `EventToFalse` 130e634e, `EventToBoolChange` 599c5545 (toggles); `FalseToTrueChange` f8fa428f, `TrueToFalseChange` 5b0e8ff5, `ValueChange` 4c9ce34d (fire an event on that change), `Delta` 13ffffc1 (1->4: the difference, then events on increase, decrease, any change) |
  | `Enum` fa20916b (`EnumAsset`, `BindingInfos` = `EnumValueId`, `TargetIndex`) | `EnumToBoolean` d7ef3d58 (1->N: target `TargetIndex` true while the enum has `EnumValueId`), `EnumToEvent` 5e3ef09a (fires it), `EnumToValue` 6c4a2404 (`EnumAsset`, `RuleId`: the value of the asset's conversion rule) - not run with test values; the values the running game showed agree with `EnumToBoolean` and `EnumToValue` in every result (324,703 and 346,218) |
  | once | `OneTimeAssign` ca83747e (by its name an Assign that writes once; one shipped use, not run) |
  | update 3.0 | `GetCount` 09d78724, `IsEmpty` 25838498, `GetElementAt` 4dad286c, `GetRandomValue` 8a049cb7 (named, not run; the running game showed 4 results of the first and 8 of the second, and no shipped file uses the last two); 1c36f9d9, 54c1710a, bc24ca1c unnamed |
- **Formatting a number**: the shipped component `NumberToString` (`3cfe5969-9b13-482a-be97-0822d423be79`,
  `data/ui/pwl/components/numbertostring_*.json` holds the editor's description): EntryFloat (UniqueId 2058452119)
  in, ReturnString (2116040279) out, Precision, IgnorePrecisionIfInteger.
- **The serializer stores every field** of the objects it writes (no shipped widget instance leaves one out), so
  `phoenixedit.new_object` writes all of them too, with the values most shipped objects carry (`DEFAULTS`).
- **A click is a property.** The shipped button is the game's `AnnoButton` type (269 placings in 267 files); the
  checkbox below is another widget, used in 2 files, and is not the button. The widget `785206a4-4b05-4831-b256-0640e8c58165` (an image instance, the 16 x 16 hit
  area `bg_square_16`, a Focus component; its widget type `71ad579c-...` extends `16ea67bd-...`) is the checkbox:
  its bool property `3ee3bb5d` is the checked state, bound in the shipped widgets both ways to a game object field and
  to the widget's look, with no event binding anywhere. An instance of it carries its own `PropertyValue`s
  (`302142a6`, `351ac0d8`, `37fbd979`, `3f62520f` and the component path `[70da9535, 75a09f6b]`, all false, and
  `3ee3bb5d`). Binding `3ee3bb5d` of an instance to a custom property of the panel makes a click a change of that
  value.
- **A scene's data object travels down by bindings.** Every object menu scene holds one game object
  property (`Scene_data`, type 19; its `ObjectTemplate` is the data class) and binds it to the same kind of property
  of its container child, which binds a field of it to the next one, and so on down to the labels: a field path
  `[F, 28b5e4d0, 2b2357a9, 2988ddf5]` (property, then field IDs) bound into a label's Text (`0x80000008`) is the
  building's name, `...2baaf451` into `0x8000000a` its loca ID, `[F, 28b5e4d0, 24d41061, ...]` the category and
  `[F, 28b5e4d0, 28738f9a]` into an image's `0x8000002a` the building's picture (`F` is the scene's field for its
  header, one ID per scene). Where a child's game object property is bound from a *constant* the game fills it at run
  time, with the one object of that class the parent holds. A source on a child instance
  (`[child property, field ...]`) reads the value the parent gave it. Following all of it to a fixed point gives each
  end its value. `add_scene_input` makes a new property container and a binding from the host's `Scene_data` to a
  game object property of a new instance, which moves the constants' and the custom property containers' indices
  up by one (one index space).
- **Events, components and the parts a new panel uses** (from the shipped files). A
  custom property of type 9 is an event (no default: an empty box), 10 an action. A binding from an event fires its
  target: an event property of the widget (`[child].OnRelease -> own:Close-`, how a dialog offers a click), a
  component's action (`[x].<component uid>.Play`), an animation's trigger (`8000001f`). Components sit on an
  instance (`Components`), their values as the instance's `PropertyValues` with the path `[component uid,
  property]`. Used: the `Sound` component (`0beffa0a`: `SoundGUID` `72e307e8` an `Audio` asset as a type 1 int,
  `Play` `7d1c6cc6`), `AlphaTween` (`09d9ca6f`: `StartAlpha`, `EndAlpha`, `Duration`; `Start` `78773c49`,
  `StartBackward` `789f529a`), `TabBar` (`4f14c372`, on the widget's root: `SelectedTabID` `7a2ded6d`) and
  `TabElement` (`f36d9167`: `ElementID` `733f7d1a`, `IsSelected` `7f7463c9`, `Select` `7c1f1ac1`), the tooltip
  widget `45ef2906` (its `InfoTip` component `7a9e9033`: `InfoTipGUID` `728d7f13`, `RefGUID` `7b839511`,
  `ReferenceWidget` `71ffedc5` the GUID of the instance it covers). A button's events: `OnPress` `351ac0d8`,
  `OnRelease` `302142a6`, `OnMouseEnter` `37fbd979`, `OnMouseLeave` `3f62520f`.
- **Lists.** A list widget file has a dynamic widget type (the game's scrollable grid `97a6ea9f`: its
  layout - `IsHorizontal`, the visible item counts, the spacings, `StaticElementSize` - as the list instance's
  values) and one child instance, the item. Its data objects of DataMode 4 (the element: `30000002` its game
  object) and 3 (the item made for it) carry `[4].30000002 -> [3].<item's game object property>`; the parent binds
  an array into the list instance's `DataSource` (`30000001`). Reading the item back from these data objects, and
  finding the arrays of a scene, are the same walk in the other direction. An editor preview may fill `DataSource`
  elements as values (`[30000001, 90000000 + i, field ...]`).

## Scaling, dragging and sizes the shipped files use

What Anno 117's own files do with a few fields the editor shows. **[F]** read from the files; **[I]** inferred.

- **`AspectRatio`** says how a widget undoes the root's per-axis stretch when the window is not 16:9: 0 off, 1 keeps one
  scale on both axes (the smaller of the two), 2 follows the width, 3 follows the height.
  Anno 117's own files use 1 on 341 widgets (116 of 121 at scene level) and 3 on 12 **[F]**; Anno 1800's use 1 on 1,206
  **[F]**. 2 is rare, and 3 was seen only at 16:9, where it changes nothing.
  A structure check that follows the shipped files treats 1 as the usual value.
  A panel that must keep its height when the window narrows (a frame docked to an edge) may take 3: at 4:3 the two values
  part ways, and a wide panel with 3 runs past both sides **[F]**.
- **Dragging an object onto something.** A `DragSource` holds `DragType` (an enum), `DragObject`, `DragRefGuid`,
  `DragRefGuidSecondary`, `DragRefIndex`, `DragRefIndexSecondary`, `DragRefOid`, `IsCurrentlyDragged` and
  `UpdateGhostObject`. A `DropZone` holds `AllowedDragType`, `IsValidDropTarget`, `IsCurrentDropTarget`,
  `ExtendedDropCheckInformation` and the event `DropSuccessful`.
  The game keeps one drag state: while a drag runs it holds the source's `DragType` and `DragRef...` values.
  `DropSuccessful` carries no value; a handler bound to it reads the drag state and the drop item's own data (a slot
  index or a GUID). A zone takes a drop when its `AllowedDragType` equals the source's `DragType` **[I]** and the game's
  check of the dragged reference passes.
- **A size written by a `PositionConverter`.** A container measures its own size from its children and keeps it in a vec2
  property (`Size`, `0x80000004` as a built-in property). A binding carries that property into the `Input` of a
  `PositionConverter` component on a file's root, and a second binding carries its `Output` into the property that
  needs the size (the tooltip body's `InfoTipData.Size`). A frame or a stroke follows the same declared vec2 property
  through a binding into its own `Size`.
- **`ComboBox`** is the game's drop-down: a button with a list overlay and the fields `DefaultEntry`, `Entries`,
  `SelectedIndex`, `SelectedEntry` and `ListIsVisible`. The schema's `Dropdown` type (`Show`, `Hide`,
  `HideWhenClickOutside`, `OnShown`, `OnHidden`) has no file in Anno 117, so a drop-down of the game is a `ComboBox`.

## Limits on damaged files

The reader refuses an object nested more than 100 levels deep (**[M]**: the 4,830 files of 117 nest 10 levels at most,
measured on the installed games, so the limit is 10 times that), a varint of more than 10
bytes, and an object field that is cut off at the end of the file; each raises a `ValueError` that names the offset.

## The History Editions' files

Anno 1404 and Anno 1701 as re-released ship 732 Phoenix files in `data/ui/studio/gamedata/` (`ahe/a4he0.rda` and
`ahe/a3he0.rda`, the same files in both) and, in `data/ui/studio/`, the editor's JSON documents of the same objects (807
files). **All 732 decode and re-encode byte for byte** (the codec run over every file of an install, and the
test with the games installed), each in a layout the codec knows. No file needs a guessed layout. This section comes
from the installs, and nothing it describes has been loaded in a game yet.

- **Container**: `PHX` + kind as above (294 `WI`, 271 `IM`, 41 `TS`, 30 `BE`, 28 `EN`, 18 `SC`, 17 `CP`, 14 `FT`, 7 `EF`,
  6 `LF`, 3 `VI`, 2 `TA`, 1 `PA`), editor version 1.16.0 (two files 1.15.1), serializer version `0x108`, flags `0x18f0`
  (117: `0x109`, `0x1cf0`). The scenes carry a `.scene` suffix; the other files are named by their GUID.
- **How the layouts were read**: the JSON documents hold every non-default field of every object by name (default
  values are left out; the keys follow the serialization order; editor-only keys such as `WidgetNodePosition`,
  `LayerColor` and `Comment` aren't stored), and an instance's GUID, as 16 bytes, finds its object in the binary file.
  A layout went into the codec only when every file using it re-encoded byte for byte; the decoded values were then
  compared with the JSON of the same objects, and every enum of the widgets (anchor constraints, alignments, overflows,
  texture addressing, sizing and fill modes) matches the JSON's names one to one. Where neither the JSON nor the bytes
  tell two fields apart (two adjacent zero bytes in every file), 117's order is followed; those are marked "inferred".
- **The code**: `formats/phoenixhistory.py`. `LAYOUTS` gives the 22 records whose layout differs from 117's, by (record
  hash, layout GUID), as field names of the 117 or 1800 schema or new (name, type code) pairs. `SAME` lists the 21
  versions whose stored fields are 117's (only their GUIDs differ), `TYPES` the two types neither schema has, and
  `PARENTS` the one record whose parent was another. They join the 1800 schema's versions in
  `phoenix.version_layouts`, and a file's type table selects them as it does for 1800 (`phoenix.file_layout`,
  `phoenix.chain_records` with the file's versions).
- **The records** (fields in file order after the parent chain):
  - `WidgetInstance`: `Position`, `PivotPoint`, `RotationAngle`, `Scale` (a `vec3`), then **six enums** in place of
    117's anchor point and modes: `HorizontalAnchorConstraint` (0 left, 1 right, 2 centre), `HorizontalAnchorMetrics`,
    `VerticalAnchorConstraint` (0 top, 1 bottom, 2 centre), `VerticalAnchorMetrics`, `HorizontalResizeMetrics`,
    `VerticalResizeMetrics` (the metrics are 117's `LayoutMetrics`; 0, proportional, is the only value shipped); then
    the bool `KeepAspectRatio`, `ColorTint`, `AlphaTint`, `BlendingMode`, `Visible`, `Masked`, `MaskMode`, `IsHidden`,
    `PropertyValues`, `GameObjectTemplate`, `EnumEntry`, `Effects`, `Components`, `NameCrc` (the CRC32 of the name),
    `ZIndex`, `IsStatic`. No `ConsiderSize` and **no name string**: an instance's name is only in the JSON documents
    (the document of a file is `data/ui/studio/<folder>/<name>_<file guid>.json`; every object in it, nested at any
    depth under `Object`, has its `ObjectID`, the instance's GUID in capitals, and its `Name`, whose CRC32 is the
    `NameCrc`; the editor reads them so, `uifiles.CUiFiles.names_of`).
  - `ContainerWidgetInstance`: `Template`, `CurrentGameObject` (a reference; set on two instances, as their JSON says),
    `CurrentEnumValue`, `NoAutoGameObjectCreationCustomPropertyIds` (`c3fa0951`, a `u32` list), and after the counted
    fields `DynamicProperties` (below).
  - `ImageWidgetInstance`: `Image`, `DynamicImageId`, `TextureAddressingMode` (0 clamp to border, 1 clamp to edge, 2
    repeat), `UVOffset`, `UVScale`, `UVRotation`, `DynamicImageSizing`, `FillMode`; no `TextureFiltering`, no
    `UVApplyRotationAfterScale`.
  - `LabelWidgetInstance`: `Text`, `Html`, `LocalizationId`, two bools (inferred: `PostProcessText`, `AllowResize`),
    `TextStyle`, `AlignmentX` (**0 to 3**: left, centre, right, justify, as 117 stores it),
    `FlipWhenRTL`, `AlignmentY`, `LineSpacing`, `LetterSpacing`, `RelativeOffsetY`, `AbsoluteOffsetY`, `TextPlane`,
    `HorizontalOverflow`, `VerticalOverflow` (both with 117's values).
  - `VideoWidgetInstance`, `WidgetTypeTemplate`, `DataBinderInstance`: 1800's records (`WidgetTypeTemplate` with 1800's
    chain: it holds its `CustomProperties` itself).
  - `ContainerWidgetTemplate`: `CustomProperties`, `WidgetInstances` (in this record: there is no `GroupTemplate`
    record yet), `DataBinderInstances`, `AnimationInstances`, `WidgetType`, `DataSourceObjectTemplate`, `Components`,
    `UniqueDataProviderContainers` (`6ab6e607`), `UniquePropertyContainers` (`ca35751c`), `ReferenceSize`,
    `ForceReferenceSize`, `BackgroundColor`, `Enum`. `SceneTemplate` adds `ColorPalette` only.
  - `ComponentTemplate` holds `CustomProperties` itself; `EffectTemplate` derives from `GameObjectTemplate`, which
    holds them (no `IsBatchable`, no `BaseGameObject`).
  - `CustomPropertyInstance`: `UniqueId`, `AtomPropertyId` (a `u32` neither schema has), `PropertyType`,
    `DefaultValue`, `ObjectTemplate`, `EnumAsset`, `PropertyAccessibility`, `PropertyNameCrc`, the name string.
  - `ComponentInstance` and `EffectInstance`: the ID and the template, no name; `AnimationInstance` without the name
    string; `PropertyContainer` without `UseCount`.
  - `ImageAtlasAsset`: `ImageId`, `ImageDescriptions` (the list 117 calls `AtlasDescriptions`, of `ImageDescription`).
  - `LocalizedFontAsset`: `DefaultFont`, `FontDescriptor`, `ScalingFactor`, a bool (inferred:
    `OnlyUseOfflineCharacters`), `LanguagesExceptions`; `LanguageFontException`: `Language`, `FontException`,
    `FontDescriptor`, `ScalingFactor`, the same bool.
  - `ColorPaletteEntry`: `Color` and `ColorPaletteEntryUniqueId` (no name); `ColorTheme`: `ThemeName`, a `u32` (named
    `theme-id` in the codec), `ColorThemeValues`.
  - Two **new types**: `TextStyleAsset` (`cd6d9d63`, under `Asset`) has the 15 fields of 117's `GraffitiTextStyleAsset`
    (`LocalizedFont`, `Size`, `BaseColor`, `Bold`, `Italic`, `Thickness`, `Gradient`, the inner and outer size,
    gradient, offset and colour); `FontAsset` (`0c3c261e`, under `Asset`) has `FontId`, then the ten fields of
    `GraffitiFontAsset`. Anno 1800's seven text styles of this type decode with it too.
- **`DynamicProperties`**, the values a container gives the properties of the file it places, is written **after the
  fields the count and the presence mask cover** (always there, without a bit; `phoenixhistory.TRAILING`): a varint
  count, then per value a `u32` ID and the value's `u16` type code; for a plain value a `u32` (33 in every file) and the
  value, for an inline object (code `0x4000`, the colours) the object's type hash, the 33 and the inline object. The
  codec gives the field the type code `0x1f01` (a list of typed values; not a code of the schema). In the shape prefix
  the list's count is a token of kind `00`, whose sum goes into the varint after the kind totals (0 in 117's and
  1800's files), followed per value by `code>>8 1`, an object by its own `40 01 typeIndex`. The `u32` ID of a value
  is the `AtomPropertyId` of a custom property of the placed file or of its widget type and that type's parents
  (`ParentWidgetType`): counted on 1404's install, 1,916 of 7,103 values the placed file's own, 548 its
  widget type's, 2,721 the parent types' (up to three above), 2 none of them; the value types are bool (1,795), ID
  (1,548), float (497), string (368), vec2 (334), u32 (285 and 211 of code `0x700`), colour objects (141) and vec3 (8).
- **Bindings**: the ends are 117's in other lists. `UniquePropertyContainers` holds the property
  containers (`PropertyPath`, `DataProviderIndex`; no `UseCount`) and `UniqueDataProviderContainers` the data objects
  (`DataProviderPath`); there are no own-property or constant lists: a binding reads or writes one of the widget's
  custom properties as a path on the widget itself (`DataMode` 1, the property's UniqueId). The 7,093 bindings of the
  732 files resolve every end so (`uiengine.bindings.LISTS`); a binding the editor adds is written into these lists,
  with the fields these layouts have (no use counts, no `ProfileID`).
- **The node model**: an entry that holds inline objects keeps the bytes before the first one (`head`) and, where a
  value list interleaves plain values and objects, the bytes after each one (`gaps`); the writer puts them back in
  order.
- **Names the JSON documents give** for hashes the schemas leave unnamed (each CRC32 checked):
  `NoAutoGameObjectCreationCustomPropertyIds` (`c3fa0951`), `UniqueDataProviderContainers` (`6ab6e607`),
  `UniquePropertyContainers` (`ca35751c`), `ColorPaletteEntryUniqueId` (`46a17a33`), `IsPreciseLineSpacingEnabled`
  (`b72f6622`), `IsPreciseLetterSpacingEnabled` (`fe536d30`), `UseGlyphIndexEnabled` (`18c37931`), `PhoenixInternalId`
  (`1c2c57ba`), `IsPositionSet` (`ee3f38b4`). The History layouts carry them (`phoenixhistory.NAMES`); the generated
  name list and schema files don't yet.
- **Editing**: an edited file is written through the codec (`uiengine.uidoc`), and new objects take these games'
  layouts (`phoenixedit.new_object` with the file's versions); `set_name` writes only the `NameCrc` of a widget, which
  has no name string here. The editor places these widgets through `uiengine.fields.anchor_fields` (the constraints as
  117's anchor point and modes; `KeepAspectRatio` taken as 117's "fit", inferred) and `fields.alignment_index`.
- **1800's earliest files** (first search): 406 of 1800's 6,870 files didn't decode; they use these same layout
  versions beside 44 of their own (and two types neither schema has). Without JSON documents to check against, the
  layouts were searched: for the object a file fails in, its field count less the records whose layout is known is
  the length of the unknown one. Field lists of that length near the known lists of the record (117's, 1800's, the
  History Editions': a field left out, one added or moved) are tried on every file that uses the version. A list is
  kept when it makes more of those files decode, and only if files re-encode byte for byte with it. Eight versions came out (`phoenixhistory.EARLY_1800`):
  `ContainerWidgetTemplate` `b3961ba1` (149 files: the History Editions' list, its widgets in the record itself, plus
  `c0f5e482`), `5fb03fc0` (12) and `6c4f1d33` (7), `CustomPropertyInstance` `97539330` (100: `AtomPropertyId` first),
  `DataBinderInstance` `cc837766` (68), three `LabelWidgetInstance` versions (`bbca9324` 33, `bfdeb53c` 28, `1f2a9b77`
  23). 273 more files re-encode byte for byte (6,737 of 6,870). The bytes prove the order and the type of every field,
  not its name where two fields of one type could change places: there the known list's order is kept (the
  `ContainerWidgetTemplate` versions are named so that the element tree finds their 965 widgets). **Left**: 133 files,
  in 36 further versions (`DataProviderContainer` `40d10bcc`, `ContainerWidgetInstance` `b052db6a`, `WidgetInstance`
  `6ae62230` and more) that no list within two changes of a known one reads. The search isn't part of the Toolbox.
  Counted again after that search: of the 133, 6 name only known versions (a known list is wrong for them, or something
  else fails), 5 one unknown version, 9 two, and the rest three to eleven. The versions most files need are
  `DataProviderContainer` `40d10bcc` (107 files), `CustomPropertyInstance` `bac7f775` (100), `WidgetInstance`
  `6ae62230` (75) and `ImageWidgetInstance` `c8baa739` (69).
- **Read from the bytes** (second search): 17 more versions, **6,828 of 6,870 files re-encode byte for byte** (91 of the
  133). The search (not part of the Toolbox): every file is decoded up to the first record in a version the codec
  doesn't know; for the version most files stop at, its field count less the known records' is the number of its
  slots, and each slot is tried, cheapest first, with the record's fields known anywhere (117's, 1800's, the History
  Editions', in the order of one of those lists; a field out of order or a new one costs more) and with plain type
  codes: a slot one of the files holds must read cleanly there by its type code (a bool 0 or 1, an inline object
  starting with `02`, a string by its length ...), at that place in every file at once, and the record's next fields
  after it. A list is kept when every file that stops at the version gets past it, and in the codec only where files
  re-encode byte for byte with it (the installed test checks that each version has one). A version met inside another
  one's values (a widget inside a template) is searched on its own first. Found: `CustomPropertyInstance` `bac7f775`
  (the History Editions' list without the name string), `2cd46a09`; `WidgetInstance` `6ae62230`, `dd97177d`,
  `7d9990ae` (the History Editions' anchor constraints, 26 or 27 fields); `ImageWidgetInstance` `c8baa739`,
  `70ca8370`; `DataProviderContainer` `40d10bcc` (`DataProviderPath` only); `ContainerWidgetInstance` `b052db6a`,
  `7192b9fa` (with the History Editions' `DynamicProperties` after the counted fields, and a bool after
  `CurrentEnumValue` neither schema has: `bool-after-enum-value`, a name of the codec's); `LabelWidgetInstance` `1f12cab7`, `26f6ca55`;
  `DataBinderInstance` `e5c6078f`; `PropertyContainer` `efda3700`; `EffectInstance` `bc068c4f` (a list of objects
  after `EffectTemplate`: `effect-objects`, a name of the codec's); `AnimationInstance` `ea58b44a`; `TrackInstance` `be72077e`. The
  names of fields of one type that could change places follow the known lists, as before.
  **The last 42** (third search): **all 6,870 files re-encode byte for byte.** The two oldest templates,
  `ContainerWidgetTemplate` `a5fed3f8` (19 files) and `8d93c357` (8), were read from the widgets they hold: each
  version found only inside them was searched on the objects that use it (every inline frame of a type whose chain
  holds the record, found by scanning the files), as edits of the record's known lists, cheapest first, then proven
  by the whole files. `WidgetInstance` `41121748` is the History Editions' anchor list; `0eea741c` the same without
  `EnumEntry` and `IsStatic` (that editor had no enums yet: its template has no `Enum`, its container instance
  `03ddc48a` no `CurrentEnumValue`); `ContainerWidgetInstance` `a71b2f9b` and `03ddc48a` end in a list of u32 (empty,
  or one type hash: `game-object-types`, a name of the codec's; the shape prefix counts it as such a list) and the
  `DynamicProperties` after the counted fields; `DataBinderInstance` `5d538e84` is 1800's own list, `d4459e0e` the
  first four of it; `ComponentInstance` `cfe24fa7` and `EffectInstance` `fc1fe73a` as the earliest ones. The others:
  `VideoWidgetInstance` `ec142015` (3 files) holds twelve embedded objects between `e9fe6e00` and
  `DynamicVideoSizing` (five of type `406089a4`, seven of `fa6f25a3`, types neither schema has, one absent field
  each: `embedded-1` ... `embedded-12`, a name of the codec's); `EffectTemplate` `d73e2a72` sits under `GameObjectTemplate` as
  `be927a99` does and stores `IsBatchable`; `LabelWidgetInstance` `f833d51a` (1 file) is `bbca9324` without its last
  two; the `FlipWhenRTL` of `bbca9324` and `1f12cab7` is a byte, not a bool (three files store 2), and `bfdeb53c`'s
  fifth field is `LoadableAssetGroup` (one file sets the reference; the others' `00` read as `AllowResize`). The font
  versions `055cf849` and `12ebe5dd` (`LocalizedFontAsset`, `LanguageFontException`) store `FallbackFontGroup`, not
  `df84b302`, as 1800's schema has them (four files set it). Three of the 13 files of 117's oldest template
  `ce132fa8` store 13 of its fields where the others store 14: their editor kept the version, so the list is chosen by
  the count the object stores (`phoenixhistory.COUNTED`; there it is 1800's schema list). Where fields of one size
  could change places, the names follow the known lists, as before.

## Open

- **Names**: 6 types and 25 field hashes stay hashes: the name string every object carries (`c7501213`, stored in
  every object), the converter's input/output counts
  (`570c3823`, `3f22df21`), three 3.0 converters (1c36f9d9, 54c1710a, bc24ca1c), the widget type override records
  of 117 (`71e62ea4` = a WidgetType reference with OverriddenComponents, its list `cac44ed4` in the asset `6bf4061d`,
  which scenes reference as `b1b11020`), the font fallback settings (`defdfd29`, `5962aa9a`) and single flags and
  values (`0d2df3ef`, `53ea90f4`, `c0f5e482`, `c3fa0951`, `ee3f38b4`, `1c2c57ba`, `46a17a33`, `c5388847`,
  `dd9db274`, `df84b302`, `8c00a6d0`, `c386e5b8`, `42a87aa1`, `e9fe6e00`, `a88cf90a`, and the GraffitiFontAsset
  bools `6d51158d`, `b72f6622`, `fe536d30`, `18c37931`). A search of small word pools (37,000 to 162,000
  candidates each, 14.6 million `...ConverterInstance` compounds for the converters) gave nothing more; the two-word compounds (98 million) gave one match, which is chance.
- **Converters not run with test values**: the enum family (two of them agree with the values the running game showed, `EnumToEvent` not), the 3.0 additions and `OneTimeAssign`. The operator probe runs the 3.0 additions.
- **1800 files**: all 6,870 decode and re-encode (406 didn't before the earliest editors' layout
  versions were read, "The History Editions' files" above). Open there are only names: the fields the codec's lists name by
  their place (`game-object-types`, `effect-objects`, `embedded-1` ...) and the two types of the video's embedded
  objects (`406089a4`, `fa6f25a3`); where fields of one size could change places the order is the known lists'.
- **In the game**: a widget file with bindings written by the Toolbox hasn't run in the game yet.

See also: [The UI app: the interface files of every game](../apps/ui-editor.md), [Anno 117's glyph data files (Slug fonts)](slug-font-format.md), [Anno 117 Lua interface](lua-api.md).
