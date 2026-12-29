"""Fixtures of the render tests."""

from __future__ import annotations

import pytest

from annotoolbox.render import nativegpu


@pytest.fixture(autouse=True)
def _forget_native_devices_of_the_test():
    """A device a test made for itself (``own_device``) is held by the sampler cache until it is forgotten: the
    workers would otherwise keep every such device of the run in memory."""
    yield
    nativegpu.forget_unattached()
