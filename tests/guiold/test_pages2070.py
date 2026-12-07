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


def test_a_number_or_an_unknown_name_is_not_guessed():
    assert pages2070.resolve("9", PATHS) is None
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


def test_a_request_that_cannot_be_placed_changes_nothing_and_is_listed():
    stack = pages2070.CPageStack(HOME)
    assert stack.apply(SPageRequest("push", "20"), PATHS) is None
    assert stack.m_pages == [HOME] and stack.m_unresolved == ["20"]
