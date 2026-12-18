from annotoolbox.guiold import pages2070
from annotoolbox.guiold.eventscripts2070 import SPageRequest

FOLDER = "data/config/gui/menudefinitions/"
PATHS = [FOLDER + name + ".dlg" for name in (
    "main_menu_00_home", "main_menu_options", "main_menu_06_senate", "main_menu_02_loadsave", "infobar",
)]  # fmt: skip
HOME, OPTIONS, SENATE = PATHS[0], PATHS[1], PATHS[2]


def test_a_page_name_finds_its_dialog_by_the_files_names():
    assert pages2070.resolve("MainMenu.OPTIONS", PATHS) == OPTIONS
    assert pages2070.resolve("MainMenu.HOME", PATHS) == HOME  # the number prefix is ignored
    assert pages2070.resolve("MainMenu.SENATE", PATHS) == SENATE
    assert pages2070.resolve("MAIN_MENU.LoadSave", PATHS) == PATHS[3]
    assert pages2070.resolve("senate", PATHS) == SENATE


def test_a_page_number_goes_through_the_programs_table_and_only_that():
    assert pages2070.resolve("2", PATHS) == HOME and pages2070.resolve("11", PATHS) == SENATE
    assert pages2070.resolve("3", PATHS) == PATHS[3]  # LOAD: the dialog is named loadsave
    assert pages2070.resolve("5", PATHS) == OPTIONS
    for number in ("4", "13", "25", "99"):  # no frame, no name, not a page
        assert pages2070.resolve(number, PATHS) is None


def test_a_number_without_its_file_or_an_unknown_name_is_not_guessed():
    assert pages2070.resolve("9", PATHS) is None  # MISSION_OVERVIEW: no such file here
    assert pages2070.resolve("MainMenu.MAIL_SYSTEM", PATHS) is None
    assert pages2070.resolve("MainMenu.INFOBAR", PATHS) is None  # not a main menu page
    assert pages2070.resolve("", PATHS) is None


def test_push_and_pop_go_forward_and_back_between_home_and_its_pages():
    stack = pages2070.CPageStack(HOME)
    assert stack.apply(SPageRequest("push", "MainMenu.OPTIONS"), PATHS) == OPTIONS
    assert stack.apply(SPageRequest("push", "MainMenu.SENATE"), PATHS) == SENATE
    assert stack.apply(SPageRequest("pop"), PATHS) == OPTIONS
    assert stack.apply(SPageRequest("pop"), PATHS) == HOME
    assert stack.apply(SPageRequest("pop"), PATHS) is None  # the last page stays [I]
    assert stack.m_pages == [HOME]


def test_a_switch_replaces_the_top_and_a_popup_is_a_push():
    stack = pages2070.CPageStack(HOME)
    stack.apply(SPageRequest("push", "MainMenu.OPTIONS"), PATHS)
    assert stack.apply(SPageRequest("switch", "MainMenu.SENATE"), PATHS) == SENATE
    assert stack.m_pages == [HOME, SENATE]
    assert stack.apply(SPageRequest("popup", "MainMenu.OPTIONS"), PATHS) == OPTIONS
    assert stack.m_pages == [HOME, SENATE, OPTIONS]


def test_a_page_fades_in_over_0_3_seconds_on_the_square_of_the_time():
    stack = pages2070.CPageStack(HOME)
    assert stack.fade(0.0) == 1.0 and not stack.is_busy(0.0)  # the first page: no fade
    stack.apply(SPageRequest("push", "MainMenu.OPTIONS"), PATHS, now_ms=1000.0)
    assert stack.fade(1000.0) == 0.0 and stack.fade(1150.0) == 0.25 and stack.fade(1300.0) == 1.0
    assert stack.fade(900.0) == 0.0 and stack.fade(5000.0) == 1.0


def test_a_sub_page_shows_the_blur_panel_over_0_4_seconds_and_the_home_and_map_pages_hide_it():
    stack = pages2070.CPageStack(HOME)
    assert not stack.has_blur() and stack.blur(10_000.0) == 0.0
    stack.apply(SPageRequest("push", "MainMenu.OPTIONS"), PATHS, now_ms=1000.0)
    assert stack.has_blur() and stack.blur(1200.0) == 0.5 and stack.blur(1400.0) == 1.0
    for name in pages2070.HIDES_BLUR:
        hidden = pages2070.CPageStack(f"{FOLDER}main_menu_{name}.dlg")
        assert not hidden.has_blur(), name


def test_the_keys_that_leave_a_page_are_ignored_while_it_fades_in():
    stack = pages2070.CPageStack(HOME)
    stack.apply(SPageRequest("push", "MainMenu.OPTIONS"), PATHS, now_ms=1000.0)
    assert (
        stack.is_busy(1100.0) and stack.is_busy(1399.0) and not stack.is_busy(1400.0)
    )  # the blur's 0.4 s lasts longer
    for key in pages2070.LOCKED_KEYS:
        assert not stack.allows_key(key, 1100.0) and stack.allows_key(key, 1400.0)
    assert stack.allows_key("Tab", 1100.0)  # other keys are not locked
    home = pages2070.CPageStack(HOME)
    home.apply(SPageRequest("pop"), PATHS, now_ms=5.0)  # nothing changed: nothing busy
    assert home.allows_key("Escape", 6.0)


def test_a_request_that_cannot_be_placed_changes_nothing_and_is_listed():
    stack = pages2070.CPageStack(HOME)
    assert stack.apply(SPageRequest("push", "20"), PATHS) is None  # JOIN_GAME has no file in the list
    assert stack.m_pages == [HOME] and stack.m_unresolved == ["20"]
