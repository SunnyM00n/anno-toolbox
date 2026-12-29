"""The asset form says which registered GUID range an asset's number falls in (``assetform.range_text``)."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QLabel
from tests.sources.sourcesfakes import asset_game

from annotoolbox.assetedit import assetform
from annotoolbox.gamedata.assets.assetgame import open_game
from annotoolbox.infra.i18n import tr
from annotoolbox.mod.guidrange import SBandTable
from annotoolbox.suite.apps import features


@pytest.fixture
def ranges():
    features.extensions(features.GUID_RANGES)  # the extension package's own ranges first
    existed = features.GUID_RANGES in features._g_points  # the public edition has no point until one registers
    points = features._g_points.setdefault(features.GUID_RANGES, {})
    before = dict(points)
    points.clear()
    yield points
    points.clear()
    points.update(before)
    if not existed:
        del features._g_points[features.GUID_RANGES]


def test_a_number_inside_a_registered_range_names_it_and_one_outside_none(ranges):
    ranges["probe pair"] = (520_000_000, 520_999_999)
    ranges["probe bands"] = SBandTable(first=2_070_000_000, last=2_070_999_999, bands=())
    assert assetform.range_text(520_000_005) == tr(
        "assets.guid_in_range", name="probe pair", lo=520_000_000, hi=520_999_999
    )
    assert "probe bands" in assetform.range_text(2_070_000_001)
    assert assetform.range_text(1234) == ""


def test_the_asset_head_carries_the_range_line(qt, tmp_path, ranges):
    doc = open_game("anno117", asset_game(tmp_path / "117"), tmp_path / "cache").document()
    ranges["probe pair"] = (2000, 2999)
    form = assetform.CAssetForm()
    form.show_asset(doc, 2001)
    heads = [label.text() for label in form.widget().findChildren(QLabel) if label.text().startswith("<b>")]
    assert heads and "probe pair" in heads[0]
    form.show_asset(doc, 1001)
    assert (
        "probe pair" not in [label.text() for label in form.widget().findChildren(QLabel) if "<b>" in label.text()][0]
    )
