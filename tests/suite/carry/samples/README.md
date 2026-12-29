# Files the Toolbox wrote

Each file here was written by the writer of an earlier Toolbox, run from a checkout of that commit (no game files; the
machine's own folder names replaced by `D:\Anno\...`, a path no test reads). They show the shapes `suite/carry/` must carry on; `test_carry_samples.py` opens
each one. The synthetic shapes in `test_carry_steps.py` test the flow, not what a Toolbox wrote.

| File | Writer (commit) | Shape |
|---|---|---|
| `settings-windows11.json` | `CSettings.save` before the WinUI look replaced the Windows 11 look (`6e4aa25de^`) | no number, `look` is `windows11` |
| `settings-v2.json` | `CSettings.save` before the number was renamed to `format` (`8a2f92244`) | `settings_version: 2` |
| `project-first.json` | `Project.save` of the first project file (`138707cae`) | `format: 1` (the first writer already numbered it) |
| `changeset-v2.json` | `CChangeSet.save` before the flow (HEAD) | `format: 2` |
| `islandedits-version1.json` | `islandedits.save` before the number was renamed (HEAD) | `version: 1` |
| `provenance-version1.json` | `provenance.save` before the number was renamed (HEAD) | `version: 1` |
| `flashui.ini` | the Flash UI editor's `QSettings` (Qt, ini format; the paths replaced) | `[carry] format=1` and its four values |
