"""A card layout's page at rest: the last visible card in the file's order, or the first toggled button's place."""

from __future__ import annotations

from tests.guiold.guioldfakes import placed_nodes

EXTENT = "<EXTENT><WIDTH>40</WIDTH><HEIGHT>20</HEIGHT></EXTENT>"


def _card(name: str, visible: str = "") -> str:
    return f"<PANEL><PATHID>{name}</PATHID>{visible}{EXTENT}</PANEL>"


def _button(name: str, toggled: bool) -> str:
    return f"<BUTTON><PATHID>{name}</PATHID><TOGGLED>{int(toggled)}</TOGGLED>{EXTENT}</BUTTON>"


def _dialog(cards: str, buttons: str = "", group: str = "") -> str:
    return (
        "<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>"
        f"<PANEL><PATHID>TABS</PATHID><UNIQUEID>7</UNIQUEID>{EXTENT}{buttons}</PANEL>"
        f"<CARDLAYOUT><PATHID>CARDS</PATHID>{group}{EXTENT}{cards}</CARDLAYOUT></FRAME>"
    )


def _shown(nodes: dict) -> list[str]:
    return [name for name in ("A", "B", "C") if name in nodes and nodes[name].is_visible]


def test_the_last_visible_card_of_the_files_order_shows(tmp_path):
    nodes = placed_nodes(tmp_path, _dialog(_card("A") + _card("B") + _card("C")))
    assert _shown(nodes) == ["C"]  # the game: each added visible card becomes the current one


def test_a_hidden_last_card_does_not_show_and_the_one_before_it_does(tmp_path):
    nodes = placed_nodes(tmp_path, _dialog(_card("A") + _card("B") + _card("C", "<VISIBLE>0</VISIBLE>")))
    assert _shown(nodes) == ["B"]


def test_a_group_shows_the_card_at_the_first_toggled_buttons_place(tmp_path):
    buttons = _button("T1", False) + _button("T2", True) + _button("T3", True)
    nodes = placed_nodes(
        tmp_path, _dialog(_card("A") + _card("B") + _card("C"), buttons, "<BUTTONGROUP>7</BUTTONGROUP>")
    )
    assert _shown(nodes) == ["B"]  # the first toggled button is the second one, whatever the file's last visible card


def test_a_group_with_no_toggled_button_leaves_the_card_alone(tmp_path):
    buttons = _button("T1", False) + _button("T2", False)
    nodes = placed_nodes(tmp_path, _dialog(_card("A") + _card("B"), buttons, "<BUTTONGROUP>7</BUTTONGROUP>"))
    assert _shown(nodes) == ["B"]
