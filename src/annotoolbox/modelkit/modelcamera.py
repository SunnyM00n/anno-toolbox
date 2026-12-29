"""The model view's orbit camera (no Qt): the island view's camera for models of a few units, with Frame, the view
presets and the pivot. ``modelrender`` draws with it and ``widgets.modelview`` moves it with the mouse."""

from __future__ import annotations

import math

import numpy as np

from ..render.camera import COrbitCamera, perspective


class CModelCamera(COrbitCamera):
    """The island view's orbit camera, for models of a few units: closer, and a far plane by the distance."""

    MIN_DISTANCE = 0.05
    PAN_NEAR = 0.0
    PRESETS = {  # the view's axes: the camera on +z looks at the front; degrees of yaw and pitch
        "front": (0, 0), "back": (180, 0), "left": (-90, 0), "right": (90, 0), "top": (0, 88),
    }  # fmt: skip

    def planes(self) -> tuple[float, float]:
        """The near and far plane."""
        return max(0.005, self.m_distance_m / 200), self.m_distance_m * 40 + 10

    def proj(self, aspect: float) -> np.ndarray:
        return perspective(self.m_fov_rad, aspect, *self.planes())

    def zoom(self, steps: float, towards=None) -> None:
        self.m_distance_m = min(500.0, max(self.MIN_DISTANCE, self.m_distance_m * 0.88**steps))

    def frame(self, min_bounds: np.ndarray, max_bounds: np.ndarray, keep_angle: bool = False) -> None:
        """Look at a box (view space) from where it fills the view, at the usual angle (``keep_angle``: the one the
        camera has)."""
        self.m_target = ((min_bounds + max_bounds) / 2).astype("f4")
        radius = max(float(np.linalg.norm(max_bounds - min_bounds)) / 2, 0.05)
        self.m_distance_m = radius / math.sin(self.m_fov_rad / 2) * 1.1
        if not keep_angle:
            self.m_yaw_rad, self.m_pitch_rad = math.radians(-145), math.radians(25)

    def look_from(self, name: str) -> None:
        """Turn to a view preset (``PRESETS``) about the same pivot and distance."""
        yaw_deg, pitch_deg = self.PRESETS[name]
        self.m_yaw_rad, self.m_pitch_rad = math.radians(yaw_deg), math.radians(pitch_deg)

    def pivot_on(self, min_bounds: np.ndarray, max_bounds: np.ndarray) -> None:
        """Turn about the centre of a box from now on; the distance and angle stay, so the box comes to the middle."""
        self.m_target = ((min_bounds + max_bounds) / 2).astype("f4")
