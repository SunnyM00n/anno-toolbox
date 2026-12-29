# The archive map `maindata/file_h.db` (Anno 117, read on update 3.0)

The game doesn't scan the archives of `maindata`. At start it reads `file_h.db`, which says which archive holds each
path. The order of the archives on disk plays no part. The game looks a path up case-insensitively (lower case, `\`
turned into `/`). The file is a [FileDB](filedb.md) document (version 3) with one root tag, `ArchiveMap`:

| Child | Content |
|---|---|
| `FileMap` | the entries, as pairs: an attribute (ID 0x8000, 8 bytes, the 64-bit FNV-1a hash of the path's UTF-16 characters, lower case) followed by an entry tag (ID 1) |
| `ArchiveFiles` | the archives, in index order: tag ID 1 holding an attribute 0x8000 with the archive path (UTF-16, `maindata/<name>.rda`) and one byte |
| `FileTree`, `LastArchiveFile`, `ResidentBuffers` | empty or a pointer to the browse-pattern archive; the Toolbox doesn't read them |

An entry tag holds these fields:

- `FileName` (UTF-16, no terminator);
- `ArchiveFileIndex` (u32, an index into `ArchiveFiles`; **if it is missing, the entry is in the first archive**);
- `Position`, `CompressedSize` and `UncompressedSize` (u64, absent for directories);
- `ModificationTime` (u64);
- on some entries, `Flags` (u32): **8 = deleted** (the path stays in the map, but the game has no such file) and 1 (341
  entries on the installed build, meaning not traced).

The installed 3.0 build has 452,477 entries and 42 archives. Two language packs, French and Chinese, aren't installed
here. 22,836 entries are flagged deleted. Two or more archives ship 32,044 paths. For 31,984 of them, the rule "the
later archive name wins" selects the map's archive. The other 60 (textures and interface pictures) are flagged deleted
by patch 300. The game has no such file, while the name rule would read an older patch's copy.

`sources.anno117.read_archive_map` returns path -> (archive name, flags). `Anno117Files` applies it over the name rule:

- The map's archive wins.
- A deleted path, or a path in an archive that isn't installed, isn't a file.
- A path the map doesn't list keeps the name rule's archive.

The read takes about 4 seconds on the installed build (148 MB).

## Writing

`formats.archivemapedit.edit_map` creates a new map from an existing one, with further archives listed:

- It reads and writes the whole document. The installed 117's map comes back byte for byte when nothing changes (checked
  on update 3.0.1 and on update 3.0.2).
- It adds an archive to the end of `ArchiveFiles` by its path, with the second byte 0 as in the game's own entries.
- Each member of the added archive takes the path's existing entry, or a new pair at the end of `FileMap`. The pairs are
  in no order.
- `Position`, `CompressedSize`, `UncompressedSize` and `ModificationTime` come from the archive. `Flags` is 1 for a
  compressed member and absent for a stored one.
- A stored resource file (`.a7t`, `.a7m`) also gets one pair per member, keyed `<path>|<member>`, with the member's
  absolute `Position` (the file's plus the member's in it): the game opens a template as `x.a7t|gamedata.data`, and
  its own map lists those pairs. A compressed resource file gets none.
- A path in a deleted block of an added archive leaves the map.

An archive's name is free, but an added archive must not share a name with one the map already lists. The game looks a
file up by its name in the data folder, so the added archive would hide the listed one. A prefix of your own
(`mybranch_graphics.rda`) rules this out, now and after an update.

The key is the 64-bit FNV-1a over the path's UTF-16 units, lower case. No one has seen yet whether the game reads a map
written this way.

The installed map of update 3.0.2 was read, written with `edit_map(data, [])` to a file outside the installation and
compared with the original. Both have 148,948,656 bytes and are the same. The written map reads as 454,144 entries, 22,958 of them
flagged deleted, and 44 archives. This covers the unchanged map only. The tests on made-up data cover adding archives.

See also: [RDA archives (the format `rda.py` reads and writes)](rda-format.md), [File formats](README.md).
