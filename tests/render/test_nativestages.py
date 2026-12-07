"""The stages of a natively drawn part (``render.nativepartshaders``): ``water`` is what tells a cut-out volume from a
plain part, read by name where the device makes the part (``objectsnative``, the editor's ``desktopgameobjects``)."""

from __future__ import annotations

import inspect

import pytest

pytest.importorskip("PySide6")
from annotoolbox.render import nativepartshaders, objectsnative


def test_only_a_cut_out_volumes_stages_carry_water():
    plain = nativepartshaders.SNativeStages((), True, True)
    volume = nativepartshaders.SNativeStages((), False, False, water=True)
    assert getattr(plain, "water", None) is None and getattr(volume, "water", None) is not None


def test_the_device_reads_the_field_by_the_name_the_record_has():
    names = set(nativepartshaders.SNativeStages.__dataclass_fields__)
    assert "water" in names
    assert 'getattr(shaders.flags, "water", None)' in inspect.getsource(objectsnative.CNativeObjects.part)
