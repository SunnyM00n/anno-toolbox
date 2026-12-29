"""``suite.widgets.docktypes``: the dock plan of each app type, no Qt."""

from __future__ import annotations

import pytest

from annotoolbox.suite.apps import apps
from annotoolbox.suite.widgets import docktypes


def test_every_role_stands_in_one_region_only():
    for kind, plan in docktypes.PLANS.items():
        assert len(set(plan.roles())) == len(plan.roles()), kind


def test_the_regions_follow_the_design_per_type():
    viewport, data, manager = (
        docktypes.plan_of(kind) for kind in (docktypes.VIEWPORT, docktypes.DATA, docktypes.MANAGER)
    )
    assert viewport.bottom == ("problems", "output", "history", "timeline") and viewport.right == ("inspector",)
    assert data.left == ("browser",) and "details" in data.right and "timeline" not in data.roles()
    assert manager.right == () and manager.bottom == ("output", "problems")


def test_a_role_belongs_to_its_region_and_an_unknown_one_is_refused():
    assert docktypes.region_of(docktypes.VIEWPORT, "outline") == docktypes.LEFT
    assert docktypes.region_of(docktypes.DATA, "problems") == docktypes.BOTTOM
    with pytest.raises(ValueError, match="no dock of a manager app"):
        docktypes.region_of(docktypes.MANAGER, "inspector")
    with pytest.raises(ValueError, match="no dock type"):
        docktypes.plan_of("wizard")
    with pytest.raises(ValueError, match="none of"):
        docktypes.plan_of(docktypes.DATA).in_region("centre")


def test_every_app_of_the_toolbox_has_a_type_and_an_unknown_app_is_a_data_editor():
    keys = {app.key for app in apps.available() if app.key in docktypes.APP_TYPES or not app.key.startswith("file:")}
    assert not keys - set(docktypes.APP_TYPES) - {"link"}, keys - set(docktypes.APP_TYPES)
    assert set(docktypes.APP_TYPES.values()) == set(docktypes.PLANS)
    assert docktypes.type_of("islands") == docktypes.VIEWPORT and docktypes.type_of("someone-elses") == docktypes.DATA
