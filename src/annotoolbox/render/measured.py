"""The renderer's measured values [M]: numbers chosen by eye or against a look, none of them proof. Code reads one with
``value(name)``; each entry names where it was set and the open question whose answer removes it.

Start at ``ENTRIES``. ``without(name)`` gives a run without a value, where the record has another way (its
neutral); a value built into a text or a block as the module loads has none (``NO_SWITCH``).
"""

from __future__ import annotations

from ..infra.measuredrecord import NO_SWITCH, CRegistry, SMeasuredRecord

NO_BUILD = "none (not read off a game build)"


def _entry(
    ident: str, number: object, source: str, date: str, question: str, neutral: object = NO_SWITCH
) -> SMeasuredRecord:
    """A record of the renderer, none read off a game build."""
    return SMeasuredRecord(ident, number, neutral, source, date, question, NO_BUILD)


# cbInlandWaterGlobal's lava members and cLavaTimer; the timer high, so that the lava stands fully spread
_LAVA = {
    "cLavaTimer": 1.0e5, "cLavaNoiseScale": 0.3, "cLavaNoiseDistortion": 0.6, "cLavaNoiseDetail": 6.0,
    "cLavaNoiseRoughness": 0.5, "cLavaNoiseFactor": 2.0, "cLavaNoiseOffset": 0.3, "cLavaNoiseSpeedOffsetFactor": 0.3,
    "cLavaSpeedMult": 0.1, "cLavaNormalStrength": 0.5, "cLavaBrightness": 3.0, "cLavaStoneAlbedo": 0.04,
    "cLavaSpreadSpeed": 10.0, "cLavaDisplacement": 0.3, "cLavaDisplacementDetail": 4.0,
    "cLavaDisplacementMidlevel": 0.0, "cLavaNoiseDispMax": 0.5, "cLavaNoiseDispMin": -0.5, "cLavaNoiseStoneClamp": 0.6,
    "cLavaNoiseLavaClamp": 0.0, "cLavaColorTemperatureFactor": 0.4, "cLavaGlowTint": [1.0, 1.0, 1.0],
    "cLavaGloss": 0.5, "cLavaStoneGloss": 0.2, "cLavaSlowCompress": 0.5, "cLavaSlowBend": 0.01, "cLavaSpeedOff": 0.0,
}  # fmt: skip

_RECORDS = (
    _entry(
        "lava",
        _LAVA,
        "set by eye against the lava shader's own ranges; no game file holds them: the shipped shader source declares "
        "the block's members without initial values (probed 2026-12-08, update 3.0.1)",
        "2026-11",
        "what does 117 write into cbInlandWaterGlobal and cLavaTimer at run time?",
    ),
    _entry(
        "caustics_strength",
        0.12,
        "the editor's procedural light patterns, set by eye in place of the mean of 2070's caustics texture",
        "2026-11",
        "the mean of 2070's caustics texture, or sample the texture as its shader does",
    ),
    _entry(
        "night_1800",
        0.15,
        "the viewer's night with 1800's shaders: the day's light scaled, set by eye",
        "2026-11",
        "bind SpecularCubePath2/DiffuseCubePath2 at night (and USE_COMPLEX_LIGHTING?), then read the night from the graph",
        neutral=1.0,  # the day as it is
    ),
    _entry(
        "grass_far",
        220.0,
        "chosen by eye: grass is specks farther from the camera's pivot",
        "2026-11",
        "the QualityLevel records' fade distance multipliers and the grass configs' fade distances",
        neutral=float("inf"),  # no grass cut
    ),
)
ENTRIES: dict[str, SMeasuredRecord] = {entry.ident: entry for entry in _RECORDS}
g_registry = CRegistry(_RECORDS)
value, off, without, reset = g_registry.value, g_registry.off, g_registry.without, g_registry.reset
