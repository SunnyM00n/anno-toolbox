"""The model view's camera moves (docs/apps/viewer.md, "The 3D view"): Frame keeps the angle, Reset view takes the
usual one, a double-click turns about the part under it, the presets turn to a side; the entries of the View menu."""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QMenu

from annotoolbox.modelkit.modelcamera import CModelCamera
from annotoolbox.modelkit.widgets import modelview, viewactions
from annotoolbox.suite.shell import centralmenu

BOX = (np.array([0, 0, 0], "f4"), np.array([2, 4, 2], "f4"))


def test_frame_fits_the_box_at_the_usual_angle_or_keeps_the_one_the_camera_has():
    camera = CModelCamera((0, 0, 0), 5.0)
    camera.look_from("top")
    camera.frame(*BOX, keep_angle=True)
    assert math.degrees(camera.m_pitch_rad) == pytest.approx(88) and list(camera.m_target) == [1, 2, 1]
    camera.frame(*BOX)  # Reset view
    assert (math.degrees(camera.m_yaw_rad), math.degrees(camera.m_pitch_rad)) == pytest.approx((-145, 25))


def test_each_preset_turns_to_its_side_about_the_same_pivot_and_distance():
    camera = CModelCamera((1, 2, 3), 7.0)
    for name, (yaw, pitch) in CModelCamera.PRESETS.items():
        camera.look_from(name)
        assert (math.degrees(camera.m_yaw_rad), math.degrees(camera.m_pitch_rad)) == pytest.approx((yaw, pitch))
        assert list(camera.m_target) == [1, 2, 3] and camera.m_distance_m == 7.0
    camera.look_from("front")
    assert camera.eye()[2] > camera.m_target[2]  # the front: the camera stands on +z, looking back at the pivot


def fake_view(boxes: dict, picked: str):
    framed = []
    view = SimpleNamespace(
        m_camera=CModelCamera((0, 0, 0), 5.0),
        m_renderer=SimpleNamespace(m_part_boxes=boxes),
        pick_at=lambda x, y: picked,
        frame_model=lambda keep_angle=False: framed.append(keep_angle),
        update=lambda: None,
    )
    return view, framed


def test_a_double_click_turns_about_the_part_under_it_and_on_nothing_frames_the_model():
    on_part, framed = fake_view({"Models/0": (np.array([4, 0, 0], "f4"), np.array([6, 2, 2], "f4"))}, "Models/0")
    assert modelview._CControls.pivot_at(on_part, 10, 10) is True
    assert list(on_part.m_camera.m_target) == [5, 1, 1] and framed == []  # the pivot moved, the view did not refit
    empty, framed = fake_view({}, "")
    assert modelview._CControls.pivot_at(empty, 10, 10) is False and framed == [True]  # keeps the angle
    unknown, framed = fake_view({}, "Models/9")  # a part with no box (nothing drawn of it)
    assert modelview._CControls.pivot_at(unknown, 10, 10) is False and framed == [True]


def test_the_view_menu_gets_the_presets_and_a_reset_view_that_sits_on_the_command_bar(qt):
    view, framed = fake_view({}, "")
    view.look_from = lambda name: framed.append(name)
    menu = QMenu()
    looks, reset_entry = viewactions.add_camera_actions(menu, lambda: view)
    centralmenu.on_bar(reset_entry, 3, "reset")
    presets = next(a.menu() for a in menu.actions() if a.menu() is not None)
    assert [a.text() for a in presets.actions()] == ["Front", "Back", "Left", "Right", "Top"]
    for action in presets.actions():
        action.trigger()
    reset = next(a for a in menu.actions() if a.menu() is None)
    reset.trigger()
    assert framed == ["front", "back", "left", "right", "top", False]  # Reset view: the usual angle
    assert (reset.property(centralmenu.BAR_PLACE), reset.property(centralmenu.BAR_ICON)) == (3, "reset")
