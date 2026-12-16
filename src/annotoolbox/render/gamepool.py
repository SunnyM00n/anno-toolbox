"""What the game's draws on QRhi share to keep the number of QRhi objects down: one uniform buffer for all the
constant buffers of a model, and the stand-ins (a white map, a scratch buffer, a sampler) made once per device.

``CUniformPool(rhi, keep, capacity_bytes).take(size_bytes)`` carves a constant buffer's range out of the model's one
dynamic buffer; ``CFrameBuffer(rhi, reflection)`` the one buffer of a layout that holds only frame members, which every
model of the device binds; ``shared(rhi, key, make)`` gives the resource ``make()`` built for ``key`` on that device (counted
per user), and ``give_back(token)`` lets one user go: the last destroys it. ``render.gamedraw.CGameModel`` and the
passes' ``render.gamebind.CResources`` are the users (docs/rendering/viewer-performance.md section 4, "Built: item 8").
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
from PySide6.QtCore import QSize
from PySide6.QtGui import (
    QRhiBuffer,
    QRhiSampler,
    QRhiTexture,
    QRhiTextureSubresourceUploadDescription,
    QRhiTextureUploadDescription,
    QRhiTextureUploadEntry,
)

from . import gameshader

TABLE = "_model_shared"  # the device's table of shared resources: key -> [resource, users]


def stand_in(rhi, kind: str, declared: str = "", batch=None, value: float = 0.0):
    """A resource for a binding no pass of the frame makes: a raw buffer, a sampler, or a 1 x 1 texture of the
    declared type (``Texture2D``, ``TextureCube``, ``Texture2DArray``, ``Texture3D``; ``<uint>`` integer; ``RW...`` a
    storage texture). With ``batch`` a buffer is zeroed and a sampled texture filled with ``value`` (an integer
    texture with 0); without it the contents are whatever the backend gives."""
    if kind in ("byteaddress", "uav_rwbyteaddress"):
        resource = rhi.newBuffer(QRhiBuffer.Type.Static, QRhiBuffer.UsageFlag.StorageBuffer, 4096)
        layers, data = 0, bytes(4096)
    elif kind == "sampler":
        linear, clamp = QRhiSampler.Filter.Linear, QRhiSampler.AddressMode.ClampToEdge
        resource = rhi.newSampler(linear, linear, linear, clamp, clamp)
        layers, data = 0, b""
    else:
        flags = QRhiTexture.Flag.UsedWithLoadStore if kind != "texture" else QRhiTexture.Flag(0)
        integer = "<uint" in declared or "<int" in declared
        texture_format = QRhiTexture.Format.R32UI if integer else QRhiTexture.Format.RGBA16F
        data = bytes(4) if integer else np.full(4, value, np.float16).tobytes()
        bare = declared.removeprefix("RW")
        layers = 1
        if bare.startswith("TextureCube"):
            resource, layers = rhi.newTexture(texture_format, QSize(1, 1), 1, flags | QRhiTexture.Flag.CubeMap), 6
        elif bare.startswith("Texture2DArray"):
            resource, layers = rhi.newTextureArray(texture_format, 2, QSize(1, 1), 1, flags), 2
        elif bare.startswith("Texture3D"):
            resource = rhi.newTexture(texture_format, 1, 1, 1, 1, flags | QRhiTexture.Flag.ThreeDimensional)
        else:
            resource = rhi.newTexture(texture_format, QSize(1, 1), 1, flags)
        if kind != "texture":
            layers = 0  # a storage texture is written by the shader
    resource.create()
    if batch is not None and kind in ("byteaddress", "uav_rwbyteaddress"):
        batch.uploadStaticBuffer(resource, data)
    elif batch is not None and layers:
        subresource = QRhiTextureSubresourceUploadDescription(data)
        upload = QRhiTextureUploadDescription()
        upload.setEntries([QRhiTextureUploadEntry(k, 0, subresource) for k in range(layers)])
        batch.uploadTexture(resource, upload)
    return resource


def shared(rhi, key: tuple, make: Callable) -> tuple:
    """(resource, token) of ``key`` on ``rhi``: ``make()``'s, made at the first call and kept for every later one. A
    device that takes no attributes (a test's stand-in) gets a resource of its own and no token."""
    if not hasattr(rhi, "__dict__"):
        return make(), None
    table = rhi.__dict__.setdefault(TABLE, {})
    entry = table.get(key)
    if entry is None:
        entry = table[key] = [make(), 0]
    entry[1] += 1
    return entry[0], (table, key)


def give_back(token: tuple | None) -> None:
    """One user of a shared resource is done with it; the last one destroys it."""
    if token is None:
        return
    table, key = token
    entry = table.get(key)
    if entry is not None:
        entry[1] -= 1
        if entry[1] <= 0:
            entry[0].destroy()
            del table[key]


def is_frame_only(reflection, fill, values: dict, is_raw: bool) -> bool:
    """Whether a model's constant buffer is the device's one frame buffer: it holds frame members only, and neither
    the pass's ``fill`` (one that may write any member, or has no key, does not qualify), the owner's ``values`` nor
    its raw bytes (``is_raw``) write a member of it."""
    if is_raw or not gameshader.is_frame_only(reflection):
        return False
    names = {variable.name for variable in reflection.variables}
    if fill is not None:
        fill_names = getattr(fill, "names", None)
        if fill_names is None or not names.isdisjoint(fill_names):
            return False
    return names.isdisjoint(path.partition(".")[0].partition("[")[0] for path in values)


class CFrameBuffer:
    """The one uniform buffer of a layout that holds only frame members (``gameshader.is_frame_only``), bound by every
    model of the device that has such a buffer (``shared``): the first model of a frame to find the camera changed
    writes it, the others find it written. One camera a frame: a pass with another would overwrite it for the models
    drawn before (a dynamic buffer is read when the frame is submitted)."""

    def __init__(self, rhi, reflection) -> None:
        self.m_constants = gameshader.CConstants(reflection)
        self.m_buffer = rhi.newBuffer(
            QRhiBuffer.Type.Dynamic, QRhiBuffer.UsageFlag.UniformBuffer, rhi.ubufAligned(len(self.m_constants.m_data))
        )
        self.m_buffer.create()
        self.m_camera = None  # the camera object the buffer was last written for
        self._m_key: tuple | None = None  # and its values (``gameshader.camera_key``)

    def write(self, batch, camera: gameshader.SCamera) -> bool:
        """The buffer for ``camera`` when its values differ from those sent (a view makes a camera object a frame);
        whether it was sent."""
        if camera is self.m_camera:
            return False
        self.m_camera = camera
        key = gameshader.camera_key(camera)
        if key == self._m_key:
            return False
        self._m_key = key
        gameshader.fill_frame(self.m_constants, camera)
        batch.updateDynamicBuffer(self.m_buffer, 0, bytes(self.m_constants.m_data))
        return True

    def destroy(self) -> None:
        self.m_buffer.destroy()


class CUniformPool:
    """The constant buffers of one model in one dynamic uniform buffer, each at an offset the backend allows
    (``QRhi.ubufAlignment``: 256 on Direct3D 12). The buffer is made with room for ``capacity_bytes``, and another
    chunk is made if a model asks for more. Its chunks are added to ``keep`` (the model's resources, destroyed
    with it). QRhi keeps a dynamic buffer once per frame in flight and applies every update to each of them, so a
    range sent once is right in every frame (``render.gamedraw.CGameModel._send``)."""

    def __init__(self, rhi, keep: list, capacity_bytes: int) -> None:
        self.m_rhi, self.m_keep, self.m_capacity = rhi, keep, capacity_bytes
        self.m_buffer = None
        self.m_used = self.m_room = 0

    def take(self, size_bytes: int) -> tuple[QRhiBuffer, int, int]:
        """(buffer, offset, size) of a range for a constant buffer of ``size_bytes``: whole alignment units, as a
        buffer of its own would have been."""
        size = self.m_rhi.ubufAligned(max(16, size_bytes))
        if self.m_buffer is None or self.m_used + size > self.m_room:
            self.m_room = max(size, self.m_capacity)
            self.m_buffer = self.m_rhi.newBuffer(
                QRhiBuffer.Type.Dynamic, QRhiBuffer.UsageFlag.UniformBuffer, self.m_room
            )
            self.m_buffer.create()
            self.m_keep.append(self.m_buffer)
            self.m_used = 0
        offset = self.m_used
        self.m_used += size
        return self.m_buffer, offset, size
