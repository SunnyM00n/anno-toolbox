# The Models app: a user's guide

The Models app holds three tools for a game's models and effects in one place: **View** (the asset viewer), **Objects**
(the model config builder) and **Particles** (the effect editor). One entry on the left rail opens it; the tabs on
top switch between the three.

## The three modes

| Mode | What it is for | Guide |
|---|---|---|
| View | Look at any game's models, textures and animations; export them | [`viewer.md`](viewer.md) |
| Objects | Build and edit an object's config: models, materials, sequences | [`object-builder.md`](object-builder.md) |
| Particles | Edit and play a particle effect | [`particle-editor.md`](particle-editor.md) |

Each mode keeps its own layout, its last file and its settings. The Models app opens on the mode you used last. The
older names still work: `--app viewer`, `--app objects` and `--app particles` on the command line, and the "Open in
Viewer" and "Edit in object builder" entries of the other apps each lead to their mode.

## The game

The game you select in the Toolbox is the game all three modes show. Selecting a game in one mode opens it in the
others. If a mode holds unsaved changes, the Toolbox asks once before the game changes, and Cancel leaves every mode as
it was.

## Switching modes

Click a tab, or use Window > Show View, Show Objects or Show Particles (also in the command palette). Closing the
window asks about unsaved changes in every mode.

Next: [The asset viewer](viewer.md). See also: [The Objects app](object-builder.md), [The Particles app](particle-editor.md).
