"""A 4x4 block whose colours run against each other keeps both ends (bc1encode, bc7simple, blockaxis)."""

from __future__ import annotations

import numpy as np

from annotoolbox.models.textures import bc1encode, bc7decode, bc7simple, blockaxis


def _anti_gradient() -> np.ndarray:
    """Red falling as green rises, in steps of 17: the true axis is across the bounding diagonal."""
    return np.array([[255 - 17 * i, 17 * i, 0] for i in range(16)], np.float64)


def test_the_axis_of_a_block_whose_channels_run_opposite_is_found():
    axis = blockaxis.principal_axis(_anti_gradient()[None])[0]
    assert abs(axis[0]) > 0.6 and abs(axis[1]) > 0.6 and abs(axis[0] + axis[1]) < 1e-6 and abs(axis[2]) < 1e-6


def test_a_bc1_block_of_opposite_gradients_keeps_both_ends():
    block = _anti_gradient().astype(np.uint8)[None]
    decoded = bc1encode.decode_blocks(bc1encode.encode_blocks(block))
    assert np.abs(decoded.astype(int) - block.astype(int)).max() < 60  # collapsed to one colour it was 255


def test_a_bc7_block_of_opposite_gradients_keeps_both_ends():
    block = np.zeros((4, 4, 4), np.uint8)
    block[..., :3] = _anti_gradient().reshape(4, 4, 3)
    block[..., 3] = 255
    decoded = bc7decode.decode_blocks(np.frombuffer(bc7simple.encode_level(block), np.uint8).reshape(1, 16))
    assert np.abs(decoded.reshape(16, 4).astype(int) - block.reshape(16, 4).astype(int)).max() < 40  # was 128


def test_a_block_that_runs_one_way_is_unchanged_by_the_fallback():
    ramp = np.array([[i * 16, i * 16, i * 16] for i in range(16)], np.float64)[None]
    axis = blockaxis.principal_axis(ramp)[0]
    assert np.allclose(np.abs(axis), 1 / np.sqrt(3), atol=1e-6)
