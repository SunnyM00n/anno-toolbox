"""``grannyanim`` and ``grannyglb`` on records of the wrong shape: the readers' own error, never a ``TypeError``."""

import pytest

from annotoolbox.formats import grannyanim, grannyglb
from annotoolbox.formats import grannyread as gr


@pytest.mark.parametrize(
    "root",
    [
        {"Skeletons": [{"Bones": [{"ParentIndex": 0, "Transform": None}]}]},  # a transform that is no record
        {"Skeletons": [{"Bones": [{"ParentIndex": "x", "Transform": {}}]}]},  # a text for a number
        {"Skeletons": 5},  # a number for a list
        {"Skeletons": [{"Bones": [7]}]},  # a number for a record
    ],
)
def test_skeletons_of_the_wrong_shape_are_the_readers_error(root):
    with pytest.raises(gr.CGrannyError, match="read_skeletons"):
        grannyanim.read_skeletons(root)


@pytest.mark.parametrize(
    "root",
    [
        {"Animations": [{"Name": "a", "Duration": "long", "TimeStep": 1.0, "TrackGroups": []}]},
        {"Animations": [{"Name": "a", "Duration": 1.0, "TimeStep": 1.0, "TrackGroups": [7]}]},
        {"Animations": 3},
    ],
)
def test_animations_of_the_wrong_shape_are_the_readers_error(root):
    with pytest.raises(gr.CGrannyError, match="read_animations"):
        grannyanim.read_animations(root)


@pytest.mark.parametrize(
    "curve",
    [5, {"CurveData": 5}, {"CurveData": object()}],  # a number, a number for the data, data without members
)
def test_a_curve_of_the_wrong_shape_is_the_readers_error(curve):
    with pytest.raises(gr.CGrannyError, match="read_curve"):
        grannyanim.read_curve(curve, 3)


def test_a_curve_without_data_is_still_the_identity():
    assert grannyanim.read_curve(None, 3).format == "DaIdentity"
    assert grannyanim.read_curve({"CurveData": None}, 4).format == "DaIdentity"


@pytest.mark.parametrize(
    "root",
    [{"Meshes": 5}, {"Meshes": [{"PrimaryVertexData": 5, "PrimaryTopology": 3}]}, {"Meshes": [7]}],
)
def test_meshes_of_the_wrong_shape_are_the_readers_error(root):
    with pytest.raises(gr.CGrannyError, match="meshes_of"):
        grannyglb.meshes_of(root)


def test_a_file_that_is_not_granny_is_the_readers_error_from_read_meshes():
    with pytest.raises(gr.CGrannyError):
        grannyglb.read_meshes(b"not a granny file")
