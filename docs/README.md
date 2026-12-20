# The Anno Toolbox's documents

The Anno Toolbox is a set of apps in one window for the Anno games: an island editor, an asset editor, a viewer, a UI
editor, a mod manager and more. These pages say how to install it, how each app works, and how the files behind it are
built. Read them in this order.

## Start here

1. [The Windows installer](start/installer.md): install it, update it, what it puts where.
2. [The Toolbox](start/suite.md): the window, the menus, the games, projects, building and installing, and the file
   formats.

## The apps

One guide per app, in the order of the app switcher.

- Islands: [the island editor](apps/island-editor.md), with [the view](apps/island-editor-view.md),
  [the tools](apps/island-editor-tools.md), [the full spec](apps/island-editor-spec.md) and
  [islands and modes](apps/island-editor-modes.md); [the map editor](apps/map-editor.md).
- Assets: [the asset editor](apps/asset-editor.md); [the text editor](apps/text-editor.md).
- Files: [the viewer](apps/viewer.md); [the object builder](apps/object-builder.md);
  [the particle editor](apps/particle-editor.md); [the sound editor](apps/sound-editor.md).
- Interface: [the UI editor](apps/ui-editor.md) and [the Flash interface editor](apps/flash-ui-editor.md);
  [translating the Toolbox](apps/translate.md).
- Mods and saves: [the mod manager](apps/mod-manager.md), [the mod diff](apps/mod-diff.md),
  [the save editor](apps/save-editor.md), [the app that builds mods from another game's files](apps/converter-app.md).

## Guides by task

- [Exporting game files](guides/exporting.md)
- [Which files nothing references](guides/references.md)
- [Models to glTF and back](guides/rdm-gltf.md)
- [The live link to the running game](guides/live-link.md)

## Reference

- [The app API](reference/app-api.md): add your own app. The examples are in `examples/`.
- [Asset patterns](reference/asset-patterns.md): what the assets of each game's kinds and systems have in common, and the
  `patterns` command.

## File formats

[The index of the formats](formats/README.md): interface and fonts, scripts, models, archives, saves, maps and worlds.

## Background

- [Rendering quality for 117 and 1800](background/rendering-quality.md)
- [Building the Windows installer](background/building-the-installer.md)
