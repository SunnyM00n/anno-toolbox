"""The UI editor tests' fixtures."""

from __future__ import annotations

import pytest

from annotoolbox.suite import livelink


@pytest.fixture
def no_link_left():
    """The link a test hands the editor is dropped again after it."""
    yield
    livelink.reset()
