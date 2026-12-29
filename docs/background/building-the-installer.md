# Building the Windows installer

This page shows how to build the installer, the Linux packages and the release files from a source checkout. For what the
installer does for a user, read [the installer's guide](../start/installer.md).

## Build it

The build needs these:

- A Python environment of its own with the `gui` extra, PyInstaller, the `velopack` module and nanobind
  (`pip install -e ".[gui]" pyinstaller==6.22.3 velopack==1.2.161 nanobind==2.9.2`).
- For the game look's module: Visual Studio's C++ build tools (2022 or later, with CMake and Ninja) and git.
  `build_app.py` runs `scripts/build_native.py` when the module is missing or older than `native/d3d12/`. Pass
  `--no-native` to build a program without it.
- texconv in `tools/`, and the Vorbis codebook file `packed_codebooks_aoTuV_603.bin` there too. The build stops without
  it, and it writes the notice text itself.
- **vpk**, the installer's packer. It is a .NET tool you install per user, with no administrator rights
  (`dotnet tool install vpk --version 1.2.161 --tool-path tools/vpk`).
  **Its version must match the version of the `velopack` module**, so both are pinned exactly.

```bash
python scripts/build_app.py --edition public --smoke --pack    # the public edition
python scripts/build_app.py --skip-bundle --pack                # only the packing again, from the folder of the last build
python scripts/build_app.py --pack --delta-from https://github.com/<owner>/<repo>       # with deltas from the last release
python scripts/build_app.py --pack --sign 'signtool sign /fd SHA256 /a {file}'          # signed
```

The result is in `out/installer/public/`:

- `AnnoToolbox/` (the program folder),
- `AnnoToolbox-win-Setup.exe`,
- `AnnoToolbox-<version>-full.nupkg` (and `-delta.nupkg` when an earlier release was there),
- the feed's index files (`releases.win.json`, `RELEASES`, `assets.win.json`), and
- `upload-list.txt`. It lists what a release attaches of these files, and isn't attached itself.

The build runs these steps:

1. It writes the PyInstaller spec: one analysis, two exes and one folder. After the build it renames the console exe to
   `AnnoToolbox.com`.
2. It puts the schemas, texconv, the Vorbis codebooks with their notice and the licenses next to the exes.
3. It checks the folder: the package data, the schemas, and that Qt's shader baker is there and starts.
4. With `--smoke`, it runs the console build (`AnnoToolbox.com`) with `--version`, with `rdm --help`, and with every app
   of the Toolbox started once. It uses a settings folder of its own.
5. `vpk pack` packs the folder with these options: `--packId AnnoToolbox`, the version (a `rc` suffix becomes SemVer's
   `-rc1`), `--packTitle`, `--packAuthors`, `--runtime win-x64`, `--shortcuts None`, `--noPortable` and
   `--delta BestSpeed`. **vpk makes the deltas against the earlier release's full package, which has to be in the output
   folder.** `--delta-from` fetches it with `vpk download github`. The first release has no earlier package, and the
   build says so.
6. It writes `upload-list.txt`.

**What the folder check does.** It looks for the package's non-Python files (the language files, the tables) in the
bundle, and reports a missing one as `package_data_missing`. It also checks that the schemas sit next to the exes.

### The release workflows

The export from `scripts/editor_public/` writes the public repository's workflows:

| File in the repository | Template | What |
|---|---|---|
| `.github/actions/setup/action.yml` | `setup-action.yml` | The shared setup and the version pins: Python, Qt's system libraries on Linux, the package and the build's Python tools, the codebooks and texconv with their SHA256, `vpk` |
| `.github/workflows/build.yml` | `build.yml` | The two workflows below call it, for `windows` or `linux`. Windows builds the Direct3D 12 module, the program (smoke start), the packages and the link helper. Linux (Ubuntu 22.04) builds the program, the AppImage (started too), its feed and the tarball. `delta` packs against the previous release. It publishes nothing: the files are the artifact `installer` or `installer-linux` |
| `.github/workflows/release.yml` | `release.yml` | On a tag `v<version>`: `windows` and `linux` (both `build.yml` with the delta), then `publish` |
| `.github/workflows/ci.yml` | `ci.yml` | By hand only: the tests (`test`), the two builds without a delta (`windows-build`, `linux-build`) and the Direct3D 12 module with its tests (`render-module`) |

The `publish` job needs both builds, and only it may write. The build jobs only read. It does this:

1. It checks that the tag is the package's version.
2. It downloads both artifacts into one folder.
3. It writes the checksum files over all of them (`scripts/release_sums.py`, "What SHA256SUMS lists").
4. It attests every file.
5. It creates the release as a draft with generated notes (or takes the one the tag already has), uploads every file and
   only then publishes it. The update check therefore never sees a release with files missing.

`upload-list.txt` names the files a build hands on. The earlier release's packages, which the delta download leaves in the
folder, aren't attached again.

**The versions it pins:**

| Tool | Version | Where |
|---|---|---|
| `actions/checkout` | v7.0.1 (by commit) | `ci.yml`, `build.yml`, `release.yml` |
| `actions/setup-python` | v7.1.0 (by commit) | `actions/setup` |
| `actions/upload-artifact` | v7.0.2 (by commit) | `build.yml` |
| `actions/download-artifact` | v8.0.2 (by commit) | `release.yml` |
| `actions/attest-build-provenance` | v4.2.2 (by commit) | `release.yml` |
| Python | 3.12, 3.13, 3.14 in the tests; 3.14 for the release | `ci.yml`, `actions/setup` |
| The Linux runner of the tests and of `publish` | `ubuntu-24.04` (named: `ubuntu-latest` moved to 26.04, where the install of Qt's system libraries failed) | `ci.yml`, `release.yml` |
| The Linux runner of the build | `ubuntu-22.04` (the oldest glibc the release supports) | `build.yml` |
| The Windows runner | `windows-latest` | `ci.yml`, `build.yml` |
| PyInstaller | 6.22.3 (exact) | `actions/setup` |
| nanobind | 2.9.2 (exact) | `actions/setup` |
| `vpk` (the .NET tool) and the `velopack` module | 1.2.161, both exact | `build_app.VPK_VERSION` |
| texconv (DirectXTex) | `may2026`, by its SHA256 | `actions/setup` |
| ww2ogg codebooks | commit `14ed9b0d`, by their SHA256 | `actions/setup` |

The `velopack` module was released, and the tool is the same release on NuGet.

The libraries of the `gui` extra are floors (`PySide6>=6.7`, `moderngl>=5.10`, `numpy>=1.26`, `scipy>=1.11`,
`Pillow>=10`), so the release builds with the newest of each. The floors say the least the code needs.

The versions were looked up (`download-artifact`). Every pinned tool was at its latest release then, and the newest
libraries were PySide6 6.12.0, moderngl 5.13.0, numpy 2.5.5, scipy 1.18.1 and Pillow 13.0.0.

See also: [The Windows installer](../start/installer.md).
