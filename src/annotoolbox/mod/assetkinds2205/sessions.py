"""The session kinds of 2205's asset sheet: the sessions of the world (Earth, Moon, the poles, orbit, the meta session), its
regions and sectors and the spawn areas of a session.

2205's economy is kept per session; the meta session holds the corporation-wide goods (docs/reference/asset-patterns.md, "Anno 2205").
"""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "sessions"

KINDS = (
    kind("session-earth", AREA, "an Earth session", "SessionEarth"),
    kind("session-moon", AREA, "a Moon session", "SessionMoon"),
    kind("session-polar", AREA, "an arctic session", "SessionPolar"),
    kind("session-meta", AREA, "the meta session, where the corporation-wide goods live", "SessionMeta"),
    kind("session-orbit", AREA, "the orbit session", "SessionOrbit"),
    kind("session-region", AREA, "a region of the world", "Region"),
    kind("session-sector", AREA, "a sector of a region", "Sector"),
    kind("session-spawn-area", AREA, "a spawn area of a session and the pool of them", "SpawnArea", "SpawnAreaPool"),
    kind(
        "session-marker",
        AREA,
        "a start or trade marker of a session: a dock or an enter and leave point, a start position, a trade route pier",
        "StarterObject Dock Point",
        "StarterObject Enter/Leave Point",
        "StartpositionMarker",
        "TradeRouteFeedbackMarker",
        "TradeRouteFeedbackPier",
    ),
)
