"""Particle effects for the 3D view: an effect file as sprites that can be asked for at any time.

``load_rdp`` reads a baked 117 effect; ``load_efc`` runs each emitter of a 2070 effect through the simulation that
bakes it for 117 (``models.particles.particlebake2070``), so both games' effects play from the same kind of record: every
particle is alive for a range of ticks of a looping strip. ``SEffect.at`` gives the particles alive at a time as
arrays in the effect's own space; the view turns them into quads (``render.particledraw``).
docs/apps/island-editor-view.md "Particle effects".
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from ..formats.rdp117 import (
    ANGLE_STEPS,
    FRAME_TIME_MS,
    POSITION_RANGE,
    SBakedParticle,
    SRdpMaterial,
    parse_rdp,
    texture_file,
)
from ..models.particles import particlebake2070
from ..models.particles.particles2070 import parse_efc

FIXED, CAMERA, UPRIGHT = 0, 1, 2  # an .rdp material's ViewAligned: through the matrix, facing the camera, upright


@dataclass
class SSprites:
    """The particles alive at one moment, in the effect's space: ``size`` is (width, depth, height) in metres,
    ``rotation`` the angles about x, y, z in radians, ``color`` rgba 0..1, ``material`` the index in
    ``SEffect.materials`` and ``life`` how far through its life each particle is (0..1)."""

    position: np.ndarray
    size: np.ndarray
    rotation: np.ndarray
    color: np.ndarray
    material: np.ndarray
    life: np.ndarray

    def __len__(self) -> int:
        return len(self.position)


@dataclass
class SEffect:
    """One baked emitter (or an ``.rdp``'s whole set of particles): ``start``, ``count`` and ``first`` give for
    every particle the tick it is born on, how many ticks it lives and where its ticks begin in the track arrays.
    ``texture`` is the file all materials show unless one names its own (``material_textures``)."""

    name: str
    texture: str
    materials: list[SRdpMaterial]
    frame_count: int
    frame_ms: float
    is_looped: bool
    start: np.ndarray
    count: np.ndarray
    first: np.ndarray
    particle_material: np.ndarray
    position: np.ndarray
    size: np.ndarray
    rotation: np.ndarray
    color: np.ndarray
    material_textures: list[str] = field(default_factory=list)
    is_lighting: bool = False  # an .rdp's header: lit by the sun, shaded from the effect's centre, drawn in order
    is_self_occlusion: bool = False
    should_sort: bool = False

    def texture_of(self, material: int) -> str:
        """The texture file the ``material``-th material shows."""
        own = self.material_textures[material] if material < len(self.material_textures) else ""
        return own or self.texture

    @property
    def seconds(self) -> float:
        """How long one pass of the strip lasts."""
        return self.frame_count * self.frame_ms / 1000.0

    @classmethod
    def from_particles(
        cls,
        name: str,
        particles: list[SBakedParticle],
        materials: list[SRdpMaterial],
        texture: str,
        frame_count: int,
        frame_ms: float,
        is_looped: bool,
    ) -> SEffect:
        """An effect from particles in real units (what the 2070 simulation gives, or a dequantised file)."""
        particles = [particle for particle in particles if particle.position]
        counts = np.array([len(particle.position) for particle in particles], np.int64)
        flat = lambda attr, width: np.array(  # noqa: E731
            [value for particle in particles for value in getattr(particle, attr)], "f4"
        ).reshape(-1, width)
        lives = (np.array([particle.start for particle in particles], np.int64), counts,
                 np.array([particle.material for particle in particles], np.int64))  # fmt: skip
        tracks = (flat("position", 3), flat("size", 3), flat("rotation", 3), flat("color", 4))
        return cls._with_tracks(name, materials, (texture, frame_count, frame_ms, is_looped), lives, tracks)

    @classmethod
    def _with_tracks(cls, name, materials, strip: tuple, lives: tuple, tracks: tuple) -> SEffect:
        """An effect of its ``strip`` (texture, frame count, a frame's milliseconds, looped), its particles'
        ``lives`` (start tick, tick count, material) and their tick ``tracks`` (position, size, rotation, colour)."""
        texture, frame_count, frame_ms, looped = strip
        start, count, which = lives
        positions, size, rotations, color = tracks
        first = np.concatenate([[0], np.cumsum(count)[:-1]]).astype(np.int64) if len(count) else count
        color = color.copy()
        if len(first):  # a particle fades in from and out to nothing: the first and last tick are blank
            color[first, 3] = 0.0
            color[first + count - 1, 3] = 0.0
        return cls(
            name,
            texture,
            materials,
            frame_count,
            frame_ms,
            looped,
            start,
            count,
            first,
            which,
            positions,
            size,
            rotations,
            color,
        )

    def at(self, seconds: float, speed_factor: float = 1.0) -> SSprites:
        """The particles alive ``seconds`` into the strip (it repeats), played at ``speed_factor`` times its own pace;
        positions, sizes and colours are blended between ticks. A strip without a frame time stands at its first
        tick; a time before the strip's start is the same moment of the pass before."""
        if not len(self.start) or self.frame_count <= 0:
            return _no_sprites()
        ticks = seconds * 1000.0 * speed_factor / self.frame_ms if self.frame_ms > 0 else 0.0
        if not math.isfinite(ticks):
            ticks = 0.0
        frame, blend = math.floor(ticks) % self.frame_count, ticks % 1.0
        age = (frame - self.start) % self.frame_count
        alive = age < self.count
        if not alive.any():
            return _no_sprites()
        now = self.first[alive] + age[alive]
        next_index = np.minimum(age[alive] + 1, self.count[alive] - 1) + self.first[alive]

        def mix(track: np.ndarray) -> np.ndarray:
            return track[now] + (track[next_index] - track[now]) * blend

        life = age[alive] / np.maximum(self.count[alive] - 1, 1)
        return SSprites(
            mix(self.position), mix(self.size), self.rotation[now], mix(self.color), self.particle_material[alive], life
        )


def _no_sprites() -> SSprites:
    return SSprites(
        np.zeros((0, 3), "f4"),
        np.zeros((0, 3), "f4"),
        np.zeros((0, 3), "f4"),
        np.zeros((0, 4), "f4"),
        np.zeros(0, np.int64),
        np.zeros(0, "f4"),
    )


def load_rdp(data: bytes, name: str = "") -> SEffect:
    """A baked 117 effect file. Its texture is the file the game loads for the reference it names."""
    parsed = parse_rdp(data)
    particle_count = len(parsed.starts)
    count = np.array([parsed.ticks_of(i) for i in range(particle_count)], np.int64)
    angle = 2 * math.pi / ANGLE_STEPS
    positions = np.array(parsed.positions, "f4").reshape(-1, 3) / POSITION_RANGE * np.array(
        parsed.extents, "f4"
    ) + np.array(parsed.center, "f4")
    size = np.array(parsed.scales, "f4").reshape(-1, 3) / 255.0 * parsed.max_scale
    rot = np.array(parsed.rotations, "f4").reshape(-1, 3) * angle
    color = np.array(parsed.colors, "f4").reshape(-1, 4)[:, [2, 1, 0, 3]] / 255.0  # stored blue, green, red, alpha
    if len(positions) != int(count.sum()):
        raise ValueError(f"{name or 'effect'}: the tick tracks do not match the particles' frame ranges")
    materials = parsed.materials or [SRdpMaterial()]
    strip = (_file(parsed.texture), parsed.frame_count, parsed.frame_time, parsed.is_looped)
    lives = (np.array(parsed.starts, np.int64), count, np.array(parsed.particle_materials, np.int64))
    effect = SEffect._with_tracks(name, materials, strip, lives, (positions, size, rot, color))
    effect.material_textures = [_file(material.movie_texture) for material in materials]
    effect.is_lighting, effect.is_self_occlusion, effect.should_sort = (
        parsed.is_lighting,
        parsed.is_self_occlusion,
        parsed.should_sort,
    )
    return effect


def _file(reference: str) -> str:
    """The file the game loads for a texture reference of a file ("" for none), with forward slashes."""
    return texture_file(reference).replace("\\", "/") if reference else ""


def load_efc(text: str, name: str, texture: Callable[[str], str]) -> tuple[list[SEffect], list[str]]:
    """The emitters of a 2070 effect file as effects, and why the others are left out. ``texture`` turns an
    emitter's texture name into the file the game loads. Models, lines and arrows are not sprites."""
    out: list[SEffect] = []
    left: list[str] = []
    for emitter in parse_efc(text):
        label = f"{name} #{emitter.index}"
        try:
            baked = particlebake2070.bake(emitter, label)
        except particlebake2070.CBakeError as exc:
            left.append(f"{label}: {exc}")
            continue
        out.append(
            SEffect.from_particles(
                label,
                baked.particles,
                [baked.material],
                texture(emitter.texture),
                baked.frame_count,
                FRAME_TIME_MS * baked.time_scale,
                baked.is_looped,
            )  # fmt: skip
        )
    return out, left


# Quads


def turns(angles_rad: np.ndarray) -> np.ndarray:
    """The turn ([n, 3, 3], column vectors) of each of ``rotation`` (the file's angles about x, y, z): the game builds
    ``Ry(-b) Rz(-c) Rx(-a)``."""
    angle_x, angle_y, angle_z = -angles_rad[:, 0], -angles_rad[:, 1], -angles_rad[:, 2]
    cos_x, sin_x, cos_y, sin_y, cos_z, sin_z = (
        np.cos(angle_x),
        np.sin(angle_x),
        np.cos(angle_y),
        np.sin(angle_y),
        np.cos(angle_z),
        np.sin(angle_z),
    )
    zero, one = np.zeros_like(angle_x), np.ones_like(angle_x)
    rx = np.stack([one, zero, zero, zero, cos_x, -sin_x, zero, sin_x, cos_x], -1).reshape(-1, 3, 3)
    ry = np.stack([cos_y, zero, sin_y, zero, one, zero, -sin_y, zero, cos_y], -1).reshape(-1, 3, 3)
    rz = np.stack([cos_z, -sin_z, zero, sin_z, cos_z, zero, zero, zero, one], -1).reshape(-1, 3, 3)
    return ry @ rz @ rx


def quad_axes(angles_rad: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The width and height directions ([n, 3] each) of fixed quads turned by ``rotation`` (``turns``); a quad lies
    in the x-z plane: width along x, height along z."""
    turn = turns(angles_rad)
    return turn[:, :, 0], turn[:, :, 2]
