"""A synthetic dialog played: hover and press with the shared effects and sequences, toggle groups, card pages,
drags and tooltips."""

import pytest
from tests.guiold.guioldfakes import middle_of, node_of, played_dialog, sequence_xml, window

from annotoolbox.guiold import play2070

HOVER = {
    "MouseEnter": "if(arg.Sender.Enabled) then MainMenuUtils.ButtonScaleUp(arg.Sender); end;",
    "MouseExit": "MainMenuUtils.ButtonScaleDown(arg.Sender);",
    "MouseDown": "MainMenuUtils.ButtonBounceDown(arg.Sender);",
    "MouseUp": "MainMenuUtils.ButtonBounceUp(arg.Sender);",
}
SEQUENCE = "data/config/gui/sequences/pulse.xml"
TEXTS = "data/loca/eng/txt/tt.txt"
SMALL = "<SCALEX>0.8</SCALEX><SCALEY>0.8</SCALEY>"


def page_button(name: str, left: int, page: str) -> str:
    toggled = f'if (arg.ID == 1) then local p = arg.Sender:GetWindow("../PAGES"); p.ActivatedChild = p:GetWindow("{page}"); end'
    body = "<TOGGLEBUTTON>1</TOGGLEBUTTON><GROUP>TABS</GROUP>"
    return window("BUTTON", name, left, 200, 40, 30, body, {"ButtonToggled": toggled})


def play(tmp_path, cards: str = "<TRANSITIONTYPE>3</TRANSITIONTYPE><TRANSITIONDURATION>200</TRANSITIONDURATION>"):
    body = (
        window(
            "BUTTON", "HOVER", 0, 0, 100, 40, SMALL + "<TOOLTIP><TEXT>7</TEXT><ALIGNMENT>1</ALIGNMENT></TOOLTIP>", HOVER
        )
        + window("BUTTON", "OFF", 0, 50, 100, 40, SMALL + "<DISABLE>1</DISABLE>", HOVER)
        + window("BUTTON", "PULSE", 0, 100, 100, 40, f"<EVENT_REACTION_SEQUENCE>{SEQUENCE}</EVENT_REACTION_SEQUENCE>")
        + window("BUTTON", "GONE", 0, 150, 100, 40, "<EVENT_REACTION_SEQUENCE>nothing.xml</EVENT_REACTION_SEQUENCE>")
        + page_button("TAB1", 120, "ONE")
        + page_button("TAB2", 170, "TWO")
        + window(
            "CARDLAYOUT",
            "PAGES",
            200,
            0,
            100,
            100,
            cards + window("PANEL", "ONE") + window("PANEL", "TWO", body="<VISIBLE>0</VISIBLE>"),
        )
        + window("DRAG", "SOURCE", 320, 0, 30, 30)
        + window("DROPZONE", "ZONE", 320, 100, 50, 50, "<ACCEPTDNDTYPES>Default</ACCEPTDNDTYPES>")
    )
    sequence = sequence_xml(
        [(0, {"ScaleX": 1}), (0.3, {"ScaleX": 1.1}), (0.6, {"ScaleX": 1})],
        [("MouseEnter", 0, 0), ("MouseExit", 0.3, 0)],
        300,
    )
    (tmp_path / TEXTS).parent.mkdir(parents=True)
    (tmp_path / TEXTS).write_bytes("# t\n10000007=A hint\n".encode("utf-16"))
    old, root = played_dialog(tmp_path, body, {SEQUENCE: sequence})
    session = play2070.CPlaySession(old, root)
    session.start(0)
    return session, root


def scale(root, name):
    return float(node_of(root, name).props.get("SCALEX", 1.0))


def test_hover_grows_the_button_with_the_shared_effect_and_leaving_shrinks_it(tmp_path):
    session, root = play(tmp_path)
    session.move(*middle_of(root, "HOVER"), 100)
    session.advance(100 + 75)
    assert scale(root, "HOVER") == 1.0 and session.look(node_of(root, "HOVER"), 600).state == "Normal+MouseOver"
    session.move(399, 299, 1000)
    session.advance(1000 + 75)
    assert scale(root, "HOVER") == pytest.approx(0.8) and session.look(node_of(root, "HOVER"), 1600).state == "Normal"
    assert not session.is_busy(5000)


def test_a_disabled_button_neither_grows_nor_takes_the_hover_state(tmp_path):
    session, root = play(tmp_path)
    session.move(*middle_of(root, "OFF"), 100)
    session.advance(300)
    assert scale(root, "OFF") == 0.8
    assert session.look(node_of(root, "OFF"), 600).state == "Normal+Disabled"


def test_press_and_release_bounce_and_show_the_pressed_state(tmp_path):
    session, root = play(tmp_path)
    button = node_of(root, "HOVER")
    session.move(*middle_of(root, "HOVER"), 100)
    session.press(300)
    session.advance(350)
    assert scale(root, "HOVER") == pytest.approx(0.9)
    assert session.look(button, 350).state == "Normal+MouseButtonDown"
    session.release(400)
    session.advance(450)
    assert scale(root, "HOVER") == 1.0 and session.look(button, 800).state == "Normal+MouseOver"


def test_a_state_change_carries_the_state_before_for_the_cross_fade(tmp_path):
    session, root = play(tmp_path)
    session.move(*middle_of(root, "HOVER"), 100)
    look = session.look(node_of(root, "HOVER"), 160)
    assert (look.state, look.previous, look.elapsed_ms) == ("Normal+MouseOver", "Normal", 60)
    assert session.is_busy(160)
    session.move(399, 299, 200)  # turned round while fading: it goes on from the same point
    assert session.look(node_of(root, "HOVER"), 200).elapsed_ms == pytest.approx(200)
    assert session.look(node_of(root, "HOVER"), 600).previous == ""


def test_a_sequence_plays_by_the_events_marker_and_a_missing_one_plays_nothing(tmp_path):
    session, root = play(tmp_path)
    session.move(*middle_of(root, "PULSE"), 100)
    session.advance(100 + 90)
    assert scale(root, "PULSE") == pytest.approx(1.1)
    session.move(399, 299, 1000)
    session.advance(1000 + 90)
    assert scale(root, "PULSE") == pytest.approx(1.0)
    session.move(*middle_of(root, "GONE"), 2000)
    session.advance(2100)
    assert scale(root, "GONE") == 1.0


def click(session, root, name, now):
    session.move(*middle_of(root, name), now)
    session.press(now + 1)
    session.release(now + 2)


def test_a_toggle_group_has_one_button_on_and_its_script_changes_the_page(tmp_path):
    session, root = play(tmp_path)
    one, two = node_of(root, "ONE"), node_of(root, "TWO")
    tab1, tab2 = node_of(root, "TAB1"), node_of(root, "TAB2")
    click(session, root, "TAB2", 100)
    assert session.is_toggled(tab2) and not session.is_toggled(tab1)
    session.advance(102 + 100)  # the cross-fade's middle
    assert one.is_visible and two.is_visible and float(one.props["ALPHA"]) == pytest.approx(0.5, abs=0.02)
    session.advance(2000)
    assert two.is_visible and not one.is_visible
    assert session.look(tab2, 2000).state == "Checked+MouseOver"
    click(session, root, "TAB2", 3000)
    assert session.is_toggled(tab2)  # the one that is on stays on
    click(session, root, "TAB1", 4000)
    session.advance(5000)
    assert session.is_toggled(tab1) and not session.is_toggled(tab2) and one.is_visible and not two.is_visible


def test_a_card_page_without_a_transition_switches_at_once(tmp_path):
    session, root = play(tmp_path, cards="")
    click(session, root, "TAB2", 100)
    session.advance(103)
    assert node_of(root, "TWO").is_visible and not node_of(root, "ONE").is_visible


def test_a_drag_past_the_threshold_lights_the_zones(tmp_path):
    session, root = play(tmp_path)
    zone = node_of(root, "ZONE")
    x, y = middle_of(root, "SOURCE")
    session.move(x, y, 100)
    session.press(110)
    session.move(x + 10, y, 120)
    assert not session.m_is_dragging
    session.move(x + 20, y, 130)
    assert session.m_is_dragging and session.look(zone, 130).state == "DZ_MatchingHighlight"
    session.move(*middle_of(root, "ZONE"), 140)
    assert session.look(zone, 140).state == "DZ_DropOverHighlight"
    session.release(150)
    assert session.look(zone, 600).state == "Normal" and not session.m_is_dragging


def test_the_tooltip_shows_after_the_delay_by_its_anchor(tmp_path):
    session, root = play(tmp_path)
    session.move(*middle_of(root, "HOVER"), 100)
    assert session.tooltip(400) is None and session.is_busy(400)
    tip = session.tooltip(700)
    assert (tip.text, tip.alignment, tip.anchor) == ("A hint", "1", node_of(root, "HOVER").rect)
    session.move(399, 299, 800)
    assert session.tooltip(900) is not None and session.tooltip(1100) is None


def test_a_drop_zones_state_reaches_its_background(tmp_path):
    from annotoolbox.guiold import backgrounds, pictures2070

    subject = pictures2070.SSubject("DROPZONE", {}, "z.bkg", (0, 0, 1, 1), (0, 0, 1, 1), state="DZ_MatchingHighlight")
    assert pictures2070.asked_state(subject) == "DZ_MatchingHighlight"
    assert backgrounds.state_name("Normal+MouseOver", "DROPZONE") == "Normal"


def test_restore_gives_the_design_back_and_unread_scripts_are_listed(tmp_path):
    session, root = play(tmp_path)
    before = {node: (node.rect, node.is_visible, dict(node.props), node.text_color) for node in root.walk()}
    session.fire(node_of(root, "HOVER"), "MouseEnter", 100)
    click(session, root, "TAB2", 200)
    session.advance(900)
    session.restore()
    assert before == {node: (node.rect, node.is_visible, dict(node.props), node.text_color) for node in root.walk()}
    assert session.m_unread == {}
    old, other = played_dialog(tmp_path / "b", window("BUTTON", "X", events={"MouseEnter": "GetMainMenu():Pop();"}))
    session = play2070.CPlaySession(old, other)
    session.move(10, 10, 0)
    assert session.m_unread == {"GetMainMenu():Pop()": 1}
