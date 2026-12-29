"""Which docks an app has and where they stand, by the app's type (no Qt): viewport editors, data editors and
managers each get the same regions, so a person finds the Inspector or the Problems panel in the same place in every app.

``type_of(app)`` is the type of an app by its key, ``plan_of(kind)`` its docks by region, ``region_of(kind, role)`` the
region one dock stands in. ``docklayout.arrange_kit`` puts the docks there. docs/tool-suite.md, "The kept dock layout".
"""

from __future__ import annotations

from dataclasses import dataclass

VIEWPORT = "viewport"
DATA = "data"
MANAGER = "manager"
LEFT = "left"  # the centre is the app's document, never a dock
RIGHT = "right"
BOTTOM = "bottom"
REGIONS = (LEFT, RIGHT, BOTTOM)

FILES = "files"
OUTLINE = "outline"
BROWSER = "browser"
LIST = "list"
INSPECTOR = "inspector"
DETAILS = "details"
PROBLEMS = "problems"
OUTPUT = "output"
HISTORY = "history"
TIMELINE = "timeline"


@dataclass(frozen=True)
class SDockPlan:
    """The docks of one app type by region, each in the order of its tabs (the first is in front)."""

    left: tuple[str, ...] = ()
    right: tuple[str, ...] = ()
    bottom: tuple[str, ...] = ()  # folded: closed to its tab strip until a tab is clicked

    def roles(self) -> tuple[str, ...]:
        return (*self.left, *self.right, *self.bottom)

    def in_region(self, region: str) -> tuple[str, ...]:
        if region not in REGIONS:
            raise ValueError(f"{region!r} is none of {', '.join(REGIONS)}")
        return getattr(self, region)


PLANS = {
    VIEWPORT: SDockPlan((FILES, OUTLINE), (INSPECTOR,), (PROBLEMS, OUTPUT, HISTORY, TIMELINE)),
    DATA: SDockPlan((BROWSER,), (DETAILS, INSPECTOR), (PROBLEMS, HISTORY, OUTPUT)),
    MANAGER: SDockPlan((LIST,), (), (OUTPUT, PROBLEMS)),
}

APP_TYPES = {
    "islands": VIEWPORT,
    "objects": VIEWPORT,
    "particles": VIEWPORT,
    "viewer": VIEWPORT,
    "models": VIEWPORT,
    "maps": VIEWPORT,
    "ui": VIEWPORT,
    "assets": DATA,
    "texts": DATA,
    "sound": DATA,
    "saves": DATA,
    "translate": DATA,  # the translation window, an optional app through the app API
    "mods": MANAGER,
    "converter": MANAGER,
}


def type_of(app: str) -> str:
    """The dock type of the app ``app``; an app the Toolbox does not know (one a person added) is a data editor."""
    return APP_TYPES.get(app, DATA)


def plan_of(kind: str) -> SDockPlan:
    if kind not in PLANS:
        raise ValueError(f"{kind!r} is no dock type: {', '.join(PLANS)}")
    return PLANS[kind]


def region_of(kind: str, role: str) -> str:
    """The region the dock ``role`` stands in for an app of type ``kind``."""
    plan = plan_of(kind)
    for region in REGIONS:
        if role in plan.in_region(region):
            return region
    raise ValueError(f"{role!r} is no dock of a {kind} app: {', '.join(plan.roles())}")
