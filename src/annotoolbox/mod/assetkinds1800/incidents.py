"""The incident kinds of 1800's asset sheet: fire, illness, riots and explosions and the units that resolve them
(docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ..patternkind1800 import kind

AREA = "incidents"

KINDS = (
    kind(
        "incident-incident",
        AREA,
        "an incident: fire, illness (and the arctic illness), riot, explosion",
        "FireIncident",
        "IllnessIncident",
        "ArcticIllnessIncident",
        "RiotIncident",
        "ExplosionIncident",
    ),
    kind(
        "incident-config",
        AREA,
        "the communication, the resolver units and the configuration of the incidents",
        "IncidentCommunication",
        "IncidentResolverUnit",
        "GeneralIncidentConfiguration",
        "StandaloneIncidentEffectConfiguration",
        "IncidentOverlayConfig",
    ),
)
