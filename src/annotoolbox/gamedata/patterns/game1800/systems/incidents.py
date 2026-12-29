"""The incidents and notifications systems the games share: fire, riot, illness and explosion, their resolvers, and
the notices the player is shown (docs/system-patterns-1800.md, "The shared systems"). Nothing here was run in the
game."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "incidents",
        "incidents",
        "Incidents: the incident configurations, the resolvers and the blocks that make a building infectable",
        features=(
            SSelector("GeneralIncidentConfiguration"),
            SSelector("FireIncident"),
            SSelector("RiotIncident"),
            SSelector("IllnessIncident"),
            SSelector("ArcticIllnessIncident"),
            SSelector("ExplosionIncident"),
            SSelector("IncidentCommunication"),
            SSelector("IncidentResolverUnit"),
            SSelector("IncidentResolverFeedbackObject"),
            SSelector("StandaloneIncidentEffectConfiguration"),
            SSelector("ResolveActionCost"),
            SSelector("IncidentOverlayConfig"),
            SSelector("Festival"),
            SSelector("QuestObjectInfectable"),
        ),
        tags=(
            "IncidentInfectable",
            "IncidentInfectableUpgrade",
            "IncidentInfluencerUpgrade",
            "IncidentInfluencer",
            "IncidentResolver",
            "ResolverUnit",
            "Infectable",
        ),
        kinds=("incident-incident", "incident-config"),
        facts=(
            "1800 has one asset of each incident kind (FireIncident, RiotIncident, IllnessIncident, ArcticIllnessIncident,"
            " ExplosionIncident). What can catch one is a block on the building"
            " (IncidentInfectable, 424 assets) that upgrades change.",
            "A resolver is a building (IncidentResolver) or a unit (IncidentResolverUnit); festivals are an incident asset"
            " (Festival) here, not a system of their own.",
        ),
    ),
    SSystem(
        "notifications",
        "notifications",
        "Notifications: the notices, the character and side messages, their priorities and filters",
        features=(
            SSelector("Notification"),
            SSelector("LockableNotification"),
            SSelector("NotificationConfiguration"),
            SSelector("RuinNotificationFeature"),
        ),
        ui_features=(
            SSelector("SideNotificationScene"),
            SSelector("SideNotificationsArchiveScene"),
            SSelector("CharacterNotificationScene"),
            SSelector("ChatNotificationScene"),
            SSelector("OnScreenTextScene"),
        ),
        tags=(
            "NotificationText",
            "CharacterNotification",
            "SideNotification",
            "NotificationPriority",
            "NotificationType",
            "MessageTriggers",
            "NotificationFilter",
        ),
        kinds=("ui-notification",),
        facts=(
            "A notice is a Notification asset (235; 14 are lockable) with a text, a type and a priority; a character message"
            " and a side message are blocks on other assets (CharacterNotification, SideNotification) that name the text to"
            " show.",
        ),
    ),
)
