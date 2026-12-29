"""The map GUID file of a project: the first shape was a bare table, carried to ``guids`` and kept as a backup."""

from __future__ import annotations

import json

from annotoolbox.mapedit import mapmod


def test_the_bare_table_of_the_first_shape_is_read_and_carried_when_a_guid_is_kept(tmp_path):
    path = tmp_path / mapmod.GUIDS
    old = json.dumps({"My map": 2100000001})
    path.write_text(old, encoding="utf-8")
    assert mapmod.read_guids(tmp_path) == {"My map": 2100000001}
    mapmod.keep_guid(tmp_path, "Other", 2100000002)
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "format": 1,
        "guids": {"My map": 2100000001, "Other": 2100000002},
    }
    assert (tmp_path / f"{mapmod.GUIDS}.v0.bak").read_text(encoding="utf-8") == old
