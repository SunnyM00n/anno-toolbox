"""A synthetic dialog played with the keyboard, the right button, the wheel, sliders, combo boxes, page calls and sounds."""

from tests.guiold.guioldfakes import middle_of, node_of, played_dialog, window

from annotoolbox.guiold import eventscripts2070, play2070

SOUNDS = (
    "<SOUNDGUIDCLICK>98812</SOUNDGUIDCLICK><SOUNDGUIDCLICKOFF>98889</SOUNDGUIDCLICKOFF>"
    "<SOUNDGUIDRCLICK>98850</SOUNDGUIDRCLICK><SOUNDGUIDCLICKDISABLED>98851</SOUNDGUIDCLICKDISABLED>"
)
LOG = {"Click": "GetMainMenu():PushMainMenuPage(MainMenu.OPTIONS);"}


def play(tmp_path):
    body = (
        "<ACCEPTBUTTON>OK</ACCEPTBUTTON><CANCELBUTTON>BACK</CANCELBUTTON>"
        + window("BUTTON", "OK", 0, 0, 80, 30, "<TABSTOP>1</TABSTOP><TABINDEX>2</TABINDEX>" + SOUNDS, LOG)
        + window(
            "BUTTON",
            "BACK",
            0,
            40,
            80,
            30,
            "<TABSTOP>1</TABSTOP><TABINDEX>1</TABINDEX>",
            {"Click": "GetMainMenu():PopMainMenuPage();"},
        )
        + window("BUTTON", "TOG", 0, 80, 80, 30, "<TOGGLEBUTTON>1</TOGGLEBUTTON>" + SOUNDS)
        + window("BUTTON", "OFF", 0, 120, 80, 30, "<DISABLE>1</DISABLE>" + SOUNDS)
        + window("PANEL", "LOUD", 0, 160, 10, 10, "<SOUNDGUIDSHOW>98872</SOUNDGUIDSHOW>")
        + window(
            "SCROLLBOX",
            "LIST",
            100,
            0,
            100,
            100,
            "<SCROLLBAR_VERT>2</SCROLLBAR_VERT>" + window("PANEL", "TALL", 0, 0, 100, 300),
        )  # fmt: skip
        + window(
            "SLIDER",
            "VOL",
            100,
            120,
            200,
            20,
            "<RESOLUTION>100</RESOLUTION><STEPSIZE>5</STEPSIZE><SLIDER_ENABLE_WHEEL>1</SLIDER_ENABLE_WHEEL><SOUNDGUIDPRESS>98860</SOUNDGUIDPRESS><SOUNDGUIDRELEASE>98861</SOUNDGUIDRELEASE><SOUNDGUIDMOVE>98862</SOUNDGUIDMOVE>",
        )  # fmt: skip
        + window("COMBOBOX", "PICK", 100, 160, 100, 20)
        + window(
            "DRAG",
            "SRC",
            320,
            0,
            30,
            30,
            "<SOUNDGUIDDNDDRAG>98870</SOUNDGUIDDNDDRAG><SOUNDGUIDDNDDROPOK>98871</SOUNDGUIDDNDDROPOK><SOUNDGUIDDNDDROPFAIL>98872</SOUNDGUIDDNDDROPFAIL>",
        )  # fmt: skip
        + window("DROPZONE", "ZONE", 320, 100, 50, 50, "<ACCEPTDNDTYPES>Default</ACCEPTDNDTYPES>")
    )
    old, root = played_dialog(tmp_path, body)
    session = play2070.CPlaySession(old, root)
    session.start(0)
    session.m_cues.clear()  # the opening's show sounds: ``test_a_shown_widget_plays_its_show_sound``
    return session, root


def click(session, root, name, now, is_right=False):
    session.move(*middle_of(root, name), now)
    session.press(now + 1, is_right)
    session.release(now + 2, is_right)


def guids(session):
    return [(cue.guid, cue.role) for cue in session.m_cues]


def test_tab_walks_the_focus_and_the_look_says_which_widget_has_it(tmp_path):
    session, root = play(tmp_path)
    back, ok = node_of(root, "BACK"), node_of(root, "OK")
    session.key("Tab", 10)
    assert session.m_focus is back and session.look(back, 10).has_focus and not session.look(ok, 10).has_focus
    session.key("Tab", 20)
    assert session.m_focus is ok
    session.key("Tab", 30)
    assert session.m_focus is back  # round the ring
    session.key("Tab", 40, is_shift_held=True)
    assert session.m_focus is ok


def test_a_hidden_stop_is_skipped_and_a_disabled_one_takes_the_focus(tmp_path):
    session, root = play(tmp_path)
    node_of(root, "BACK").props["DISABLE"] = "1"
    session.key("Tab", 10)
    assert session.m_focus is node_of(root, "BACK")  # the walk does not test enabled
    node_of(root, "BACK").is_visible = False
    session.key("Tab", 20)
    assert session.m_focus is node_of(root, "OK")


def test_return_and_escape_click_the_frames_buttons_and_space_the_focused_one(tmp_path):
    session, root = play(tmp_path)
    session.key("Return", 10)
    assert session.m_requests == [eventscripts2070.SPageRequest("push", "MainMenu.OPTIONS")]
    session.key("Escape", 20)
    assert session.m_requests[-1] == eventscripts2070.SPageRequest("pop", "")
    session.key("Space", 30)  # nothing has the focus
    assert len(session.m_requests) == 2
    session.key("Tab", 40)
    session.key("Space", 50)  # BACK
    assert len(session.m_requests) == 3 and session.m_requests[-1].op == "pop"


def test_a_press_moves_the_focus_to_the_widget_that_takes_keys_and_elsewhere_clears_it(tmp_path):
    session, root = play(tmp_path)
    click(session, root, "OK", 100)
    assert session.m_focus is node_of(root, "OK")
    click(session, root, "TOG", 200)  # no stop
    assert session.m_focus is None
    click(session, root, "VOL", 300)
    assert session.m_focus is node_of(root, "VOL")


def test_a_disabled_stop_does_not_take_the_focus_by_a_press(tmp_path):
    session, root = play(tmp_path)
    node_of(root, "OK").props["DISABLE"] = "1"
    click(session, root, "OK", 100)
    assert session.m_focus is None


def test_the_right_button_shows_its_state_and_plays_its_sound_and_event(tmp_path):
    session, root = play(tmp_path)
    ok = node_of(root, "OK")
    session.move(*middle_of(root, "OK"), 100)
    session.press(110, is_right_button=True)
    assert session.look(ok, 110).state == "Rightclick" and session.m_pressed is None
    session.release(120, is_right_button=True)
    assert session.look(ok, 120).state == "Normal+MouseOver"
    assert guids(session) == [(98850, "right_click")]
    session.press(130, is_right_button=True)  # moving off before the release gives no click
    session.move(399, 299, 140)
    session.release(150, is_right_button=True)
    assert guids(session) == [(98850, "right_click")]


def test_a_disabled_button_takes_no_right_click(tmp_path):
    session, root = play(tmp_path)
    click(session, root, "OFF", 100, is_right=True)
    assert session.m_cues == []


def test_a_click_a_toggle_off_and_a_disabled_click_each_play_their_sound(tmp_path):
    session, root = play(tmp_path)
    click(session, root, "TOG", 100)
    click(session, root, "TOG", 200)
    click(session, root, "OFF", 300)
    assert guids(session) == [(98812, "click"), (98889, "click_off"), (98851, "click_disabled")]


def test_a_shown_widget_plays_its_show_sound_and_hover_plays_none(tmp_path):
    body = window("PANEL", "LOUD", 0, 0, 10, 10, "<SOUNDGUIDSHOW>98872</SOUNDGUIDSHOW>") + window(
        "BUTTON", "OK", 20, 0, 50, 20
    )
    old, root = played_dialog(tmp_path, body)
    session = play2070.CPlaySession(old, root)
    session.start(0)
    assert guids(session) == [(98872, "show")]
    session.m_cues.clear()
    session.move(*middle_of(root, "OK"), 100)
    session.move(399, 299, 200)
    assert session.m_cues == []


def test_a_click_that_asks_for_a_page_lists_the_request(tmp_path):
    session, root = play(tmp_path)
    click(session, root, "OK", 100)
    assert session.m_requests == [eventscripts2070.SPageRequest("push", "MainMenu.OPTIONS")]
    assert session.m_unread == {}


def test_the_wheel_scrolls_the_box_under_it_and_moves_its_content(tmp_path):
    session, root = play(tmp_path)
    tall = node_of(root, "TALL")
    top = tall.rect[1]
    session.wheel(150, 50, -1, 100)
    session.advance(110)
    assert tall.rect[1] == top - 100  # the fallback step (``DEFAULT_TEMPLATE``'s)
    session.wheel(350, 250, -1, 120)  # over nothing that scrolls
    session.advance(130)
    assert tall.rect[1] == top - 100
    session.wheel(150, 50, 5, 140)
    session.advance(150)
    assert tall.rect[1] == top
    session.restore()
    assert tall.rect[1] == top


def test_a_slider_follows_a_press_and_a_drag_and_plays_its_three_sounds(tmp_path):
    session, root = play(tmp_path)
    vol = node_of(root, "VOL")
    session.move(200, 130, 100)
    session.press(110)
    assert session.slider_value(vol) == 50
    session.move(250, 130, 120)
    assert session.slider_value(vol) == 75
    session.release(130)
    session.move(300, 130, 140)  # let go: it no longer follows
    assert session.slider_value(vol) == 75
    assert guids(session) == [(98860, "press"), (98862, "move"), (98862, "move"), (98861, "release")]


def test_a_slider_takes_the_wheel_and_the_arrow_keys_when_it_has_the_focus(tmp_path):
    session, root = play(tmp_path)
    vol = node_of(root, "VOL")
    session.wheel(200, 130, 1, 100)
    assert session.slider_value(vol) == 5
    session.wheel(200, 130, -2, 110)
    assert session.slider_value(vol) == 0
    session.set_focus(vol, 120)
    session.key("Right", 130)
    session.key("PageUp", 140)
    assert session.slider_value(vol) == 10
    session.key("Left", 150)
    assert session.slider_value(vol) == 5


def test_a_slider_change_is_an_event_a_script_can_hear(tmp_path):
    body = window("SLIDER", "VOL", 0, 0, 100, 20, "<RESOLUTION>10</RESOLUTION>", {"SliderValueChanged": "if (arg.Sender.Enabled) then GetMainMenu():PopMainMenuPage(); end;"})  # fmt: skip
    old, root = played_dialog(tmp_path, body)
    session = play2070.CPlaySession(old, root)
    session.set_slider(node_of(root, "VOL"), 4, 0)
    assert session.m_requests == [eventscripts2070.SPageRequest("pop", "")]
    session.set_slider(node_of(root, "VOL"), 4, 1)  # no change, no event
    assert len(session.m_requests) == 1


def test_a_combo_box_opens_on_a_click_takes_a_row_and_shuts_on_any_other_press(tmp_path):
    session, root = play(tmp_path)
    pick = node_of(root, "PICK")
    session.set_items(pick, ["a", "b", "c"])
    click(session, root, "PICK", 100)
    combo = session.m_controls.m_combos[pick]
    assert combo.m_is_open
    session.move(150, 160 + 20 * 2 + 10, 200)  # the second row (rows stand below the box)
    session.press(210)
    session.release(220)
    assert combo.m_selected == 1 and not combo.m_is_open
    click(session, root, "PICK", 300)
    session.move(10, 10, 400)
    session.press(410)  # elsewhere: shut, and nothing else is pressed
    assert not combo.m_is_open and combo.m_selected == 1 and session.m_pressed is None


def test_a_focused_combo_box_steps_with_the_arrows_and_escape_shuts_its_list(tmp_path):
    session, root = play(tmp_path)
    pick = node_of(root, "PICK")
    session.set_items(pick, ["a", "b"])
    session.set_focus(pick, 10)
    session.key("Down", 20)
    session.key("Down", 30)
    session.key("Down", 40)
    assert session.m_controls.m_combos[pick].m_selected == 1
    click(session, root, "PICK", 100)
    assert session.m_controls.m_combos[pick].m_is_open
    session.key("Escape", 200)
    assert not session.m_controls.m_combos[pick].m_is_open
    assert session.m_requests == []  # the key was the list's, not a frame button's


def test_a_drag_plays_its_start_sound_and_the_drop_sound_by_where_it_ends(tmp_path):
    session, root = play(tmp_path)
    x, y = middle_of(root, "SRC")
    session.move(x, y, 100)
    session.press(110)
    session.move(x + 30, y, 120)
    session.move(*middle_of(root, "ZONE"), 130)
    session.release(140)
    assert guids(session) == [(98870, "drag"), (98871, "drop_ok")]
    session.m_cues.clear()
    session.move(x, y, 200)
    session.press(210)
    session.move(x + 30, y, 220)
    session.move(399, 299, 230)
    session.release(240)
    assert guids(session) == [(98870, "drag"), (98872, "drop_fail")]
