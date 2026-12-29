"""The Particles app's empty state: a card in place of the view until an effect is open."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from annotoolbox.particleedit.particlewindow import CParticleWindow
from annotoolbox.sources import gametree
from annotoolbox.suite.settings import CSettings


def test_particles_shows_the_card_with_the_set_games_and_then_says_what_to_double_click(qt, tmp_path):
    window = CParticleWindow(
        CSettings(workspace=str(tmp_path / "ws"), anno117=str(tmp_path)), None, is_synchronous=True
    )
    assert window.m_gate.is_card_shown() and window.m_gate.m_card is window.m_card
    assert [button.text() for button in window.m_card.m_buttons] == ["Anno 117"]
    tree = gametree.loose_tree(tmp_path, "Anno 117")
    tree.m_game = "anno117"
    window.set_tree(tree)
    assert window.m_gate.is_card_shown() and window.m_card.m_buttons == []
    assert "Double-click one in Files" in window.m_card.m_text.text()
    window.close()
