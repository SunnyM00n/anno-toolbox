# Exporting game files

Any file of an installed game can be exported.
It is always exported **as stored** (the bytes the game holds, under the same path).
Where one exists, it is also exported in a **made form** that other tools read.

The viewer's **File > Export** works on the open file, the file browser's selection, a folder or a filter.
The other apps reach the same export for what they show (an asset's icon, a model, a UI file's pictures, an island's
maps).
The code is the `exporting` package, with no window in it.

```python
from pathlib import Path
from annotoolbox.exporting import run

source = run.CFolderSource(Path("unpacked/game"))          # or a game tree opened by the suite
entries = run.export_many(source, ["data/ui/a.dds", "data/graphics/house.rdm"], {"png", "glb"}, Path("out"))
```

`export_path` exports one file.
`export_many` exports a list and writes the index.
A file that cannot be exported is an entry with status `failed` and the reason.
The stored file is still written, and the batch goes on.
Files that exist are left alone unless `Options.force` is set (the entry says so).

**Safety of the output folder.** Every file is written by name below the output folder:

- A name that would land outside it is not written, and the entry is `failed` with the name.
  Such a name has `..` or a drive prefix.
  An island archive member or a config's mesh reference may carry one.
- A write error is the entry's failure, not the batch's.
  Examples are a directory in the way and a name Windows refuses.
  The index is written even when a run stops part way.
- A file is written whole or not at all.
- Two sources that make one output name in a batch do not overwrite each other.
  For example, `a.tga` and `a.png` both give `a.png`, and `x.xml` and `x.ifo` both give `x.json`.
  The later one is `failed`, naming the source that made the name first.
- In a bank export, two media or two events of one name get their id added to the name.
- Device names (`CON`, `NUL`) get a leading underscore.

A model config exports the meshes its `MODEL` and `CLOTH` parts name as the game loads them.
A 117 config names the source `.fbx`, and the game ships the `.rdm`; a 1404 config names `.gr2` files.

## A config's parts in one glTF

`assembly.assemble(source, placed, target, options)` writes several meshes as one glTF, each at its place.
The object builder's **File > Export > As a 3D model** uses it ([`../apps/object-builder.md`](../apps/object-builder.md), "Export").

- A `SPlaced` is a part's name, the game path of its `.rdm` or `.gr2`, its 4x4 placement and the textures that replace
  the ones the mesh file names (material number and game path).
- Every mesh goes through the RDM toolchain ([`rdm-gltf.md`](rdm-gltf.md)), so a mesh is exact as for a single file.
- The file node of a mesh file carries the placement as its node matrix.
  The placement is turned with the axes option: with `gltf`, which mirrors the games' left-handed space on x, a
  placement `M` becomes `S M S` (`S` the mirror), so a vertex lands where the game puts it.
- With one mesh file there is no file node, and each of its mesh and joint roots carries the matrix.
- A mesh placed twice is two copies in the file.
- A texture is bound to the materials of its own mesh file.
  Two files that name a material alike keep their own pictures.
- A mesh that cannot be read, is not in the files or is refused by the toolchain is left out with a note naming it.
  The rest is written.
  With no mesh left the result has the status `failed` and no files.

Joints a part hangs on, animations and everything that is not a mesh (particles, lights, decals, areas) are not carried.
The caller lists them in its report.

## What each kind exports

The keys are the same for every kind, so one choice applies to a whole selection.
Each file takes the keys its kind knows, and a key a kind does not know is ignored.

| Kind (suffixes) | Forms | Notes |
|---|---|---|
| Texture (`.dds`) | `png`, `png16`, `exr`, `hdr` | BC1 to BC7, BC6H, the plain and float layouts, cubes and arrays (numpy). A float texture's 8-bit PNG is sRGB at `exposure` stops. The 16-bit PNG holds the linear values clipped to 0..1. `exr` keeps half or float values. `hdr` is Radiance RGBE. Level 0 by default, `all_mips` writes every level (`_mipN`), cube faces and array slices are `_faceN` / `_sliceN` (`all_faces`, `all_slices`). With both `exr` and `hdr` asked, `hdr_form` picks one. A volume texture is exported as stored only. |
| Picture (`.png .tga .jpg .bmp .gif`) | `png` | A PNG is already one. TGA is read here (no library). JPEG, GIF and BMP need Pillow. |
| Movie (`.bik .bk2 .webm .mp4 ...`) | `mp4`, `webm` | Through ffmpeg. ffmpeg reads Bink 1 (`.bik`) but not Bink 2 (`.bk2`). A `.bk2` is decoded by a game's `bink2w64.dll` (the opened game's install, or `ANNO_BINK_DLLS`; a folder of loose files is never searched for one), and ffmpeg only encodes it. Without that DLL the note names RAD Video Tools, with which a plain video has to be made first. |
| Sound (`.wem .wav .mp3 .ogg`) | `wav`, `ogg` | A PCM or Wwise ADPCM `.wem` becomes a WAV with no tool. Wwise Vorbis becomes Ogg Vorbis with the codebook file of the ww2ogg tool. Its WAV, any Ogg made from PCM, and `.mp3` / `.ogg` into WAV need ffmpeg as well. |
| Sound bank (`.bnk`) | `wav`, `ogg`, `json` | Every embedded sound (and the streamed `.wem` files beside the bank) goes under `<bank>/media/`, named from the bank's info file, with the `.wem` as stored. Each event's sounds go under `<bank>/events/<event>/` where the bank's containers are read exactly (the note counts the events that were walked by a guess). `json` is the listing: objects by kind, sounds, events with their media, music tracks. |
| Model (`.rdm .gr2 .cfg`) | `glb`, `gltf`, `rdm` | An `.rdm` goes through the RDM toolchain ([`rdm-gltf.md`](rdm-gltf.md)): nothing added, nothing lost. A Granny `.gr2` goes the same way once it is RDM records. A config gives every `.rdm` (and 1404's `.gr2`) it names as a glTF of its own. The `rdm` form is for a Granny `.gr2` only. Details are in "Model options" below. |
| Data (`.xml .ifo .fc .ctt ...`) | `json`, `csv` | FileDB documents as JSON: structure and small values, a binary attribute as its size and first bytes (a reading aid, not a byte-exact dump). XML as JSON (tag, attributes, text, children). `csv` is the file's biggest table of repeated elements. An `Asset` row starts with its GUID, template and name, and the other columns are the element's leaf paths. Text, Lua, JSON and CSV files have no made form. |
| Language text (`.txt` under `loca/`) | `csv` | `guid,text` rows. `Options.language` skips the files of other languages in a batch. |
| UI file (`.ui`, Phoenix) | `json` | The decoded object tree: type names, GUIDs, the fields as the reader decodes them (binary values by size and first bytes). |
| Effect (`.rdp`, `.efc`) | `json` | A baked particle file as its header, materials and, per particle, its frames and first and last keys (quantised values as stored). `.efc` is text: as stored. |
| Island (`.isd`, `.a7m`, `.a7t`) | `json`, `csv`, `png16`, `exr` | Anno 2070 `.isd` gives `_objects.csv`, the JSON, `_height.png` and `_height.exr`. Anno 117 (and 1800) `.a7m` archives give `<name>/members.json`, each FileDB member as JSON, the height map and the object list. Details are in "Island options" below. |
| Font, anything else | none | As stored. |

### Model options

- `axes`, `strict`, `lods` (the `_lodN` files beside it), `with_textures` (PNG copies of the materials' DDS textures
  that the files hold) and `anims_folder` (the animation files of a folder that move the mesh) apply to an `.rdm`.
- A Granny `.gr2` has every mesh, skin, skeleton and animation (every track group: one per model it moves) and the
  `.gr2` animations of `anims_folder` (1701 divided by 32: [`rdm-gltf.md`](rdm-gltf.md), "Granny models").
- A 1404 config names `.gr2` files: each one with a mesh is a glTF of its own, with the config's animation files that
  move it.
- A config's parts, joints and sequences are not in the glTF of a single mesh.
  The object builder's export places a config's parts in one glTF (below).
- The `rdm` form (".gr2 to .rdm") writes the mesh file and an animation file for each clip.
  It is written for the game `rdm_target` names (`anno2070`, `anno2205`, `anno1800`, `anno117`).
  The `anims_folder` clips are included, with no glTF between ([`rdm-gltf.md`](rdm-gltf.md), "Granny to RDM").

### Island options

- Anno 2070 `.isd`: `_objects.csv` and the JSON (size, sea level, objects).
  `_height.png` is 16 bit, scaled between the lowest and highest corner (the note gives both).
  `_height.exr` holds the heights themselves.
- Anno 117 (and 1800) `.a7m` archives: `<name>/members.json` and each FileDB member as JSON.
- The island's own `<name>_height.png` / `<name>_height.exr` hold the coarse height map of `rd3d.data`.
  It has `2 * size + 1` samples across, in world units, rows by z.
- `<name>_objects.csv` / `<name>_objects.json` hold the group, GUID, variation, world position, rotation as a
  quaternion, scale and the object's own config.
- They are read from the archive alone (`formats/a7mread`).
- The stored height map is the render map.
  The game's own gameplay heights in `gamedata.data` are not exported.

## Options

`Options` (`exporting.run`) has these fields:

- `png_depth` (8 or 16: 16 writes the PNG as the 16-bit form),
- `all_mips`, `all_faces`, `all_slices`,
- `hdr_form` (`exr` or `hdr`),
- `exposure` (stops, for the 8-bit PNG of a float texture),
- `axes` (`gltf` mirrors on x, `anno` keeps the stored values),
- `strict`, `lods`, `with_textures`, `anims_folder`,
- `rdm_target` (the game of a `.gr2`'s `rdm` form),
- `language` and `force`.

## Optional tools

The tools are optional and never shipped.
The stored file is always exported.
A form that needs a missing tool is not made.
The entry's status is then `tool-missing`.
Its note says which tool it is and where it goes (the tools folder, the path, or the variable `ANNO_FFMPEG` /
`ANNO_WW_CODEBOOKS`).
`run.missing_tools(forms)` returns the message before a run.

| Tool | Needed for |
|---|---|
| ffmpeg | `mp4`, `webm`; sound forms that are not already the form (Ogg from PCM, WAV from Ogg or MP3, WAV of Wwise Vorbis) |
| the ww2ogg codebook file (`packed_codebooks_aoTuV_603.bin`) | Ogg and WAV of Wwise Vorbis sounds |
| a game's `bink2w64.dll` | Bink 2 movies (decoded from the user's own install, never copied) |
| RAD Video Tools | Bink 2 movies when no such DLL is found: a plain video is made with it first (not driven by the export) |
| numpy | textures (every decoded form), PNG copies of model textures |
| Pillow | JPEG, GIF and BMP pictures as PNG |

## The index

Every `export_many` writes `index.json` and `index.csv` into the output folder.
They hold, per source file:

- its path,
- its kind,
- the archive it was read from,
- its size,
- the files written (relative to the folder),
- the status (`written`, `skipped`, `failed`, `tool-missing`), and
- the notes (what was decoded, scaled or left out).

A game file that is itself called `index.json` or `index.csv` at the output root is kept.
The index is then written as `export-index.json` and `export-index.csv`.

## Open items

| Item | Estimate |
|---|---|
| OBJ as a second model form (only if asked; glTF stays the default) | 2 hours |
| The viewer's and the batch export's config form as one assembled glTF (the object builder has it: `assembly`), and the joints a part hangs on in it | 1 day |
| Bink 2 when no tool reads it: the note names RAD Video Tools; a driven run of it is not part of the export | open |

The assembled glTF is tested on synthetic meshes (`tests/exporting/test_assembly.py`): the nodes and their matrices,
the textures kept apart, the meshes left out with a note.
It is not yet opened in Blender.

Checked (`tests/exporting/test_export_tools.py`, `tests/exporting/test_export_data.py`):

- with the real ffmpeg: a WAV to Ogg Vorbis and back, an Ogg to WAV, and a movie made by ffmpeg to MP4 and WebM;
- on an install: a real Wwise Vorbis sound (117, the codebook file) to Ogg and WAV, and a real Bink 1 movie (2070)
  to MP4 (`ANNO117_DIR`, `ANNO2070_DIR`, read only).

Each test skips without its tool or install.
A Granny file is tested from the synthetic writer of `tests/editor/test_granny.py` (plain and Oodle-compressed).
A damaged Granny file is a failed entry.
The island forms are tested on a synthetic archive.

Next: [RDM and glTF: the mapping, the rule, the choice of format](rdm-gltf.md). See also: [References: which files nothing names](references.md), [The Converter app](../apps/converter-app.md).
