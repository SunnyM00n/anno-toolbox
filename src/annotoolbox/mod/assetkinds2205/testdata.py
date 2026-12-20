"""The developer leftovers of 2205's asset sheet: test objects, test templates and the error assets of the start."""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "testdata"

KINDS = (
    kind(
        "test-object",
        AREA,
        "a dummy or test object and a test vehicle of the developers",
        "DummyDrfiter",
        "DummyObject",
        "DummyObject2",
        "DummySequenceAsset",
        "SequenceAsset",
        "TestData_Prop",
        "TestData_Simple",
        "TestAttackerTemplate",
        "TestExploderTemplate",
        "FollowSplineObject",
    ),
    kind("test-error", AREA, "an error the start reports, critical or not", "CriticalError", "NonCriticalError"),
)
