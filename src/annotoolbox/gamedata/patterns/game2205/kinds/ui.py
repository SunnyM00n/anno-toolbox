"""The interface kinds of 2205's asset sheet: the frames (screens), icons, cursors, tips, notifications and feedback.

The screens themselves are Flash movies (docs/formats/anno2205-ui-format.md); these assets name them and the values they
show.
"""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "ui"

KINDS = (
    kind(
        "ui-frame",
        AREA,
        "a screen of the interface: the generated and the named frames and the object menus",
        "GeneratedFrame",
        "EndgameActivationFrame",
        "PopupSharesResultFrame",
        "StrategicViewFrame",
        "InfoBarFrame",
        "WorldMarketFrame",
        "CorporationAchievements",
        "CorporationDifficultySelectionFrame",
        "ObjectmenuCentralTechUnit",
        "ObjectmenuCentralTechUnitReactor",
        "ObjectmenuHQFrame",
        "ObjectmenuLaboratoryFrame",
        "ObjectmenuMonumentFrame",
        "ObjectmenuProductionFrame",
        "ObjectmenuProjectFrame",
        "ObjectmenuResidenceFrame",
    ),
    kind("ui-icon", AREA, "an icon", "Icon"),
    kind("ui-infolayer-icon", AREA, "an icon of the info layer with its tip", "InfoLayerIcon"),
    kind("ui-cursor", AREA, "a mouse cursor", "MouseCursor"),
    kind("ui-minimap-dot", AREA, "a dot of the minimap", "MinimapDot"),
    kind("ui-notification", AREA, "a notification and how it is shown", "NotificationConfiguration"),
    kind("ui-interaction-feedback", AREA, "the feedback of an interaction", "InteractionFeedback"),
    kind("ui-info-tip", AREA, "a tip text of the interface", "InfoTip"),
    kind(
        "ui-feedback",
        AREA,
        "the feedback the world gives: a vehicle, a person, a description, the global parameters",
        "FeedbackVehicle",
        "FeedbackPerson",
        "FeedbackDescription",
        "FeedbackParametersGlobal",
    ),
)
