"""The renderer hands the 2070 looks the island's light set (``desktoprender._with_light2070``)."""

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("moderngl")

from annotoolbox.editor.desktop import desktoprender
from annotoolbox.render import light, light2070


class FakeLoader:
    """``CLoader.get``: the job run at once, its error handed back."""

    def get(self, key, work):
        try:
            return work()
        except (KeyError, OSError) as error:
            return error


def _renderer(tree) -> desktoprender.CRenderer:
    renderer = desktoprender.CRenderer.__new__(desktoprender.CRenderer)
    renderer.m_editor = SimpleNamespace(m_tree2070=tree, m_source="data/levels/islands/underwater/u_s07_rift.isd")
    renderer.m_loader, renderer.m_messages = FakeLoader(), []
    return renderer


def test_a_2070_look_takes_the_set_of_the_islands_file(monkeypatch):
    asked = []
    monkeypatch.setattr(light2070, "read", lambda tree, source: asked.append(source) or light2070.LOOK2070)
    filled = _renderer(object())._with_light2070(desktoprender.SViewOptions(underwater=True))
    assert filled.light2070 is light2070.LOOK2070 and asked == ["data/levels/islands/underwater/u_s07_rift.isd"]
    assert light.light(filled, 200)["uwLight"] == light2070.LOOK2070.underwater_light  # the view's options as given
    plain = desktoprender.SViewOptions()
    assert _renderer(object())._with_light2070(plain) is plain  # no 2070 look: nothing is read


def test_without_an_install_or_its_sets_the_copied_table_stands_and_a_failure_is_said(monkeypatch):
    options = desktoprender.SViewOptions(look2070=True)
    assert _renderer(None)._with_light2070(options) is options

    def broken(tree, source):
        raise KeyError("Underwater_Void")

    monkeypatch.setattr(light2070, "read", broken)
    renderer = _renderer(object())
    assert renderer._with_light2070(options) is options and "Underwater_Void" in renderer.m_messages[0]
