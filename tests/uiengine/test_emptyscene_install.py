"""The note for a scene that draws nothing at rest, against Anno 117's own scenes (placing all 195 found 30 that draw
nothing with the samples filled and the baseline on; 29 read what the game fills at run time and say so, one holds no
binding at all and says nothing; none of the other 165 says it)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from tests.fakes import INSTALL_VARS, installed

from annotoolbox.infra.i18n import tr
from annotoolbox.sources import gametree
from annotoolbox.uiengine import baseline, layout, uifiles, viewmodels

pytestmark = pytest.mark.skipif(installed("anno117") is None, reason="needs the installed Anno 117 (ANNO117_DIR)")

EMPTY = (
    "activetradescene cinematicoverlayscene contextmenuscene desyncscene iconinfolayerscene ls_characternotificationscene "
    "minimapa7scene multiscreenareascene notificationsscene objectmenukontorwarehousescene objectmenumonumentscene "
    "objectmenuproductionscene objectmenushipyardscene objectmenutraderscene omshipscene omshipyardscene omtroopscene "
    "omunitscene onscreenareaproductivityscene onscreenbubblescene onscreenevacuationscene onscreenprogressscene "
    "onscreentakeoverbannerscene profileselectionscene provinceselectionscene resourcebarscene sessionscene "
    "subtitlesscene transfergoodsmenuscene watermarkscene"
).split()
NO_BINDINGS = "omshipscene"  # an empty file: nothing in it is filled by the game
SHOWING = ("achievementsscene", "mainmenuscene", "loadingscreenscene", "titlescene")  # scenes that draw something


def _frame(files: uifiles.CUiFiles, key: str) -> layout.SFrame:
    samples = viewmodels.CSamples()
    samples.m_should_fill = True
    ctx = layout.CContext(files, samples)
    ctx.m_baseline = baseline.shipped().for_install(files)
    return layout.place(key, files.root(key), ctx)


def test_the_shipped_scenes_that_draw_nothing_say_the_game_fills_them_and_one_that_draws_something_does_not():
    files = uifiles.CUiFiles(gametree.open_game("anno117", Path(os.environ[INSTALL_VARS["anno117"]])))
    note = tr("ui.filled_at_run_time")
    scenes = {entry.key for entry in files.of_kind("SC")}
    assert set(EMPTY) <= scenes
    for key in EMPTY:
        frame = _frame(files, key)
        assert not frame.items, key
        assert (note in frame.notes) == (key != NO_BINDINGS), key
    for key in [name for name in SHOWING if name in scenes] or sorted(scenes - set(EMPTY))[:5]:
        frame = _frame(files, key)
        assert frame.items and note not in frame.notes, key
