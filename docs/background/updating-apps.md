# Updating the Toolbox's apps on their own (design)

This page is a design. Nothing in it is built yet, except where it says so. I describe how the Toolbox is updated today,
the ways the apps could be updated one by one, which one I'd take and what is left to decide.

## How an update works today

The Toolbox is one program. The installer ([`../start/installer.md`](../start/installer.md)) installs it, and the
program checks the project's releases for a newer one when it starts. A new release replaces the whole program. A change
to one app (a fix in the Viewer, a new tool in the UI app) therefore means a new release of everything, and a restart.

What is already there:

- **An app contract.** An app is a page that the window shows. The core lists 13 apps by hand and reads further apps
  from entry points or from an `app.json` folder ([`../reference/app-api.md`](../reference/app-api.md)). Such an app
  declares the API version it needs. The core refuses an app that needs another version, and the failure stays away from
  the other apps.
- **Extension points.** The core offers 18 places where an app or an extension adds entries (conversions, project
  parts, pages).
- **Measured separation.** A check counts the imports between apps. The Viewer, the Objects app, the particle
  editor and the saves app were untangled. Since then, 29 module pairs (13 pairs of apps) still import one another, down
  from 83.
- **A trial of the hard part.** In a test, a saves app was swapped six times in a running window. A frozen program also
  loaded an app's packages from a folder outside its archive. After each swap, the old page and its Qt classes were gone.
  The trial found two leaks, and each has a rule: an app never connects a lambda to a core object, and the unload clears
  `typing`'s registry of overloads.

What is missing: a manifest per app, a version per app, a package format, a place to fetch one from, the swap itself
and a rule for what the core promises its apps.

## What the apps would need

Whatever the option, a part that updates on its own needs these four things:

1. **A contract with the core.** The core's public list of modules, the services apps may call and the events they may
   listen to are versioned. A part names the range of core versions it works with. A core update may change what is
   outside the list. It may change nothing inside the list without a new major version.
2. **A package.** A part is its app's Python packages, its data and its language file, in one archive with a manifest
   (key, version, API version, core range). A part holds no compiled code. Qt, numpy, the renderer and the native module
   belong to the core, because Windows can't replace a loaded library.
3. **A source.** Each part is a release of the project's public repository, with a checksum list. One index lists the
   newest part per app with its core range. The check is one more request at the existing check for updates, and a
   download starts only after a click.
4. **A safe start.** If a part fails to import, register or draw its page, the Toolbox puts it aside and runs the
   previous version. If a part needs a newer core than the installed one, the Toolbox skips it and runs the version that
   came with the Toolbox.

## The options

**A. Stay with one update.** The program updates as a whole, with delta packages so that a download is small. This costs
nothing. A fix in one app still waits for a release of everything and a restart.

**B. Parts that swap in the running window.** The four items above, plus a swap. The window does this:

1. It asks the app's pages to close (save, discard or cancel).
2. It lets the app's jobs finish.
3. It unloads the app's modules and loads the new version.
4. It reopens what was open, from a snapshot.
5. It goes back to the old version if the new one fails in its first 30 seconds.

This is the goal as stated. It needs the leak rules above and a swap test per app. It also needs care for the apps with
a graphics view (the device and the shared context must outlive a swap) and for the Islands app, which has the most
threads and native calls.

**C. Parts that apply at the next start.** The same parts, the same index and the same safe start, without the swap. A
downloaded part waits in a folder, and the next start loads the newest compatible one. It needs no unload machinery and no
leak checks, and it gives the same one-app download. It doesn't give "without a restart".

**D. Each app a program of its own.** The shell starts each app as a process, and the apps talk over local pipes. This
isolates the apps best and lets a crash stay in one window. It also means one copy of Qt per app (the largest part of the
program), a graphics view hosted from another process (fragile), and a rewrite of the window's docking and project parts.
I don't recommend it.

## Recommendation

I'd build **C first and B on top of it**, in this order:

1. Finish untangling the apps, with the moves that are left: the Texts app's file pieces, the Assets app's two diff
   modules, the Mods app's catalogue, the island archive delivery, the UI field table, the asset icons and the Islands
   app's map template. Each is one move, with the checks run after it.
2. Build the bus in the core: services and events instead of the 12 links and the game sync.
3. Add a manifest per app, with the 13 built-in apps declared the same way as an outside app.
4. Add parts at the next start (option C): the package format and builder, the state file with the active, previous and
   bad version, the index, verification and the client's update flow in Manage apps.
5. Add the swap (option B) for the apps without a graphics view first, then the graphics apps, then the Islands app.

Updates stay central until every app is separated. A part is turned on for updates only when its app imports no other app
and its swap test passes. Until then a Toolbox release carries it, as today.

Take A in the meantime for anything that needs a fix before step 4.

On signing: today's level is a checksum list over HTTPS. A signature over the index closes the case of a changed index.
A small verifier in the core checks it, with the public key built in. This costs about a day, and I recommend it before
parts download by themselves.

## Size

I estimate about 111 hours of work for the whole design. About 13 of them are done: the measured trial of the swap, the
checks that count the imports, and the first four untanglings. About 98 remain:

| Step | What | Hours |
|---|---|---|
| 1 | the moves that are left, and the shared-layer rules | 6 |
| 2 | the bus (services, events, value types, validation) and the services that replace the last cross-app imports | 22 |
| 3 | manifests for the 13 apps, every registration recorded under its app | 16 |
| 4 | parts at the next start: package, builder, state, index, signing, update flow, language files per part, the docs | 22 |
| 5 | the swap, its tests, the apps with a graphics view, the Islands app | 32 |

Steps 1 to 4 give the one-app download, about 66 hours. Step 5 adds the update without a restart, about 32 hours more.
All figures are estimates.

## What has to be checked

- The real program's build with the app packages left out of the archive. The trial used a toy program.
- A swap on Linux. Nothing in the finder is specific to Windows, but it was not run there.
- An app with a graphics view across a swap, and a worker thread alive across one.
- Whether a release created as "not the latest" leaves the existing check for updates alone.
- Which disk caches store objects of an app's classes. A cache that does must be keyed by the part's version or
  rewritten.

## Open decisions

1. **Target.** Aim at the update without a restart (B) or stop at the next start (C)? I recommend building C, then B.
2. **Signing.** A signed index before parts download, or a checksum list over HTTPS only? I recommend signing.
3. **A running app with unsaved work.** Save, discard or postpone? I recommend asking, and postponing on cancel.
4. **Which apps ship in the program and which are fetched on first use.** The same parts allow both. I recommend that all
   13 ship, and only the Translate app starts off. Fetching on first use comes after step 5.
5. **Release rhythm.** A release per part and an index, or parts only inside the Toolbox's own releases? I recommend a
   release per part.
6. **When.** The restructure of the package layout changes the folders a part is built from. I recommend starting at
   step 1 only after the layout stands.

Next: [Building the Windows installer](building-the-installer.md). See also: [The Windows installer](../start/installer.md),
[The app API: add your own app to the Toolbox](../reference/app-api.md).
