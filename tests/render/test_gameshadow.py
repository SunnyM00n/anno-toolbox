"""The sun shadow's stored sample table."""

from __future__ import annotations

import numpy as np
import pytest


def test_the_stored_sample_table_is_the_poisson_disc_it_was_made_from():
    """``SAMPLES`` replaces a 50 ms computation at every import: it must stay what ``poisson_disc()`` gives."""
    pytest.importorskip("PySide6")
    from annotoolbox.render import gameshadow

    made = gameshadow.poisson_disc()
    assert gameshadow.SAMPLES.shape == made.shape == (16, 2)
    assert np.array_equal(gameshadow.SAMPLES, made)
    assert (np.linalg.norm(gameshadow.SAMPLES, axis=1) <= 1).all()
