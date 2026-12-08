"""The views' own budgets [O]: what a quality level sets where the game's value is not known or does not fit a view
that zooms over a whole island, and the particle layer's bounds, which the game's settings do not set. The game's own
values per level are ``render.quality``'s.

``render.quality.derive`` and ``render.particledraw`` read them (quality.md "The plan").
"""

from __future__ import annotations

INFINITE = 1e9
# per Shadow level: (cascades, the atlas's side); the game's atlas size per level could not be read (2026-12-08)
SHADOW = ((2, 2048), (3, 2048), (4, 2048), (4, 4096), (4, 4096))
TERRAIN_BAKE = (128, 256, 256)  # per Terrain level: the bake's texels a node; tessellated from level 1
# per ViewDistance level, objects farther are not drawn: the game's few hundred metres would empty an island seen whole
VIEW_DISTANCE = (900.0, 1600.0, 3000.0, 6000.0, INFINITE)
PARTICLES = (8_000, 14_000, 20_000, 30_000, 40_000)  # per Object level: the particle quads a frame draws
CLOTH = (8, 16, 24, 48, 64)  # per Object level: the cloths simulated at once
PARTICLE_RANGE = 260.0  # world units from the camera beyond which a model's effects are not drawn
PARTICLE_INSTANCES = 400  # the instances of one model whose effects draw, at most
PARTICLE_REACH = 14.0  # how far particles stray from their model's origin, for the view test
