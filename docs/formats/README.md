# File formats

The Toolbox reads and writes the files these pages describe. Each page explains what a file holds and how the games read
it. The apps that work on the files have their own [guides](../README.md#the-apps).

## Interface and fonts

- [`phoenix-scene-format.md`](phoenix-scene-format.md): Anno 117's and Anno 1800's Phoenix UI files, with
  `phoenix-schema.json` and `phoenix-schema-1800.json`.
- [`slug-font-format.md`](slug-font-format.md): the glyph data of 117's fonts.
- [`anno2205-ui-format.md`](anno2205-ui-format.md), [`anno2205-fire-movie-format.md`](anno2205-fire-movie-format.md) and
  [`anno2205-fire-runtime.md`](anno2205-fire-runtime.md): 2205's interface movies and how they run.

## Scripts and data the game declares

- [`lua-api.md`](lua-api.md): Anno 117's Lua interface, with every class, field and method in `lua-api.json`.
- [`enums-117.md`](enums-117.md): every enum of Anno 117, with the same data in `enums-117.json`.
- [`csl.md`](csl.md): Anno 2070's `.csl` scripts.

## Models, archives and saves

- [`rdm.md`](rdm.md) and [`granny.md`](granny.md): the model files.
- [`rda-format.md`](rda-format.md), [`archive-map.md`](archive-map.md) and [`filedb.md`](filedb.md): archives and the
  file database.
- [`save-format.md`](save-format.md) and [`save-emperor.md`](save-emperor.md): saves.
- [`setup-factory.md`](setup-factory.md): Setup Factory 8 and 9 installers, which a community mod can ship as.

## Islands and worlds

- [`map-and-world-files.md`](map-and-world-files.md): where each game keeps its maps and worlds, and how they are loaded.
- [`anno2205-map-format.md`](anno2205-map-format.md), [`anno1404-world-format.md`](anno1404-world-format.md) and
  [`anno1701-world-format.md`](anno1701-world-format.md).
- [`anno1701-property-ini.md`](anno1701-property-ini.md) and [`anno1701-effects.md`](anno1701-effects.md).

## Marks

Where a page marks a statement, the marks mean: **[F]** read from a file of the game; **[R]** the game's rule, not yet
seen in a run; **[I]** inferred or chosen by the Toolbox; **[open]** not known yet. An unmarked statement was read from
the files.

Next: [Rendering quality](../background/rendering-quality.md). See also: [the documents' map](../README.md).
