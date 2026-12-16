"""2070's colour pass fills its constant buffers from stamped parts (``render.frame2070``): the camera and the sun are
worked out once a frame, the model's own members only when its place, pose or colour changed, and the bytes are those
of the plain fills; the buffers that hold the frame's values alone are the pass's."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("PySide6")
from annotoolbox.infra.dxc import SConstantBuffer, SVariable
from annotoolbox.render import cloth2070, frame2070, fxcdraw
from annotoolbox.render import gameshader as gs


def _layouts() -> dict[str, SConstantBuffer]:
    """The buffers of a 2070 draw by their members: frame values, the model's rows, its user constant, its world."""
    variables = {
        "cbCamera": [SVariable("cCamPosition", 0, 16, "float4", 1, 4), SVariable("cTimer", 16, 16, "float4", 1, 4)],
        "cbMtxView": [
            SVariable("cMtxView", 0, 64, "float4x4", 4, 4),
            SVariable("cMtxWorldView", 64, 64, "float4x4", 4, 4),
        ],
        "cbLight": [
            SVariable("cLgtAmbient", 0, 16, "float4", 1, 4),
            SVariable("cLgtDirection", 16, 16, "float4", 1, 4),
        ],
        "cbMeshConstants": [SVariable("cMtxMeshWorld", 0, 16 * 256, "float4", 1, 4, 256)],
        "cbUser": [SVariable("cUserConstant0", 0, 16, "float4", 1, 4)],
        "cbMtxWorld": [SVariable("cMtxWorld", 0, 64, "float4x4", 4, 4)],
    }
    return {
        name: SConstantBuffer(name, max(16, sum(v.size for v in found)), found) for name, found in variables.items()
    }


def _buffers() -> dict[str, gs.CConstants]:
    return {name: gs.CConstants(layout) for name, layout in _layouts().items()}


def _model(world=None, palette=None, bones: int = 0) -> frame2070.CModel2070:
    model = frame2070.CModel2070(SimpleNamespace())
    if world is not None:
        model.m_world = world
    model.m_palette, model.m_bones = palette, bones
    return model


def _camera(eye=(0.0, 5.0, 10.0)) -> gs.SCamera:
    return gs.direct_camera((64, 32), eye, (0.0, 0.0, 0.0), 1.0, 0.5, 100.0)


SUN = frame2070.SSun2070((0.3, 1.0, 0.2), (1.0, 0.9, 0.8), (0.2, 0.2, 0.3), seconds=2.0)


def _bytes(buffers: dict) -> dict[str, bytes]:
    return {name: bytes(constants.m_data) for name, constants in buffers.items()}


def test_the_stamped_parts_write_the_bytes_the_plain_fills_wrote():
    fxcdraw.reset_keys()
    frame2070.reset_frames()
    camera, model = _camera(), _model(np.diag([2.0, 1.0, 1.0, 1.0]), np.stack([np.identity(4)] * 2), 2)
    model.m_color = (0.5, 0.25, 1.0)
    plain, stamped = _buffers(), _buffers()
    frame2070.fill_camera(plain, camera, SUN.seconds)
    frame2070.fill_light(plain, SUN, camera)
    model.fill_model(plain)
    fxcdraw.CStampedFill([frame2070.frame_part(camera, SUN), model.model_part()])(stamped)
    assert _bytes(stamped) == _bytes(plain)
    assert any(any(data) for data in _bytes(plain).values())


def test_each_part_writes_only_members_it_names():
    fxcdraw.reset_keys()
    frame2070.reset_frames()
    camera, model = _camera(), _model(np.diag([2.0, 1.0, 1.0, 1.0]))
    for part in (frame2070.frame_part(camera, SUN), model.model_part()):
        low, high = _buffers(), _buffers()
        for constants in high.values():
            constants.m_data[:] = b"\xff" * len(constants.m_data)
        part.write(low)
        part.write(high)
        for name in low:
            changed = np.flatnonzero((np.frombuffer(low[name].m_data, np.uint8) != 0)
                                     | (np.frombuffer(high[name].m_data, np.uint8) != 255))  # fmt: skip
            members = {
                v.name
                for v in low[name].m_reflection.variables
                if any(v.offset <= k < v.offset + gs.size_of(v) for k in changed)
            }
            assert members <= part.names, (part.tag, name, members)


def test_the_frames_values_are_worked_out_once_for_a_camera_and_a_sun():
    frame2070.reset_frames()
    camera = _camera()
    values = frame2070.frame_values(camera, SUN)
    assert frame2070.frame_values(camera, SUN) is values
    other = frame2070.frame_values(_camera(), SUN)  # a new camera object (a view makes one a frame): worked out again
    assert other is not values and all(np.array_equal(other[key], values[key]) for key in values)
    key = frame2070.frame_part(camera, SUN).key
    assert frame2070.frame_part(_camera(), SUN).key == key  # but the same by content: a still camera fills nothing
    assert frame2070.frame_part(_camera((1.0, 5.0, 10.0)), SUN).key != key


def test_the_model_part_changes_with_its_place_pose_and_colour_and_a_cloth_has_none():
    base = _model(np.identity(4)).model_part().key
    assert _model(np.identity(4)).model_part().key == base
    assert _model(np.diag([2.0, 1.0, 1.0, 1.0])).model_part().key != base
    assert _model(np.identity(4), np.stack([np.identity(4)] * 2), 2).model_part().key != base
    assert _model(np.identity(4), bones=3).model_part().key != base
    colored = _model(np.identity(4))
    colored.m_color = (0.0, 1.0, 0.0)
    assert colored.model_part().key != base
    assert (
        type("Other", (frame2070.CModel2070,), {"fill_model": lambda self, constants: None})(
            SimpleNamespace()
        ).model_part()
        is None
    )


def test_a_cloths_part_writes_its_own_members_and_changes_with_its_place_colour_and_ripple():
    fxcdraw.reset_keys()
    cloth = cloth2070.CClothModel2070(SimpleNamespace())
    cloth.m_world, cloth.m_view_proj, cloth.m_color, cloth.m_ripple = (
        np.diag([2.0, 1.0, 1.0, 1.0]),
        np.identity(4) * 3,
        (1.0, 0.5, 0.0),
        (1.0, 0.2, 0.1),
    )
    base = cloth.model_part().key
    plain, stamped = _buffers(), _buffers()
    cloth.fill_model(plain)
    fxcdraw.CStampedFill([cloth.model_part()])(stamped)
    assert _bytes(stamped) == _bytes(plain) and any(_bytes(plain)["cbMtxWorld"])
    assert cloth.model_part().names == cloth2070.CLOTH_NAMES
    for member, value in (
        ("m_world", np.identity(4)),
        ("m_view_proj", np.identity(4)),
        ("m_color", (0.0, 0.0, 0.0)),
        ("m_ripple", (2.0, 0.0, 0.0)),
    ):
        before = getattr(cloth, member)
        setattr(cloth, member, value)
        assert cloth.model_part().key != base, member
        setattr(cloth, member, before)
    assert cloth.model_part().key == base


def test_the_water_part_reads_the_camera_and_the_materials_colour():
    water = _model()
    water.m_is_water, water.m_diffuse = True, (0.1, 0.2, 0.3, 0.4)
    key = water.water_part(_camera()).key
    assert water.water_part(_camera()).key == key
    water.m_diffuse = (0.1, 0.2, 0.3, 0.9)
    assert water.water_part(_camera()).key != key
    buffers = _buffers()
    water.water_part(_camera()).write(buffers)
    assert any(buffers["cbMtxView"].m_data)


def test_the_buffers_of_the_frame_are_the_passs_and_a_models_own_stay_its_own():
    assert fxcdraw.FRAME_BUFFERS <= frame2070.FRAME_BUFFERS
    assert {"cbCamera", "cbCommon", "cbLight", "cbMtxProj", "cbMtxView", "cbScattering"} <= frame2070.FRAME_BUFFERS
    own = {"cbMeshConstants", "cbUser", "cbMtxWorld", "cbObject", "cbMaterial", "cbCloth"}
    assert not own & frame2070.FRAME_BUFFERS
