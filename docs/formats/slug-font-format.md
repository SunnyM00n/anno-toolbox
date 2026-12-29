# Anno 117's glyph data files (Slug fonts)

This page describes the glyph data that 117's user interface draws its text from.
It is read from three sources: the shipped files of update 3.0.1 (the 14 font data assets of `data/ui/studio/generated`),
the game's text shader `data/shaders/include/functions_slug.fxh`, and the public user manual of the Slug Library
(version 6.5), whose file format the data is.
The game names the library itself: its assets are `SlugFontAsset` and `SlugTextStyleAsset`, and its credits carry the library's logo.
`formats/slugread.py` reads the format and `slugwrite.py` writes it from a TrueType font (`ttfread.py`).

## Where it sits

A localised font (`PHXLF`) names a font (`PHXFT`, `SlugFontAsset`) and a font data asset (`PHXFD`, `FontDescriptorAsset`, type `5fa8c936`).
The font data asset has two fields: `AssetType` (15) and one unnamed field (`dd9db274`) that holds the glyph data as a byte string.
The string is stored as a LEB128 length and the bytes; the Phoenix codec reads and writes it as it reads any field (all 14 files round-trip byte for byte).
The bytes are one `.slug` file.

Ten of the 14 assets hold a `.slug` file.
They are AlbertusNova (643 glyphs), LisboaSans (604), the hieroglyphs (49), four Asian faces (DFP King Gothic JP1, DFPYuanW5-A, Noto Sans KR and Noto Sans TC, 6,365 to 22,907) and three subsets: Meta Serif with 6 and 35 glyphs and Salford Sans with 7.
The other four hold a different blob with the tag `GFOF`, which the Toolbox doesn't read.

## The file

Every number is little-endian.
An offset in the file header counts from the file's first byte.
The file's sections start on 64-byte boundaries.

| Offset | Size | Field | Shipped value |
|---|---|---|---|
| 0x00 | 4 | signature, the bytes `guls` (the code `'slug'`) | |
| 0x04 | 4 | version of the library that wrote the file | 0x720 (AlbertusNova, LisboaSans, the hieroglyphs), 0x700 (the Meta subsets) |
| 0x08 | 4 | resource type, 0 for a font | 0 |
| 0x0C | 4 | resource count | 1 |
| 0x10 | 16 | zero | |
| 0x20 | 4 | curve texture format, `'HLF4'` (four 16-bit floats a texel) | |
| 0x24 | 8 | curve texture width and height in texels | 4096 x 1 to 3 |
| 0x2C | 4 | curve compression, 0 for none | 0 |
| 0x30 | 4 | compressed size, 0 when not compressed | 0 |
| 0x34 | 4 | offset of the curve texture | |
| 0x38 | 4 | band texture format, `'16U2'` (two 16-bit integers a texel) | |
| 0x3C | 8 | band texture width and height | 4096 x 1 to 28 |
| 0x44 | 12 | compression, compressed size, offset of the band texture | 0, 0, the offset |
| 0x50 | 0x70 | the font header | |

No shipped file is compressed.
The curve texture is width x height x 8 bytes, the band texture width x height x 4, and the band texture ends the file.

### The font header

Every offset in the font header counts from the font header's first byte (file offset 0x50).
The header is 28 words; the table gives the ones a shipped file sets.

| Word | Field | Note |
|---|---|---|
| 0 | key count | 11 for most files, 14 for the hieroglyphs |
| 1 | key table offset | 0x70: the table follows the header |
| 2 | page count | one page per 256 code points, up to the highest code point |
| 3 | page index offset | `page count` signed 16-bit entries: the page's number in the glyph index, or -1 for a page without glyphs |
| 4 | glyph index offset | 256 signed 32-bit glyph numbers for each page that has glyphs; 0, the missing glyph, for a code point the font lacks |
| 5 | glyph count | the unique glyphs |
| 6 | glyph data offset | the glyph records, 128 bytes each |
| 7 | second glyph data offset | 0 in every shipped file |
| 8 to 13 | further tables | 0, except word 8 in AlbertusNova and words 12 and 13 in Noto Sans KR |
| 14 | kerning table offset | 0 in the hieroglyphs and in two of the three subsets |
| 15 | vertical kerning | 0 |
| 16 | ligature table offset (below); the glyph's word 27 points into it | set in AlbertusNova and LisboaSans |
| 17 | substitution table offset: a glyph's other forms by feature (below) | |
| 18 | alternate table offset | |
| 19 | caret table offset | |

The subset of Meta Serif with 6 glyphs sets only words 0 to 6.
It is the shipped proof that a font without kerning, sequences or alternates is complete.

### The key table

`key count` entries of 8 bytes: a four-character code as a 32-bit number (the bytes of `MTRC` are `CRTM`) and an offset that counts from the entry's own first byte.
The data of each key follows the table in the entries' order, each padded to 4 bytes.

| Key | Data | Source in the font file |
|---|---|---|
| `MTRC` | ascent, descent, line gap (floats, em) | `hhea` |
| `TYPO` | ascent, descent, line gap | `OS/2` typo metrics |
| `HITE` | cap height, x height | `OS/2`; without them the top of `H` and of `x` |
| `AXIS` | math axis height | the hieroglyphs only |
| `BBOX` | the union of the glyph boxes (x and y minimum, x and y maximum), then the same for combining marks (zero) | `glyf` |
| `SUBS`, `SUPS` | scale x, y and offset x, y of a subscript and a superscript | `OS/2` |
| `CLAS`, `SLNT` | weight and width class, the slant angle | the hieroglyphs only |
| `NAME`, `SNAM` | the family and the style name, UTF-8 with a terminating zero | `name` (IDs 1 and 2) |
| `UNDR`, `STRK` | thickness, bottom edge, then the decoration's place in the band texture (two 16-bit numbers) | `post` underline, `OS/2` strikeout |
| `POLY` | the most vertices of a glyph's bounding polygon (4), the interior edge factor (1.0) | |

### The glyph record

128 bytes; the fields that aren't listed are zero in every glyph the writer makes.

| Offset | Field |
|---|---|
| 0 | bounding box: x minimum, y minimum, x maximum, y maximum (floats, em) |
| 16 | the glyph's place in the band texture: x, y (16-bit) |
| 20 | the vertical and the horizontal band count (16-bit); zero for a glyph without curves |
| 24 | band scale x, y: the band count over the box's width and height |
| 32 | contour curve count (16-bit, 0), polygon code (16-bit) |
| 40 | the bounding polygon's vertices (when the polygon code isn't 0) |
| 72 | advance width (em) |
| 80 | the box's top (em) |
| 100 | kerning: the count in the high 12 bits, the offset into the kerning table in the low 20 |
| 108 | ligatures that start with the glyph: the record count in the high 12 bits, the first record's word in the ligature table in the low 20 |
| 112 | substitutions: the count in the high 12 bits, the first entry in the substitution table in the low 20 |
| 116 | alternates, the count in the high 8 bits |

The manual says that a polygon code of 0 draws the glyph over its bounding box.
Every shipped glyph with curves carries a polygon.

### The kerning table

Font header word 14 points at the kerning table: 8-byte entries of a glyph number (32-bit) and a distance in em
(float).
A glyph's word at offset 100 selects its entries: the count is in the high 12 bits, and the low 20 bits are the
index of the first entry.
Each entry is a pair that **ends** in that glyph: the entry's glyph is the one before it, and the distance is added
between the two (negative: closer).
In LisboaSans, `A` holds `F` -0.07 and `P` -0.05, and `.` holds `F` and `P` -0.15 and `T` -0.13.
AlbertusNova's `A` has 236 entries and LisboaSans' 34.
With these pairs a text measures as the font file through Qt measures it (within Qt's rounding to whole pixels),
and as the game's text probe reports it (`slugread.kerning`).

Read from LisboaSans and AlbertusNova (update 3.0.1).

### The ligature table

Font header word 16 points at the ligature table, a run of records of 32-bit words.
A glyph's word at offset 108 selects the records of the ligatures that start with it, longest first.

| Word | Field |
|---|---|
| 0 | the record's length in words (high 16 bits) and its feature (low 16): 2 for a standard ligature, 8 for a discretionary one |
| 1 | the number of glyphs that follow the first one (low 16 bits); the high 16 bits are 0x0100 in every record |
| 2 on | those glyphs, then a zero word, then the ligature's glyph |

A record is therefore 4 words longer than its number of following glyphs.
LisboaSans has 43 records: standard ones for `Th`, `ff`, `fi`, `fj`, `fl`, `ffi`, `ffj`, `ffk` and `ffl`, and
discretionary ones such as `fb`, `fh`, `ft` and `ffb`.
The game joins the standard ligatures when a text style has `StandardLigatures` on (every shipped one has): with
them, 29 of 29 labels with `ff`, 80 of 80 with `fi`, 12 of 12 with `fl` and 21 of 21 with `Th` measure as the game
reports them, within 0.05 reference pixels.
Without them, 1 of the 29 and 66 of the 80 did.
The meaning of the feature values is inferred from these counts.

### The substitution table

Font header word 17 points at the substitution table: 8-byte entries of a feature code (32-bit) and a glyph number
(32-bit).
A glyph's word at offset 112 selects its entries.
Each entry names the glyph's form under one feature.

| Feature code | Form | Known from |
|---|---|---|
| 0x00040000 | the tabular figure | 124 of 124 labels with figures and a text style of `NumbersStyle` 3 (`TabularLining`) measure so; 10 without it |
| others (0x00000004, 0x00000008, 0x00000080, 0x00020000, 0x00200000, 0x00400000, 0x01000200 to 0x03000200) | not known | no label uses them |

The figures of LisboaSans have ten entries each.
Entry 0x01000200 of a figure names the figure itself.

Read from LisboaSans (update 3.0.1); the counts are the shown labels of the game's 5,181 interface snapshots.

## The textures

Both textures are 4096 texels wide, as the shader assumes (`kLogBandTextureWidth 12`).
Coordinates are in em, y upwards, the glyph's origin at the baseline.

**The curve texture** holds quadratic Bézier curves, two points a texel.
A curve at texel (x, y) has its first point and its control point in that texel and its end point in the first two values of the texel (x + 1, y).
The shipped files store each contour as a chain: the end point of one curve is the first point of the next, so a contour of n curves takes n + 1 texels in one row, and the last texel holds the contour's start point and two zeros.
A straight segment has its control point on its end point.

**The band texture** holds, for each glyph, at its place:

1. One texel per horizontal band, bottom to top, then one per vertical band, left to right.
   A texel holds the band's curve count and the offset of its curve list.
   The offset counts in texels from the glyph's place, along the rows: the list may wrap into the next row, but the band texels of one glyph stay in one row.
2. The curve lists: one texel per curve, the curve's x and y in the curve texture.

A curve is in a horizontal band when its y range meets the band's, and in a vertical band when its x range meets it.
A horizontal straight segment is in no horizontal band, and a vertical one in no vertical band.
A horizontal band's list is sorted by the curves' largest x, the largest first.
A vertical band's list is sorted by the curves' largest y, the largest first.
The shader stops reading a list at the first curve that lies wholly half a pixel or more behind the pixel.
Bands with equal lists share one list.

The underline and the strikethrough are drawn like a glyph: a rectangle from x 0 to 1 between the decoration's bottom edge and its top, one band each way, at the place its key names.
The shipped files put them first, at band texels 0 and 6 and curve texels 0 and 5.

## What the writer makes

`slugwrite.write(font)` writes version 0x720 and the 11 keys of LisboaSans.
It writes no kerning, sequences, alternates or carets.
Every glyph gets the polygon code 0, so it is drawn over its bounding box.
It chooses the band counts per glyph, up to 16 each way, for the fewest curves in the fullest band, with a band costing a quarter of a curve (an `[I]` rule: the library's own choice isn't documented).
It puts a curve within 1/4096 em of a band into that band, to allow for the rounding of the 16-bit floats (`[I]`).

`slugread` reads every field above and evaluates a glyph's coverage at a point as the shader does (`coverage`), which the tests use to check that a written glyph covers its outline.
It reads the kerning pairs of a glyph (`kerning`), and with `textures=False` it leaves the textures unread for a measure.

Still open:

- whether the game draws a glyph with polygon code 0 (the manual says so; no shipped glyph has one);
- what the written fonts lose without a kerning table (it is read, not written);
- the meaning of font header word 8 and of the table of word 16; and
- the `GFOF` blob of the other four font data assets.

Read from the files and the shader (update 3.0.1); not seen in the game yet.

See also: [Anno 117 UI files (Phoenix, `data/ui/studio/generated`)](phoenix-scene-format.md), [The UI app: the interface files of every game](../apps/ui-editor.md).
