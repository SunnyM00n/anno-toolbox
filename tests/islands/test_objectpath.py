"""A placed object's own path follows its object (``islands.objectpath``): points, tangents and bounds under a move
and a turn."""

import math
import struct

import pytest

from annotoolbox.formats import filedb
from annotoolbox.islands import objectpath


def vector(name: str, *values: float) -> filedb.SAttrib:
    return filedb.SAttrib(name, struct.pack("<3f", *values))


def read(tag: filedb.STag, name: str) -> tuple:
    return struct.unpack("<3f", tag.find(name).data)


def placed(points, bounds=None) -> filedb.STag:
    curve = filedb.STag(
        "BezierCurve",
        [
            filedb.STag("Point", [vector("p", *p), vector("i", 1.0, 0.0, 0.0), vector("o", 0.0, 0.0, 2.0)])
            for p in points
        ],
    )
    path = filedb.STag("Path", [curve])
    if bounds:
        path.children += [vector("Minimum", *bounds[0]), vector("Maximum", *bounds[1])]
    return filedb.STag("Object", [filedb.STag("BezierPath", [path])])


def points(object_tag: filedb.STag) -> list:
    return [read(tag, "p") for tag in object_tag.path("BezierPath/Path/BezierCurve").children]


def approx(values):
    return pytest.approx(values, abs=1e-5)


def test_a_move_takes_points_and_tight_bounds_along():
    got = placed([(10, 1, 10), (14, 1, 12)], ((10, 1, 10), (14, 1, 12)))
    objectpath.follow(got, (10, 1, 10), (20, 3, 30), 0.0)
    assert points(got)[0] == approx((20, 3, 30)) and points(got)[1] == approx((24, 3, 32))
    path = got.path("BezierPath/Path")
    assert read(path, "Minimum") == approx((20, 3, 30)) and read(path, "Maximum") == approx((24, 3, 32))
    assert read(path.find("BezierCurve").children[0], "i") == approx((1, 0, 0))  # a move leaves the tangents


def test_a_turn_goes_the_other_way_to_the_direction_and_turns_the_tangents():
    got = placed([(10, 0, 10), (12, 0, 10)], ((10, 0, 10), (12, 0, 10)))
    objectpath.follow(got, (10, 0, 10), (10, 0, 10), math.pi / 2)
    assert points(got)[1] == approx((10, 0, 12))  # Direction is the turn's negative
    tag = got.path("BezierPath/Path/BezierCurve").children[0]
    assert read(tag, "i") == approx((0, 0, 1)) and read(tag, "o") == approx((-2, 0, 0))
    assert read(got.path("BezierPath/Path"), "Maximum") == approx((10, 0, 12))


def test_bounds_with_slack_of_their_own_keep_it():
    got = placed([(0, 0, 0), (2, 0, 0)], ((-1, 0, -1), (3, 0, 1)))
    objectpath.follow(got, (0, 0, 0), (0, 0, 0), math.pi / 2)
    path = got.path("BezierPath/Path")
    assert read(path, "Minimum") == approx((-1, 0, -1)) and read(path, "Maximum") == approx((1, 0, 3))


def test_a_path_without_bounds_gets_none():
    got = placed([(0, 0, 0)])
    objectpath.follow(got, (0, 0, 0), (1, 0, 1), 0.0)
    assert points(got) == [(1.0, 0.0, 1.0)] and got.path("BezierPath/Path").find("Minimum") is None


@pytest.mark.parametrize(
    "object_tag",
    [
        filedb.STag("Object", []),
        filedb.STag("Object", [filedb.STag("BezierPath", [filedb.STag("Path", [])])]),
        filedb.STag("Object", [filedb.STag("BezierPath", [filedb.STag("Path", [filedb.STag("BezierCurve", [])])])]),
        filedb.STag("Object", [filedb.STag("BezierPath", [filedb.STag("Path", [filedb.STag("BezierCurve", [
            filedb.STag("Point", [])])])])]),
    ],
    ids=["no path", "no curve", "empty curve", "point without position"],
)  # fmt: skip
def test_an_object_without_a_path_is_left_alone(object_tag):
    before = repr(object_tag)
    objectpath.follow(object_tag, (0, 0, 0), (5, 5, 5), 1.0)
    assert repr(object_tag) == before
