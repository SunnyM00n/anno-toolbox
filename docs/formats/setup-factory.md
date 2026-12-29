# Setup Factory 8 and 9 installers

A Setup Factory installer is one Windows program that carries the files it installs. The Toolbox lists and unpacks those
files without running the program, so it can read a community mod for Anno 2070 that is shipped as such an installer.

The layout below comes from two public sources, checked against one real installer:

- The open-source Setup Factory unpacker of the binary refinery (`refinery/units/formats/archive/xtsf.py`,
  [binref.github.io](https://binref.github.io/units/formats/archive/xtsf.html)), which handles Setup Factory 6 to 10.
- The `sfextract` project (Python, MIT licence, Setup Factory 7 to 9) and its forerunner SFUnpacker, read for the
  overall structure only.

The real installer is the A.R.R.C. setup v2.11 (Setup Factory 9.1, 456,357,726 bytes, 4,665 files).
Every file's CRC-32 and size matched, and the last file ends exactly at the end of the program.
Nothing was run: the reader only reads bytes, and no third-party tool was used.

## Overall layout

| Part | What |
|---|---|
| Program | A normal Windows program (`MZ`, `PE`), the setup's run-time. Its manifest names `Setup Factory 9 Run-time` and the version (`assemblyIdentity version="9.1.0.0"`). |
| Signature | Right after the program's last section (the largest `PointerToRawData + SizeOfRawData`): 16 bytes `E0 E0 E1 E1 E2 E2 ... E7 E7`. Setup Factory 7 uses the 8 bytes `E0 ... E7`, version 6 the 7 bytes `E0 ... E6`; the reader handles only the 16-byte form. |
| Setup files | The setup's own files (below), each followed by its packed bytes. |
| Payload | The packed bytes of the files the setup installs, one after another in the order of the file list, with no gap and no header. |

All numbers are little endian.

## Setup files

After the signature come 10 bytes of unknown meaning (zero in the real installer), then:

| Field | Size | What |
|---|---|---|
| program size | 8 | the size of the setup program `irsetup.exe` that follows, stored as it is |
| program | n | `irsetup.exe`. Its first 2,000 bytes are XOR-ed with a 2-byte key (the refinery's note). The reader keeps only its place. |
| count | 4 | the number of setup file records. A value above 1,000 isn't a count: it is the low half of an 8-byte size of the script engine (Lua 5.1's library), stored after it. The reader then reads the 8-byte size, skips the script engine and reads the real count. This is the open-source readers' rule, and the real installer has it (325,960 bytes). |
| records | | one per setup file: the name (264 bytes, NUL-padded), the packed size (8), the CRC-32 of the unpacked bytes (4), 4 unknown bytes, then the packed bytes |

The real installer carries `irsetup.dat` (the setup script and file list), two pictures and the icon.
The compression of each record is told by its first bytes (§Compression).
A record states no unpacked size.

## Compression

| First bytes | Method | Read here |
|---|---|---|
| `5D 00` | LZMA in the `.lzma` "alone" form: a properties byte (`5D`: lc 3, lp 0, pb 2), a 4-byte dictionary size and an 8-byte unpacked size, then the stream | yes, with Python's `lzma` (`FORMAT_ALONE`) |
| `00 06` | PKWARE DCL implode (Setup Factory 7 and older) | no: the reader raises |
| `18` | LZMA2 with a 9-byte header | no: the reader raises |

Setup Factory 8 and 9 use LZMA. Every one of the 4,665 files of the real installer and all four setup files are LZMA.
A file of the list whose compressed flag is 0 is stored as it is.

## File list

`irsetup.dat`, unpacked, is a serialised MFC archive. Its file list is a `CObArray` of `CSetupFileData` objects:

- 8 bytes before the class name: the entry count (2 bytes).
- Then the MFC new-class tag `FF FF` (2), the schema number (2), the name length (2) and the name `CSetupFileData`.
- Then 5 bytes and the entries, one after another.

A count of `FFFF` would mean a 32-bit count follows and moves the header. The reader refuses that case (65,535 files
or more).

Strings are MFC `CString`s:

- A length byte comes first.
- `FF` widens the length to the next 2 bytes, and a 2-byte `FFFF` widens it to the next 4.
- A 2-byte `FFFE` marks UTF-16 text, whose length in characters follows by the same rule.
- Narrow text is the Windows code page (`cp1252`).
- The readers cut a string at its first NUL.

One entry, in order:

| Field | What |
|---|---|
| 6 strings | the source path on the author's machine, the file name, the source folder, the extension, a kind (`Archive`), an empty one |
| 2 bytes | unknown |
| 8 | the unpacked size |
| 1 + 4 + 8 + 16 + 8 + 25 bytes | attributes, file times and flags (not read) |
| string | the destination folder, with the setup's variables (`%AppFolder%\\data\\graphics\\...`; the backslashes are doubled as in a Lua string) |
| 10 bytes, 11 from 9.3 | unknown |
| 5 strings, 1 byte, 1 string, 8 bytes, 1 string, 3 bytes | not read |
| 1 byte | the compressed flag |
| 2 + 10 bytes | not read |
| 2 bytes `n`, then `2n` bytes | not read; from Setup Factory 10 a second such pair follows |
| 1 string, 2 bytes, 2 strings | not read (`All`, `None` in the real installer) |
| 2 bytes `n`, then `n` strings | the install packages the file belongs to (empty for a file that is always installed) |
| 1 string | not read |
| 8 | the packed size |
| 4 | the CRC-32 of the unpacked bytes |
| 8 bytes | not read |

The file's packed bytes are the next ones of the payload.
The first file's bytes start right after the last setup file's bytes.
Its compression is that of `irsetup.dat` when the flag is set.

## Version

The reader takes the major and minor version from the program's manifest: the `version` of `assemblyIdentity` when
the program names `Setup Factory`. A program with no such manifest counts as 8.0, as in the refinery. Only the two
version gates of the file list depend on it.

## The reader

- `setupfactory.read(path)` lists an installer: `SInstaller` with the version, the setup files and the install files
  (`SInstallFile`: the packed file, the source path, the destination folder, the packages; `install_path` joins them
  with `/`).
- `setupfactory.extract(handle, entry)` unpacks one file and checks its size and CRC-32.
- Every damaged form raises `CSetupFactoryError`: no program header, no signature, a file cut short, an unknown
  compression, no file list, a payload that ends past the file, a size or CRC that does not match.
