# The Windows installer

The Anno Toolbox comes as a Windows program: a folder with `AnnoToolbox.exe` and `AnnoToolbox.com`. It also comes as an
installer, `Setup.exe`, that sets the program up for one user and keeps it up to date from the project's releases. The
installer is **Velopack** (MIT license; [docs.velopack.io](https://docs.velopack.io)).

This page explains what goes in and what never does. It covers how the program installs, starts, updates and
uninstalls, how to verify a download, how people on the older installer move over, and how to build it. To learn how to
use the Toolbox, read [`suite.md`](suite.md).

## What goes in

| In the program folder | What | 
|---|---|
| `AnnoToolbox.exe` | The window: every app of the Toolbox, with no console. A shortcut starts it with no arguments. The installed program then opens the Toolbox's window on the Islands app (`--app islands`). See the notes below the table for the logs |
| `AnnoToolbox.com` | The same program built as a console program. See the notes below the table |
| `_internal/` | Python, Qt (PySide6, with its shader baker `qsb.exe`, which the 3D views need), moderngl, numpy, scipy, Pillow, the `velopack` module and the package with its data files (the interface languages, the descriptions, the tables) |
| `_internal/<package>/render/_nativegpu.pyd` | The game look's Direct3D 12 module. See the notes below the table |
| `docs/formats/` | The three files the program reads next to its exes: the Phoenix schemas of 117 and 1800 and the enum table of 117 |
| `tools/` | texconv (Microsoft DirectXTex, MIT) and the Vorbis codebook file `packed_codebooks_aoTuV_603.bin` of ww2ogg (BSD-3-Clause) with its notice `ww2ogg-COPYING.txt`. The program finds both there. Linux has the codebook file only |
| `LICENSE`, `LICENSE-UBISOFT.md`, `THIRD-PARTY.txt` | The licenses and the list of the libraries with their versions and licenses (written from the build's environment) |

Notes on `AnnoToolbox.exe`:

- An error that nothing caught goes to `%LOCALAPPDATA%\anno-toolbox\logs` and into a message box.
- The program's log lines (a lost live link, a failed update) go to `toolbox.log` in that folder.
- That log is 512 KB at most per file, and two older files are kept.
- Only the 20 newest error reports stay.

Notes on `AnnoToolbox.com`:

- It sits beside the window's exe under the same name, as Visual Studio has `devenv.com` and `devenv.exe`.
- In a terminal, `AnnoToolbox rdm ...` runs this file, because the shell's `PATHEXT` puts `.com` before `.exe`.
- It is the light command line (`AnnoToolbox rdm ...`, `AnnoToolbox export ...`).
- Without a command, it prints its help.
- For a check, `AnnoToolbox --app islands --smoke` starts every app once, gives the exit code and prints one line per
  app.
- PyInstaller builds it as an `.exe`, and the build renames it.
- A checkout's own `anno-toolbox` command is unchanged.
- The separate `anno-toolbox.exe` of earlier builds is gone. An update replaces the whole `current` folder, so none is
  left behind.

Notes on `_nativegpu.pyd`:

- It uses NVRHI (MIT), the DirectX headers (MIT) and nanobind (BSD-3-Clause).
- It is about 1 MB, with its C++ runtime linked in.
- It binds the game's own compiled shaders.
- Without it, or without Direct3D 12, the island view draws its own look.
- `scripts/build_native.py` builds it (the module's README in `native/d3d12/` has the steps).
- Its licenses are in `THIRD-PARTY.txt`.

**What never goes in.** No game file of any Anno game goes in: not an archive, a model, a texture, a sound or a schema
extracted from a game's data. The program searches for the games on the computer it runs on. It uses the install
settings first, then Steam's and Ubisoft's registrations. Without a game, you can still use the parts that need none.
Nothing the program writes (a mod, an export, an edit file) is part of the installer either.

## What the install does

- **Per user, no administrator.** `Setup.exe` puts the program into `%LOCALAPPDATA%\AnnoToolbox`. That folder holds:
  - the updater (`Update.exe`),
  - a launcher with the program's own name (`AnnoToolbox.exe`) that starts whichever version is current,
  - the downloaded packages (`packages\`), and
  - the program itself in `current\` (each update replaces `current\`).

  Nothing outside that folder changes, except the shortcuts you chose (below) and the entry in Windows' *Apps* list.
- **`Setup.exe` shows a small progress window and no pages.** It has no choices. The choices are on the setup page
  (below). When it's done, it **starts the program**, as the old installer's "Start Anno Toolbox" box did. That first
  start opens the setup page. Velopack's documentation says that the installer launches the application for the first
  time after the install, and that `Setup.exe --silent` suppresses the launch. This wasn't seen on a real machine: see
  "What was verified, and what was not".
- **The *Apps* list.** Windows' Settings > Apps lists the program with the name and the publisher the build gave the
  packer (`--packTitle`, `--packAuthors`: "Anno Toolbox", the project's name). It also shows the release's version and
  an *Uninstall* button, which runs the installer's uninstaller. The icon is the packer's `--icon`. The project has no
  icon file yet, so the entry shows the exe's own icon (`build_app.py --icon FILE.ico` sets one).
- **Folder.** `Setup.exe --installto <folder>` installs elsewhere. Run it from a prompt.
- No file association is made. The Toolbox has no document type of its own that Windows should open by double-click.
- **Never touched by an install, an update or an uninstall:** the settings and caches in
  `%LOCALAPPDATA%\anno-toolbox` (the Toolbox's settings file, the game indexes, the logs). A new install therefore finds
  the games, the theme and the project list again. Only the uninstall dialog's checkbox (below) removes them.
- **Going back to an older Toolbox.** A newer Toolbox may write its files in a newer shape. An older one can't read that
  shape: it leaves such a file as it is and says so, and it may lose your app choices or ask the first-start questions
  again. Version 0.6 and older know no format numbers at all: they may write over a file a newer Toolbox
  carried forward. Beside every carried file is its backup (`.v<n>.bak`); copy it back before you start the older
  Toolbox, or keep the newer one.
- **A source run** (a developer's checkout) has no installer, no shortcuts and no *Uninstall* entry. It doesn't update
  itself either: the update notice sends it to the release page. It has no installer-style setup page, but the page
  still opens once if you have no settings file yet.

### Shortcuts

The packer is told to make **no** shortcuts (`--shortcuts None`), so an update never brings back one you removed. The
setup page has two ticked boxes, **Start menu entry** and **Desktop shortcut**, as the old installer offered. The
program creates and removes the `.lnk` files itself through Windows' shell-link interface (`suite/shell/shortcuts.py`,
`ctypes`, no extra library). Your choice is kept in the settings (`shortcut_start_menu`, `shortcut_desktop`). If you
open the page again from Help > *Setup...*, you can change it.

- A shortcut points at the **launcher in the install root**, never at the versioned `current\` folder, so it survives
  every update. It has no arguments, because the installed program opens the Toolbox's window by default.
- The packer names that launcher after the product (`Anno Toolbox.exe`), not after the program (`AnnoToolbox.exe`). The
  program therefore looks for its own name first and then for the root's one other `.exe` (`install.launcher`).
- The files are `Anno Toolbox.lnk` in your Start menu folder (*Programs*) and on your desktop. The folders come from
  Windows' known-folder call, so a moved desktop or a OneDrive-redirected one is found.
- The uninstall removes the shortcuts **the program made**: an `Anno Toolbox.lnk` in those two folders whose target is
  inside the install root. A shortcut of the same name that points elsewhere (the old installer's, or your own) stays.
- Tests use a temp folder as the Start menu and the desktop. No test touches the real ones.

Version 0.2.0 looked for its own name only, found no launcher and made no shortcut (its page didn't offer them). The
next start of a fixed version makes the chosen shortcuts **once**, if the program never made any. The
`shortcuts-made` mark in the data folder records that it did. A shortcut you remove after that never comes back.

### The start-up calls

The installer starts the program itself at five moments and expects it to exit immediately (for two of them, a normal
start). `suite/update/installevents.run()` is therefore **the first call of the program** (`suite/toolbox.main`), before Qt and
before the arguments are read. Velopack's documentation says that the builder runs first in the main process.
`AnnoToolbox.com` (the console build) goes through the same call. Outside an installed program (not packaged, or no
`velopack` module), the call does nothing.

| Moment | Time limit | What the program does |
|---|---|---|
| After the install (`after-install`) | 30 s | Removes the old updater's download folder (`updates` in the data folder). No window |
| After an update (`after-update`) | 15 s | The same clean-up |
| After a restart by the updater (`restarted`: every start the updater makes after an update) | none (a normal start) | Leaves the mark `updated` (the new version) in the data folder. The start-up screen shows "Updated to version X." once and deletes the mark |
| First run (`first-run`: the first normal start after an install, not after an update) | none (a normal start) | Leaves the mark `first-run` in the data folder. The shell then opens the setup page and deletes the mark when you answer it |
| Before the uninstall (`before-uninstall`) | 30 s | Removes the program's own shortcuts and the mark. Removes the settings and caches **only** on a fresh request (see "Uninstall") |

The old updater's download folder holds the downloaded installers and patches of 0.1.x, 100 MB or more each.

A call that fails is logged and never raised, so it can't stop the installer. A call may not show a window. Calls can't
cancel the install or the uninstall.

## Set up the Toolbox on first run

The setup page (`suite/shell/setuppage.py`; its choices and their rules are in `suite/shell/setupchoices.py`) opens in three cases:

- at the first start after the installer (the mark above),
- at the first start for someone who has no settings file yet (a source run), and
- from Help > *Setup...* at any time.

Once you've answered it (*Save* or *Later*), the setting `setup_done` keeps it from opening by itself again. It shows:

- **The interface language**, a combo of the languages found. A change applies the next time an app starts.
- **Not the games' folders.** They are on Home, which the first start opens behind this page. Each game has *Found*,
  *Not set* or *Not found* beside its folder and a *Browse...* button. **Find installed games** looks through the
  install settings, Steam's and Ubisoft's registrations and the drives, and fills the games you haven't set. A start
  looks once a day at most, because a sleeping drive made every start wait. A folder you set applies at once. The same
  rows are on the Settings page, under *Games and folders*.
- **The Start menu entry and the desktop shortcut** (only in an installed program). Both are ticked unless the old
  install had neither (see "The move from v0.1.x").
- **Check for updates at start** (the `check_updates` setting; the same box as Help's).
- **A pointer to the link helper's guide** ([`../guides/live-link.md`](../guides/live-link.md)). The helper connects the
  Toolbox to a running game, and the Toolbox never installs it for you.
- **Remove the older installation**, only when the Apps list still holds one of the old Windows-installer entries (if
  you ran `Setup.exe` by hand). Its settings stay.

*Later* marks the page done without changing anything. The work behind *Save* runs on its own thread: the old install's
removal first, then the shortcuts. A message reports any problem.

## Updates

The Toolbox looks for a newer release of itself (`suite/update/updates.py`, `suite/update/updatenotice.py`). `RELEASES` holds the
release page's `owner/name`. A source tree that leaves it empty never checks: there is no Help menu entry and nothing
asks the network.

- **What is sent.** At a check, one HTTPS request goes to `https://api.github.com/repos/<RELEASES>/releases/latest`
  (timeout 10 s) with the header `User-Agent: anno-toolbox/<version>` and nothing else. It carries no identifier, no
  list of installed games and no settings. The link helper's check (below) adds one more request, for the helper's
  checksum file. After you click "Download and install", the installer's updater reads the repository's release list
  (Velopack's GitHub source, `https://github.com/<RELEASES>`) and the project's `SHA256SUMS`, and downloads the update
  packages. That request is the updater's own and carries its own User-Agent.
- **When.** At the start, at most once a day, on a background thread. The date of the last answered check is in the
  settings (`last_update_check`). Help > *Check for updates...* asks every time and says "up to date" or shows the new
  version. A check can fail when the computer is offline, when GitHub refuses the request (rate limit) or when the
  answer can't be read. At the start, a failed check is only one log line. If you ask by hand, it shows a short message.
- **Which version.** The tag `vX.Y.Z` of the latest release is compared with the package's `__version__`, by number.
  A suffix such as `rc1` counts as older than the plain version. The release must carry `SHA256SUMS`.
- **The notice.** When an update is found, the status bar shows "Version X is available". Click it to open a dialog
  with the version, the release's text (as plain text) and the buttons *Download and install* and *Later*. **Nothing is
  downloaded without that click.** A second notice, "A new link helper is available", is described below.
- **The flow in an installed program** (`updatenotice.fetch`, then `updaterun`, which calls `updates.stage` and
  `updates.apply`). The status bar only says that a version is available. The update itself runs in the launcher window
  (the start-up screen, `suite/shell/splash.py`), not in a pop-up of its own:
  0. *hand-over*: "Download and install" closes the main window the usual way. Its Save / Discard / Cancel questions
     run, and a cancel stops the update with nothing started. The launcher window then opens on the update. It stays
     open past other windows and ends the program itself.
  1. *check* ("Checking version X..."): the installer's updater reads the repository's release feed
     (`releases.win.json`), and the program compares the feed with `SHA256SUMS` (below). If the feed offers another
     version than the release says, or its hashes differ from `SHA256SUMS`, the update stops here, before any package
     is fetched.
  2. *download* ("Downloading version X... N%", with a bar): the updater fetches only what changed, as **delta
     packages** (the changed parts of the changed files) when one fits the installed version, and the full package
     otherwise. It checks each package against the hashes of its own feed.
  3. *apply* ("Installing version X...", the bar full, "Please wait."): the program starts the installer's updater
     **silently** (`updates.apply`: `wait_exit_then_apply_updates` with `silent=True`, `restart=True`) and ends itself
     at once, because the updater waits for the program to exit before it swaps `current\` for the new version. The
     updater then starts the program again. Settings and caches stay.
  4. *restarted* ("Updated to version X." in the start-up screen): the installer starts the new program with its
     restart marker, and `installevents` leaves the mark `updated` (the new version) in the data folder. The normal
     start-up screen reads and deletes it and says the update is done above its usual start-up lines. A mark older than
     ten minutes is deleted unread, so a restart that showed no window (the console build) never announces an update
     later.
  5. *a further step* (`updaterun.continue_after_update`): when the start was an update restart (the mark of step 4),
     the program looks once at the release page before any main window opens ("Looking for another update..."). If a
     release newer than the running version exists, the update goes on from the start-up screen (steps 1 to 4 again)
     and the main window never opens: no window flashes up and nothing visibly quits. The main window opens only on the
     newest version, or when the look fails (offline, rate limit), or when the program can't update itself. A normal
     start doesn't look, so the chain ends on the newest version.

  After the checksum fix, an install on 0.3.0 installed one version, started, and quit again for the next. The code asks
  the installer for the whole update (`check_for_updates` gives the newest full package and every delta to it) and has
  no way to choose a step. The Python binding of the installer offers no option to prefer the full package, so the
  code doesn't show why it took one step. Step 5 makes the result the same whatever the installer does:
  several steps, but no window between them. Still to check in the game: update an install that is two releases behind
  and watch for a window between the steps.

  The installer's own window ("Installing Update", "Updating to version X, please wait...", a green bar and an OK
  button) comes from the updater's `apply` step when it is **not** silent, which is what `apply_updates_and_restart`
  starts. Before this flow, that window opened over the launcher window. It no longer opens: the silent flag hides it,
  and the launcher window and the start-up screen show the progress instead. Between the program's exit and the new
  start-up screen there is a short time with no Toolbox window, while the files are swapped.
- **If a step fails**, the launcher window names the step ("Couldn't update"), the updater's error and the path of the
  log it wrote (the error logs, `<appdata>/logs`). It has the buttons *Start the Toolbox* (a normal start in a new
  process) and *Close*. The work runs on a thread, so the window never freezes. A failure before step 3 changed nothing
  in the old installation.
- **Where files go.** The packages go to `packages\` in the install root. That folder is the updater's own, and it
  removes the old packages. The program writes nothing of its own for an update.
- **https only.** The program's requests refuse a URL that isn't https and a redirect that leaves https
  (`updates._request`, `updates._opened`). The updater's source is an https address.
- **Without the installer** (a source run, or a program folder copied by hand, with no updater in the root): the dialog
  says the version is out and offers *Open the release page*, where the new `Setup.exe` is. Nothing is downloaded. The
  installer is the way the Toolbox ships. A pip install by hand is meant mainly for development and counts as such a
  source run, so the dialog gives no pip line either.
- **Turn it off.** Untick *Check for updates at start* on the General page of File > Settings (the `check_updates`
  setting; also on the setup page). Help > *Check for updates...*, the check by hand, stays.

### Verifying an update

Three layers apply, all before the old files are replaced:

1. **The updater's own hashes.** Each package is checked against the SHA1 and SHA256 of the release feed. A delta that
   doesn't rebuild the same full package is refused, and the full package is used.
2. **The project's `SHA256SUMS`.** The release carries it. It lists every file of the release (below, "What
   SHA256SUMS lists"). Before the download, `updates.verify_feed` requires two things. The feed's SHA256 of every
   package it is about to fetch must be the one `SHA256SUMS` lists, and the feed's version must be the release's.
3. **The build attestation.** GitHub's CI signs a statement that these exact files were built from the tagged commit of
   this repository by the release workflow (below, "Verifying a download"). The program doesn't check it itself,
   because it needs GitHub's tools. You can check it. The attestation also covers `Setup.exe` and `SHA256SUMS`.

An update over several releases is a **delta chain**: an install on 0.3.0 that updates to 0.3.2 downloads
`AnnoToolbox-0.3.1-delta.nupkg` and then `AnnoToolbox-0.3.2-delta.nupkg`. The feed lists both. If the newest release's
`SHA256SUMS` doesn't list a package, the program looks it up in the checksum file of the release its file name names
(`AnnoToolbox-<version>-delta.nupkg`, the tag `v<version>`, its `SHA256SUMS`), which `updates.stage` fetches over the
same network call. A package that is in neither list, or whose hash differs, is refused. Installs of v0.3.2 and
earlier can't do this lookup, so each release also lists the earlier packages in its own list.

A v0.3.0 install updating to v0.3.2 failed with "AnnoToolbox-0.3.1-delta.nupkg isn't in SHA256SUMS", because v0.3.2's
list held only its own files. v0.3.2 was fixed by hand: its `SHA256SUMS` and `SHA256SUMS-linux` on GitHub now also carry
the `.nupkg` lines of the earlier releases' checksum files (merged, duplicates skipped, and the hashes checked against
the v0.3.2 feed). From the next release on, the build does this itself.

Layer 2 is a cross-check of two lists, not a second download. It shows that the feed and the attested checksum file say
the same. It catches a change of the feed alone (a different package behind the same name). A change of both lists is
what the attestation of layer 3 is for.

### The link helper's notice

The release carries the link helper (`version.dll`; [`../guides/live-link.md`](../guides/live-link.md) section 15),
listed in `SHA256SUMS`. At each check, the updater reads that checksum file, and only that file. It looks at the latest
release even when the program is up to date. The updater compares the file with the hash the last checked release had
(`helper_seen` in the settings), so a release that carries the same helper again announces nothing. The first check
only records the hash.

An installed helper that already is the new one announces nothing either. The program finds it at
`<Anno 117>/Bin/Win64/version.dll` and recognises it as the Toolbox's own by its marker text or its hash. It never uses the
installed file as the reference, since a build of the helper library made from the source has the marker but never the
release's hash.

A new helper shows the status-bar notice "A new link helper is available". Click it to open the release page in the
browser. **The program never downloads or installs the helper.** It goes into the game's folder, so you fetch it,
verify it as in "Verifying a download", and put it there.

## Uninstall

- **From Windows' *Apps* list** (Settings > Apps > Anno Toolbox > Uninstall): the installer's uninstaller runs the
  `before-uninstall` call, which removes the program's shortcuts. It then removes `%LOCALAPPDATA%\AnnoToolbox` and the
  *Apps* entry. **The settings and caches stay**, as they did with the old installer.
- **From the program: Help > *Uninstall...*** (an installed program only; a source run doesn't show the entry). A
  dialog says the program closes and is removed. It names the data folder (`%LOCALAPPDATA%\anno-toolbox`) with its size,
  and has a box **Also delete my settings and caches**, off by default. The size is counted off the window's thread, so
  the dialog opens at once and says *measuring...* until it knows. *Uninstall* then does four things:
  - it closes the window the usual way (a cancel of one of its questions stops it),
  - it leaves the answer for the uninstaller,
  - it starts the installer's uninstaller (`<root>\Update.exe uninstall`, as a list of arguments), and
  - it quits.
- **How the box's answer reaches the deletion.** The program is gone by the time the uninstaller runs the
  `before-uninstall` call, so the dialog leaves a request file (`uninstall-request.json` in the data folder, with the
  time). The call deletes the settings and caches only for a request that is **at most ten minutes old**. A request
  from an uninstall you cancelled never deletes anything later, and a failed start of the uninstaller withdraws it at
  once. The call moves the data folder aside by a rename, which is instant, and has a separate `rmdir` remove it. A big
  cache therefore doesn't run into the call's 30 seconds. The `rmdir` runs in the folder's parent and gets only the
  folder's own name, so a user name with `&` or `%` in the path never reaches the command line of `cmd`.
  Without a request, the call leaves the folder alone.
- The call removes the shortcuts in both ways (see "Shortcuts").
- The uninstaller removes the whole install folder. A program that was running from a copied folder has no
  uninstaller to start, and the menu entry isn't shown.

## The move from v0.1.x

0.1.x was installed by a Windows-installer `.msi`, and its updater read only the latest release. The 0.2 releases
therefore each carried a small migration package (`AnnoToolbox-<version>.msi`, built with WiX) that replaced the old
install and ran `Setup.exe`. From 0.3.0 on, no release carries it. A 0.1.x program that didn't move says it can't
check for updates. In that case, download `AnnoToolbox-win-Setup.exe` from the releases page and run it once.

The program still does this for those installs (`suite/update/oldinstall.py`):

- **An old install still there** (`Setup.exe` run by hand): the setup page finds the old installer's entries in the
  *Apps* list (the Windows-installer entries of "Anno Toolbox": `WindowsInstaller` set, a product code as the key) and
  offers to remove them. The settings and caches stay: they live in `%LOCALAPPDATA%\anno-toolbox`, outside every
  folder the old install owned. This detection hasn't been seen on a real install.
- **The shortcut choice** carries over: the setup page starts from the old install's (or the migration package's)
  record in the registry.
- **The migration package's own entry** in the *Apps* list is removed at the first start that finds its record
  (`msiexec /x <code> /qn /norestart`, tried again while another install runs). With nothing to do, it costs one
  registry read.

That package migrated 0.1.x installs up to 0.3.0. The code that built it, and WiX with it, is gone.

## The unsigned installer and Windows' reputation check

`Setup.exe` and the exes are **not signed**. A code-signing certificate costs money and needs an identity check, and an
unsigned file is what a small free project has today. Windows reacts in two places:

- **SmartScreen** shows "Windows protected your PC" when you run `Setup.exe` from a download, with the publisher
  "Unknown". Click *More info*, then *Run anyway* to start it. SmartScreen's reputation grows with downloads of the
  same file, and a new version starts from zero again. A program started by the updater isn't downloaded by a browser
  and gets no such page.
- A browser may flag the download as "uncommon". Verify the download instead (below).

`Setup.exe` is the installer of an unofficial fan project. Ubisoft doesn't make, endorse or support the program, and it
carries no game files. Install only a copy you got from the project's own releases page.

**A self-signed certificate isn't offered.** If the project installed a root certificate of its own, your PC would trust anything
signed with that key, for every program and not only this one. It also doesn't clear SmartScreen, which looks at the
publisher's reputation and not at whether the chain is locally trusted. No Toolbox guide asks for such a step.

### Signing, when it exists

The build has an optional signing step, which is off by default.

- `--sign 'COMMAND {file}'` is passed to the packer (`--signTemplate`, the command run once per file with `{{file}}`).
  The packer signs the program's exes and libraries and `Setup.exe`.
- `--sign-file PATH` signs any built file in the same way (used for a library built elsewhere).
- The command is yours. It can be `signtool sign /fd SHA256 /tr <timestamp url> /td SHA256 /a {file}` with a
  certificate in the store, or a script that hands the file to a signing service and waits for the result.

Who signs:

- **Public edition.** Once the repository is open source (an OSI license) and the repository's own CI builds its
  release, the free open-source signing of the **SignPath Foundation** can sign it. The CI builds and uploads the
  unsigned files, and SignPath signs them after checking that they come from that CI build. The publisher that Windows
  shows is then "SignPath Foundation". The release workflow carries that job, turned off and commented, until the
  project is onboarded there.
- **Any other build** stays unsigned.

## Verifying a download

Each release has one `SHA256SUMS`, in the format of `sha256sum`.

### What SHA256SUMS lists

- every file the release carries, for both systems: `Setup.exe`, the AppImage, the tarball, the full and delta
  packages, the update feeds' index files and the link helper `version.dll`;
- the `.nupkg` lines of every earlier release's checksum files, for the names it doesn't list yet and whose file is
  still an asset of a published release (a package taken down from its release isn't listed again).

The release workflow's publish job writes it once, over the files of both builds (`scripts/release_sums.py`).

**The earlier packages** are there for installed versions up to v0.3.2. These versions check every package of their
update against the **newest** release's list only, and an update over several releases downloads one delta per release
(later versions look an earlier release's list up themselves). The script reads the repository's release list through
the GitHub API (the job's token), downloads each published release's `SHA256SUMS` and `SHA256SUMS-linux`, and adds each
`.nupkg` line whose file name isn't listed yet. The first listing of a name wins. A release without those files is
skipped. If a listing or a download fails, the publish job stops. A list without the older packages would make the
update of an older install fail, and the release can't be fixed afterwards except by hand. The read-back
(`installer_bundle.write_sums_file`) checks the release's own lines first. Then it checks the whole file, where only the
carried packages may be absent from the folder.

**One more checksum file, for installed versions** (v0.4.1 and older read it by name):

| File | Content | Read by | Without it |
|---|---|---|---|
| `live-link-SHA256SUMS` | the line of `version.dll` | the new-helper notice on Windows, v0.2.0 to v0.4.1 | those installs announce no new link helper |

The rule was to drop it in the next minor release after the first one whose program reads `SHA256SUMS` alone, so that
every install gets one release with the reader to update through. That first one is v0.4.2, but the file was kept in
later releases too, and it is still written.

**A retired file: `SHA256SUMS-linux`**, a copy of `SHA256SUMS` that the update check on Linux read from v0.2.2 to
v0.4.1. Those versions see no usable release without it and can't update themselves. The program has read
`SHA256SUMS` alone since v0.4.2, and every release up to v0.6.1 carries both files, longer than the rule above asked. v0.7.0, the next minor release,
is the first that doesn't write `SHA256SUMS-linux`. A Linux install older than v0.4.2 by then downloads the new AppImage
by hand, so the notes of v0.7.0 say so. The script still reads the file of the earlier releases, which carry it, for
their packages. `SHA256SUMS` lists only the files attached to the release. It doesn't list
the program's own `.exe` and `.pyd` files inside the packages.

The release's files carry **build provenance attestations** made by GitHub's CI. An attestation is a signed statement
that this exact file comes from a run of this repository's release workflow on the tagged commit.

```powershell
Get-FileHash .\AnnoToolbox-win-Setup.exe -Algorithm SHA256       # compare with the line in SHA256SUMS
gh attestation verify .\AnnoToolbox-win-Setup.exe --repo <owner>/anno-toolbox
gh attestation verify .\SHA256SUMS --repo <owner>/anno-toolbox
```

```bash
sha256sum -c --ignore-missing SHA256SUMS     # checks the files you downloaded
```

The attestation says where the file came from, and the checksum says that nobody changed it on the way. Neither is a
signature that a Windows dialog shows. The script that writes `SHA256SUMS` reads it back
(`installer_bundle.verify_sums`). A mismatch stops the release.

## Linux

**Linux support is experimental.** It was built and run in WSL with software rendering only, never on a real desktop
with a GPU or with the games under Proton. The program says so on the first-start page and in Help > About, with a link
to the issue tracker. Please report what doesn't work there.

From the first release after 0.2.0, the releases page also carries a Linux download. Only the Toolbox runs on Linux.
There is no link helper for it. The Windows-only features stay off: the Bink video screens, the RAD-encoded videos, the
GPU BC7 encoder and the Direct3D 12 island view.

| File | What |
|---|---|
| `AnnoToolbox-linux-x86_64.AppImage` | The release: one file. Run it (`chmod +x`, double-click) or put it anywhere. It holds the same program as the Windows folder, without texconv (the codebook file is in it) and without the Direct3D 12 module |
| `AnnoToolbox-<version>-linux-x86_64.tar.gz` | The same program folder as a plain archive, for a computer without FUSE or for a look inside. It has no installer and no updater (the update notice sends you to the release page). `install-desktop-entry.sh` in it writes a menu entry for the folder it sits in |
| `AnnoToolbox-<version>-linux-full.nupkg`, `-linux-delta.nupkg`, `releases.linux.json`, `RELEASES-linux`, `assets.linux.json` | The update feed of the AppImage: the packer's (Velopack's) Linux channel, delta packages included. The names carry `linux` so they never meet the Windows files on the same release |
| `SHA256SUMS` | The release's one checksum list, Linux files included (above, "What SHA256SUMS lists") |

The AppImage has one program file, `AnnoToolbox`. It is the window, and when you start it with a command
(`AnnoToolbox rdm ...`) it is the command line too, so there is no split into two files.

**What the system provides.** The AppImage brings Python, Qt (PySide6), numpy, scipy, Pillow, moderngl, miniaudio and
the packer's updater. Qt's window plugin loads a few system libraries that every desktop distribution has: `libEGL`,
`libGL`, `libxkbcommon`, `libfontconfig`, `libdbus-1`, and on X11 `libxcb-cursor0` (Qt 6.5 and later). A minimal
container needs `apt install libegl1 libgl1 libxkbcommon0 libfontconfig1 libdbus-1-3 libxcb-cursor0`. To start an
AppImage you need FUSE 2 (`libfuse2`; Ubuntu 22.04 and later: `libfuse2t64` on 24.04) or the flag
`--appimage-extract-and-run`. The 3D views need OpenGL 3.3 (Mesa is enough). The release is built on **Ubuntu 22.04
(glibc 2.35)**, the oldest system it supports, and runs on newer ones.

**The install.** There is none: an AppImage is the program. It keeps the settings in `~/.config/anno-toolbox`, its data
and logs in `~/.local/share/anno-toolbox` and its caches in `~/.cache/anno-toolbox` (the XDG folders). The first start
opens the setup page if you have no settings file yet. The packer fires no first-run call on Linux, as far as seen:
see "What was verified, and what was not", Linux. The setup page's two boxes are **Applications menu entry** and
**Desktop shortcut**. They write `anno-toolbox.desktop` into `~/.local/share/applications` and the desktop folder
(`XDG_DESKTOP_DIR`), pointing at the AppImage file, with the icon copied to `~/.local/share/icons`
(`suite/shell/shortcuts.py`). If you move the AppImage, the entry points at nothing: open Help > *Setup...* again.

**Updates.** The flow is the same as on Windows (above):

- The check reads `releases/latest` and needs `SHA256SUMS` and an AppImage on the release. A release without Linux
  files says so and offers nothing.
- `updates.verify_feed` ties the packer's feed to that file.
- The download is the delta when one fits.
- The packer's updater (`UpdateNix`, inside the AppImage) replaces the AppImage file and restarts it. It has no window
  of its own, so the silent flag changes nothing there. The launcher window, the steps and the failure page are the
  same, and the failure page's buttons start the AppImage file again.

The link helper's notice doesn't exist on Linux. A tarball copy has no updater and says "download the new version".

**Uninstall.** Help > *Uninstall...* (an AppImage only) asks the same question with the box *Also delete my settings and
caches*. It then does four things:

- it closes the window,
- it removes the desktop entries that point at the AppImage, and the icon,
- it removes the three XDG folders when the box is ticked (each moved aside at once, and removed apart from the program
  by `rm -rf`), and
- it deletes the AppImage file.

With the box unticked, the settings stay.

**Build it** on Linux. It needs Python 3.12 or newer with the `gui`, `music` and `convert` extras, PyInstaller, the
`velopack` module, and the packer, which needs .NET 8 (`dotnet tool install vpk --version 1.2.161 --tool-path tools/vpk`):

```bash
python scripts/build_app.py --smoke --pack      # out/installer/full/: the folder, the AppImage, the feed, the tarball
```

The script is the same as on Windows. On Linux (`scripts/installer_linux.py`) it differs in these ways:

- one program file and no texconv (the Vorbis codebook file ships),
- no Direct3D 12 module,
- `vpk pack` writes an AppImage, with an icon PNG drawn by the script packed in,
- the AppImage is renamed after its architecture,
- the tarball is created, and
- `--smoke` also starts the AppImage with `--appimage-extract-and-run`.

The release builds it on a tag with `build.yml` (below, "The release workflows"). The CI workflow runs the same build
without publishing (`linux-build`), only when started by hand.

## Build it

[Building the Windows installer](../background/building-the-installer.md) describes the build.

## What was verified, and what was not

These ran on the build machine (Windows 11):

- the whole test set of this page's logic:
  - the packer's command,
  - the feed against the checksums, with a stand-in updater,
  - the start-up calls' logic,
  - the old install's removal, with a stand-in for the registry and the process,
  - the setup page's choices and windows,
  - the uninstall's request and delete logic, with temp folders, and
  - the shortcuts: real shell links created, read back and removed in a temp folder;
- **`vpk pack` itself.** vpk 1.2.161, installed per user with no administrator, packed a test folder into `Setup.exe`, a
  full package and, for a second version, a delta (`3 patched, 1 unchanged, 1 new`). It used
  `--shortcuts None --noPortable --runtime win-x64` and wrote the feed;
- the velopack module was installed and its API read (the names of the start-up calls, `UpdateManager`, `GithubSource`
  and `UpdateInfo`).

The game look's module: `scripts/build_native.py --test` built it and ran its test program on this machine, and the
tests loaded it. The step of `build_app.py` that builds it and checks the folder for it hasn't run through a whole
PyInstaller build yet (item 1).

**Not run, and only a real release can check.** No installer, `Setup.exe` or `msiexec` ran on this machine, on
purpose.

1. A release through the workflows (`build.yml` and the `publish` job): they were read and checked with
   actionlint, but not run. Releases up to v0.4.1 ran through the earlier two-job workflow.
2. **`Setup.exe`**: that it installs per user, shows the *Apps* entry with the right name, publisher and version, and
   **starts the program, which opens the setup page**. The first-run call must have fired on that start.
3. **The shortcut target**: that the install root holds a launcher named `AnnoToolbox.exe`. Velopack's documentation
   says the root has a stub of the program's name. The program makes no shortcut when it doesn't find one.
4. An **update** from one release to the next: the feed check, the delta download, **that the installer's own
   "Installing Update" window no longer opens**, that the program's exit lets the silent updater swap the files and
   restart it, that "Updated to version X." shows on the next start-up screen, the restart into the new version,
   that shortcuts made by the setup page still work, and that the settings stayed.
5. **Help > Uninstall...**, with and without the box: the updater's `uninstall` entry point (named in Velopack's CLI
   reference), the removal of the shortcuts, the data folder removal after the program has exited, and that an uninstall
   from the *Apps* list keeps the data.
6. The per-user registry layout the old-install detection reads (`Software\Microsoft\Windows\CurrentVersion\Uninstall`
   keyed by the product code).
7. Signing (there is no certificate), and a start on a computer that has no Python installed.

### Linux

This ran in WSL on Ubuntu 24.04 (**glibc 2.39**), with Python 3.12.3, PySide6 6.12, PyInstaller 6.22.3, velopack
1.2.161 and vpk 1.2.161 on .NET 8 (installed per user). A build there links to older symbols, so it runs where this
one runs. The release's 2.35 floor itself wasn't seen, because that isn't the release's 22.04 system.

`build_app.py --smoke --pack` did the following:

- it built the program folder (375 MB),
- it checked the folder (the package data, and that Qt's shader baker is there and starts),
- it ran the console smoke (`--version`, `rdm --help`, all 13 apps started once, Qt offscreen),
- it packed the AppImage (152 MB), the full update package (151 MB), the feed and the tarball (147 MB),
- it wrote `SHA256SUMS-linux` and read it back, and
- it started the AppImage itself with `--appimage-extract-and-run` (the same three starts, exit 0).

Further results:

- The window program started from the AppImage stayed up for 20 s offscreen.
- The tarball's program started (`--version`) and its `install-desktop-entry.sh` wrote a valid entry.
- `ldd` of the program shows no missing library on that system.
- `tests/suite/test_linux_package.py` covers the desktop entry, its reading back, the removal by the uninstall event, the
  AppImage's place check, the tarball and the release names.

**Not run:**

- a real desktop session (X11, Wayland),
- FUSE (WSL has none: only extract-and-run),
- Ubuntu 22.04 itself, and a second distribution,
- the updater's download and restart (one version only: no delta, no feed on a server; the packer's
  `download github` didn't run on Linux),
- whether the packer fires its first-run and uninstall calls for an AppImage (the program arms them only when
  `APPIMAGE` names the file; the setup page opens anyway if you have no settings file),
- a double-click on the created `.desktop` file (GNOME's "trust" prompt: the program asks `gio` to mark it trusted),
- Help > Uninstall's removal of a real AppImage,
- the release workflow's Linux build and the CI's `linux-build` (read, not run), and
- attesting the Linux files.

Next: [The Toolbox: a user's guide](suite.md). See also: [Building the Windows installer](../background/building-the-installer.md) and [the live link](../guides/live-link.md).
