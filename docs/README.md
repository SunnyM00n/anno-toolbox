# Anno Toolbox documentation

I built the Anno Toolbox to edit Anno's files in one window: islands, assets, models, interface files, sounds, texts, maps,
saves and mods, each in its own app. These pages show you how to install it, how each app works and how the files
behind it are built. Read them in this order.

## Start here

1. [The Windows installer](start/installer.md): install it, update it, and see what it puts where.
2. [The Toolbox](start/suite.md): the window, the menus, the games, projects, building and installing, and the file
   formats.

## The apps

There is one guide per app, by area.

- Islands: [the Islands app](apps/island-editor.md), with [the view](apps/island-editor-view.md),
  [the tools](apps/island-editor-tools.md), [the full spec](apps/island-editor-spec.md) and
  [islands and modes](apps/island-editor-modes.md); [the Maps app](apps/map-editor.md).
- Assets: [the Assets app](apps/asset-editor.md); [the Texts app](apps/text-editor.md).
- Files: [the Models app](apps/models.md), which holds [the Viewer](apps/viewer.md); [the Objects app](apps/object-builder.md);
  [the Particles app](apps/particle-editor.md); [the Sound app](apps/sound-editor.md).
- Interface: [the UI app](apps/ui-editor.md) and [the Flash interface editor](apps/flash-ui-editor.md);
  [translating the Toolbox](apps/translate.md).
- Mods and saves: [the Mods app](apps/mod-manager.md), [Mod diff (its Compare page)](apps/mod-diff.md),
  [the Saves app](apps/save-editor.md) and [the Converter app](apps/converter-app.md), which builds mods from another
  game's files.

## Guides by task

- [Export game files](guides/exporting.md)
- [Find files that nothing references](guides/references.md)
- [Convert models to glTF and back](guides/rdm-gltf.md)
- [Connect to the running game with the live link](guides/live-link.md)

## Reference

- [The app API](reference/app-api.md): add your own app. The examples are in `examples/`.
- [Asset patterns](reference/asset-patterns.md): what the assets of each game's kinds and systems have in common, and the
  `patterns` command.
- [System patterns](reference/system-patterns.md): each Anno 117 system as a whole, with the assets that belong to it and
  the blocks of other assets that take part.

## File formats

[The index of the formats](formats/README.md) covers interface and fonts, scripts, models, archives, saves, maps and
worlds.

## Background

- [Rendering quality for 117 and 1800](background/rendering-quality.md)
- [Building the Windows installer](background/building-the-installer.md)
- [Updating the Toolbox's apps on their own](background/updating-apps.md): a design
- [Grouping the Gallery by widget type](background/widget-type-grouping.md): a design
