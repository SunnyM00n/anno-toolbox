import pytest

from annotoolbox.guiold import effects2070, eventscripts2070
from annotoolbox.guiold.gui2070 import SEvent


def test_a_shared_call_under_its_guard():
    script = eventscripts2070.read("if(arg.Sender.Enabled) then\n\tMainMenuUtils.ButtonScaleUp(arg.Sender);\nend;")
    [action] = script.actions
    assert (action.kind, action.path, action.guard) == ("effect", "", ("enabled", True))
    assert action.effect == effects2070.SHARED["MainMenuUtils.ButtonScaleUp"].effect and action.needs_enabled
    assert not script.unread


def test_an_else_turns_the_guard_round_and_not_negates_it():
    text = (
        "if(arg.Sender.Toggled) then MainMenuUtils.HighlightButton(arg.Sender); else "
        "MainMenuUtils.UnhighlightButton(arg.Sender); end;"
    )
    assert [a.guard for a in eventscripts2070.read(text).actions] == [("toggled", True), ("toggled", False)]
    text = "if (not arg.Sender.Toggled) then MainMenuUtils.ButtonScaleDown(arg.Sender) end"
    assert eventscripts2070.read(text).actions[0].guard == ("toggled", False)


def test_main_menu_page_calls_become_requests_and_other_menu_calls_stay_unread():
    text = (
        "GetMainMenu():PushMainMenuPage(MainMenu.OPTIONS); GetMainMenu():PopMainMenuPage();"
        "GetMainMenu() : SwitchMainMenuPage(9); GetMainMenu():ShowPopupPage(MainMenu.SENATE);"
        "GetMainMenu():IsPageVisible(MainMenu.HOME);"
    )
    script = eventscripts2070.read(text)
    assert [(a.kind, a.request) for a in script.actions] == [
        ("menu", eventscripts2070.SPageRequest("push", "MainMenu.OPTIONS")),
        ("menu", eventscripts2070.SPageRequest("pop", "")),
        ("menu", eventscripts2070.SPageRequest("switch", "9")),
        ("menu", eventscripts2070.SPageRequest("popup", "MainMenu.SENATE")),
    ]
    assert script.unread == ["GetMainMenu():IsPageVisible(MainMenu.HOME)"]
    guarded = eventscripts2070.read("if(arg.Sender.Enabled) then GetMainMenu():PopMainMenuPage(); end;")
    assert guarded.actions[0].guard == ("enabled", True) and guarded.actions[0].request.op == "pop"


def test_a_card_page_through_a_local_window():
    text = (
        'if (arg.ID == 1) then local pages = arg.Sender:GetWindow("../../PAGES"); '
        'pages.ActivatedChild = pages:GetWindow("SETTINGS_PAGE"); end'
    )
    [action] = eventscripts2070.read(text).actions
    assert (action.kind, action.path, action.child, action.guard) == (
        "page",
        "../../PAGES",
        "SETTINGS_PAGE",
        ("on", True),
    )
    text = 'arg.Sender.ActivatedChild = arg.Sender:GetWindow("FRONT");'
    assert eventscripts2070.read(text).actions[0].child == "FRONT"


def test_a_stop_a_fade_and_a_turning_ring():
    text = "arg.Sender.Alpha = 0;\narg.Sender:StopAllFx();\narg.Sender:StartFx(FxAlpha(1, Fx.EaseIn, 0.2, arg.Sender));"
    assert [a.kind for a in eventscripts2070.read(text).actions] == ["effect", "stop", "effect"]
    ring = "arg.Sender.Rotation = 0;\nGUI.StartFx(FxLoop(-1, FxRotate(0, 0, -3.14, Fx.Linear, 1.8, arg.Sender)), arg.Sender)"
    turn = eventscripts2070.read(ring).actions[1].effect
    assert turn.is_loop and turn.to["rotation"] < 0 and turn.seconds == 1.8


@pytest.mark.parametrize(
    "text",
    [
        "GetMainMenu():IsPageVisible(MainMenu.HOME);",
        "if GUI.IsDndInProgress() then MainMenuUtils.ButtonScaleUp(arg.Sender); end",
        "for child in arg.Sender.Children do MainMenuUtils.ButtonScaleUp(child) end",
        "MainMenuUtils.Unknown(arg.Sender)",
        'pages.ActivatedChild = pages:GetWindow("X")',
    ],
)
def test_what_it_does_not_know_is_listed_and_nothing_is_done(text):
    script = eventscripts2070.read(text)
    assert not script.actions and script.unread


def test_comments_and_empty_scripts_give_nothing():
    assert eventscripts2070.read(None).actions == []
    commented = "--MainMenuUtils.CheckBoxMouseEnter(arg.Sender);\n--[[ arg.Sender:StopAllFx() ]]"
    script = eventscripts2070.read(commented)
    assert not script.actions and not script.unread


def test_the_rest_scale_is_what_the_mouse_exit_script_scales_to_unless_it_is_the_toggled_branch():
    leave = eventscripts2070.rest_scale(
        [
            SEvent(
                "MouseExit", "x", "if (not arg.Sender.Toggled) then\n\tMainMenuUtils.ButtonScaleDown(arg.Sender);\nend"
            )
        ]
    )
    assert leave == 0.8
    toggled = SEvent("MouseExit", "x", "if (arg.Sender.Toggled) then MainMenuUtils.ButtonScaleDown(arg.Sender) end")
    assert eventscripts2070.rest_scale([toggled]) is None
    enter = SEvent("MouseEnter", "x", "MainMenuUtils.ButtonScaleUp(arg.Sender);")
    assert eventscripts2070.rest_scale([enter, SEvent("MouseExit", "y", "arg.Sender.Alpha = 1")]) is None
