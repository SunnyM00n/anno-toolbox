"""The incident system of the reference sheet: fire, unrest, disease and tremors, their infections, the institutions that
resolve them and the volcano that drives the tremors (the worked example of docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "incidents",
        "incidents",
        "Incidents (fire, unrest, disease, tremors), the infections they spread, the city institutions that resolve them "
        "and the volcano's phases",
        features=(
            SSelector("GeneralIncidentConfiguration"),
            SSelector("FireIncident"),
            SSelector("RiotIncident"),
            SSelector("IllnessIncident"),
            SSelector("TremoreIncident"),
            SSelector("IncidentInfection"),
            SSelector("IncidentCounterMeasure"),
            SSelector("IncidentResolverUnit"),
            SSelector("IncidentResolverFeedbackObject"),
            SSelector("StandaloneIncidentEffectConfiguration"),
            SSelector("VolcanoEruptionManagerBalancing"),
            SSelector("VolcanoPhase"),
        ),
        tags=(
            "IncidentInfectable",
            "IncidentResolver",
            "IncidentInfectableUpgrade",
            "IncidentEffectConfiguration",
            "IncidentParticipantConfig",
            "ResolverResolveDurationUpgrade",
            "Tremors",
        ),
        lua=(r"Incident", r"Volcano"),
        kinds=("building-institution",),
        facts=(
            "An incident is an asset of one of four templates: FireIncident, RiotIncident (unrest), IllnessIncident"
            " (disease) and TremoreIncident (tremors); a name pattern such as 'Fire Roman Any Miniscule' tells its size and"
            " where it strikes.",
            "A building takes part through its IncidentInfectable block (heat values per incident kind, a destruction"
            " score, the tremor numbers); a buff changes it through IncidentInfectableUpgrade.",
            "A city institution resolves incidents through its IncidentResolver block (the resolvable category, the"
            " resolver unit, the unit count, the range and the durations); the unit is an IncidentResolverUnit asset. The"
            " CityInstitutionBuilding template has no IncidentResolver default, so a new institution must write the block.",
            "An infection (IncidentInfection) is what an incident leaves on a building: its damage, its removal interval, the"
            " effects it spawns and the upgrades it applies; there are eight of them.",
            "The volcano is VolcanoEruptionManagerBalancing with VolcanoPhase assets (inactive, prelude, eruption); its"
            " tremors are TremoreIncident assets.",
        ),
    ),
)
