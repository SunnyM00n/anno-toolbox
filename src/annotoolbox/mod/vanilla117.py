"""117's own singleton assets that mods reference by GUID: the money product, the balancing assets and the Default map
type. One table, so a game update retargets one place; every value is a GUID of the installed build (3.0.2).
"""

from __future__ import annotations

MONEY = 1010017  # the money product: a cost and an upkeep are amounts of it, and its key in a participant's storage
DIFFICULTY_BALANCING = 2002450  # DifficultyBalancing: presets, start goods and ships, the setup's map type list
MAP_TYPE_DEFAULT = 43182  # MapType Default: our map types are added beside it
ECONOMY_FEATURE = 1010000  # EconomyFeature7: the economy's balancing (land tax, saturation)
MESH_GRAPH_BALANCING = 43985  # MeshGraphBalancing: the bridge lengths of every street of a game
UI_POPULATION = 32744  # UIConfigPopulation: the levels the population panel shows
