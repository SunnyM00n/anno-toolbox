"""The main colour axis of each 4x4 block, which the BC1 and the simple BC7 encoder place their end points on."""

from __future__ import annotations

import numpy as np

COLLAPSED = 1e-6  # the first step's size, against the covariance's trace, under which the start was across the axis


def principal_axis(texels: np.ndarray) -> np.ndarray:
    """Each block's main axis (``(n, channels)``) of ``(n, 16, channels)`` texels: power iteration on the covariance,
    started on the bounding diagonal. Where the diagonal stands across the true axis (two channels running
    opposite, a red/green swap, a bevel's normal) the first step is nothing and the block would collapse to one colour:
    those start on the covariance's strongest column instead."""
    centred = texels - texels.mean(axis=1, keepdims=True)
    covariance = np.einsum("nti,ntj->nij", centred, centred)
    axis = texels.max(axis=1) - texels.min(axis=1) + 1e-3
    first = np.einsum("nij,nj->ni", covariance, axis)
    trace = np.trace(covariance, axis1=1, axis2=2)
    across = np.linalg.norm(first, axis=1) <= COLLAPSED * trace * np.linalg.norm(axis, axis=1)
    if across.any():
        columns = covariance[across]
        strongest = np.linalg.norm(columns, axis=1).argmax(axis=1)
        axis[across] = columns[np.arange(len(columns)), :, strongest]
    for _ in range(4):
        axis = np.einsum("nij,nj->ni", covariance, axis)
        axis /= np.linalg.norm(axis, axis=1, keepdims=True) + 1e-12
    return axis
