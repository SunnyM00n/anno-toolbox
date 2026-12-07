from tests.guiold.guioldfakes import node_of, played_dialog, window

from annotoolbox.guiold import sounds2070


def test_a_role_reads_its_property_and_zero_is_silent(tmp_path):
    body = window(
        "BUTTON", "B", 0, 0, 50, 20, "<SOUNDGUIDCLICK>98812</SOUNDGUIDCLICK><SOUNDGUIDCLICKOFF>0</SOUNDGUIDCLICKOFF>"
    )
    button = node_of(played_dialog(tmp_path, body)[1], "B")
    assert sounds2070.guid_of(button, "click") == 98812
    assert sounds2070.guid_of(button, "click_off") == 0
    assert sounds2070.cue(button, "click_off", 5) is None
    assert sounds2070.cue(button, "click", 5) == sounds2070.SCue(98812, "click", "B", 5)


def test_a_button_without_a_click_clicks_with_the_standard_sound_and_other_roles_stay_silent(tmp_path):
    root = played_dialog(tmp_path, window("BUTTON", "B", 0, 0, 50, 20))[1]
    button = node_of(root, "B")
    assert sounds2070.guid_of(button, "click") == sounds2070.STANDARD_CLICK == 98800
    assert sounds2070.guid_of(button, "click_off") == sounds2070.guid_of(button, "hide") == 0


def test_a_role_a_kind_lacks_is_silent(tmp_path):
    body = window(
        "PANEL", "P", 0, 0, 50, 20, "<SOUNDGUIDCLICK>98812</SOUNDGUIDCLICK><SOUNDGUIDSHOW>98872</SOUNDGUIDSHOW>"
    )
    panel = node_of(played_dialog(tmp_path, body)[1], "P")
    assert sounds2070.guid_of(panel, "click") == 0  # a click sound belongs to a button
    assert sounds2070.guid_of(panel, "show") == 98872  # show and hide to any widget


def test_there_is_no_hover_role():
    assert not any("over" in role or "enter" in role for role in sounds2070.ROLES)
