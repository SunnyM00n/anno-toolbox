from annotoolbox.guiold import tooltips2070

PROPS = {
    "TOOLTIP": {"TEXT": "5", "ALIGNMENT": "2"},
    "TOOLTIP_DISABLED": {"TEXT": "6"},
    "TOOLTIP_PRESSED": {"TEXT": "-1"},
}
TEXTS = {10_000_005: "normal", 20_000_006: "disabled"}


def text(ident):
    return TEXTS.get(ident, f"#{ident}")


def test_the_text_follows_the_state():
    assert tooltips2070.text_of(text, PROPS) == "normal"
    assert tooltips2070.text_of(text, PROPS, is_disabled=True) == "disabled"
    assert tooltips2070.text_of(text, PROPS, is_toggled=True) == "normal"  # no pressed text
    assert tooltips2070.text_of(text, {"TOOLTIP": {"TEXT": "5"}}, is_disabled=True) == ""
    assert tooltips2070.text_of(text, {"TOOLTIP": {"TEXT": "9"}}) == ""  # a text the pack lacks
    assert tooltips2070.text_of(text, {}) == ""
    assert tooltips2070.alignment_of(PROPS) == "2" and tooltips2070.alignment_of({}) == "0"


def test_it_shows_after_half_a_second_at_once_after_another_and_hides_after_a_fifth():
    timer = tooltips2070.CTooltipTimer()
    timer.hover("a", 0)
    assert timer.shown(499) is None and timer.is_waiting(499)
    assert timer.shown(500) == "a" and not timer.is_waiting(500)
    timer.hover("b", 600)
    assert timer.shown(600) == "b"  # at once, another was showing
    timer.hover(None, 700)
    assert timer.shown(899) == "b" and timer.is_waiting(899)
    assert timer.shown(900) is None
    timer.hover("c", 2000)
    assert timer.shown(2100) is None  # nothing was showing: it waits again


def test_the_five_places_and_the_screen():
    anchor, size, screen = (100, 100, 40, 20), (60, 30), (400, 300)
    place = lambda alignment, at=anchor, mouse=(7, 8): tooltips2070.place(alignment, at, size, mouse, screen)  # noqa: E731
    assert place("0") == (100, 70)
    assert place("1") == (100, 120)
    assert place("3") == (140, 100)
    assert place("2") == (40, 100)
    assert place("4") == (7, 8)
    assert place("0", (100, 5, 40, 20)) == (40, 5)  # does not fit above: to the left of the anchor
    assert place("1", (10, 280, 40, 20)) == (10, 270)  # no room below or left: the left edge, kept on the screen
    assert place("3", (380, 100, 15, 20)) == (320, 100)
    assert place("2", (10, 100, 40, 20)) == (10, 100)  # no room left: at the anchor's left edge
    assert place("4", mouse=(399, 299)) == (340, 270)
