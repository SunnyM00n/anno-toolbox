"""The native backend's set-up of the game's island look (``render.island.desktopgamenative``)."""

from types import SimpleNamespace

from annotoolbox.render import nativecompute, nativegpu
from annotoolbox.render.island import desktopgamenative


def test_a_set_up_that_fails_at_the_handover_leaves_no_device_for_the_parts_after_it(monkeypatch):
    """With the handover missing, the ocean, shading and pages must not be given a device and a null handover."""
    messages, made = [], []
    monkeypatch.setattr(nativegpu, "attach", lambda rhi: object())
    monkeypatch.setattr(nativegpu, "check", lambda device: None)

    def refuse(device, rhi):
        raise RuntimeError("no handover")

    monkeypatch.setattr(nativecompute, "CHandover", refuse)
    game = desktopgamenative.CGameNative()
    game.m_renderer = SimpleNamespace(m_ctx=SimpleNamespace(m_rhi=object()), _message=messages.append)
    game._m_device = game._m_handover = None
    game.m_quality = None
    game.m_native = None
    for name in ("_make_ocean", "_make_copies", "_make_inland"):
        setattr(game, name, lambda natives, name=name: made.append((name, game._m_device)))
    game._make_native(object())
    assert game._m_device is None and game._m_handover is None
    assert [device for _name, device in made] == [None, None, None]
    assert len(messages) == 1
