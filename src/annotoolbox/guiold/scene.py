"""A dialog of the old interface as a tree of widgets: every widget with its effective properties (its own over its
templates' and its component's), its text, its background and, once placed, its rectangle on a screen.

``build(files, dialog, state, screen, measure)`` is the entry: a ``SNode`` tree in one of the ``STATES`` on one of
the ``SCREENS``, placed by ``placing.layout``; ``placed.frame_of`` gives what a painter draws. What is inferred (a
card layout's rest page, the text colours) is in docs/ui/old-gui.md; the game's rules are docs/ui/2070/layout.md.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

from ..formats import bkgtiling
from ..uicore.matrices import Rect
from . import designplacing, eventscripts2070, measured, pictures2070, placing, richtext, sizerules2070
from .files import COldGui, SFont, SLook
from .gui2070 import REFERENCE_SIZE, CTemplates, SWidget, is_on, text_setting
from .placing import Measure, SNode
from .values import CLiteralText

# the virtual screens offered: ``UIScaleMode`` 1 (1024 high, the scale is the screen's height / 1024) by aspect, and
# mode 2, which draws 1:1 from 1024 lines up
SCREENS = {"5:4": (1280.0, 1024.0), "4:3": (1365.0, 1024.0), "16:10": (1638.0, 1024.0), "16:9": (1820.0, 1024.0),
           "21:9": (2389.0, 1024.0), "1920x1080 1:1": placing.screen_space(1920, 1080),
           "2560x1440 1:1": placing.screen_space(2560, 1440)}  # fmt: skip
STATE_ORDER = bkgtiling.REST  # the state drawn at rest, the first found
STATES = ("Normal", "Normal+MouseOver", "Normal+MouseButtonDown", "Normal+Disabled", "Checked", "Checked+MouseOver",
          "Checked+MouseButtonDown", "Checked+Disabled")  # fmt: skip


def rest_look(files: COldGui, background: str, state: str = "Normal") -> SLook | None:
    """The state ``state`` of a background, else the one it shows at rest."""
    states = files.background(background) if background else {}
    for name in (state, *STATE_ORDER):
        if name in states:
            return states[name]
    return next(iter(states.values()), None)


def text_of(files: COldGui, props: dict) -> str:
    setting = props.get("TEXTSETTING")
    ident = setting.get("TEXTGUID") if isinstance(setting, dict) else None
    if ident in (None, ""):
        ident = props.get("TEXT")
    ident = ident if isinstance(ident, (str, int)) else None
    is_id = isinstance(ident, str) and not isinstance(ident, CLiteralText) and ident.isdigit() and int(ident) > 0
    if is_id and not files.has_text(ident) and measured.value("missing_text_is_empty"):
        return ""  # [M] nothing is drawn for an id the texts lack (the menu bar's tear-down button, id 142504)
    return files.text(ident)


def text_color_of(files: COldGui, props: dict, state: str) -> tuple[int, int, int] | None:
    """The text colour in ``state`` [R]: disabled ``DISABLEDTEXTCOLOR``; checked (also hovered) or held down
    ``PRESSEDBUTTONTEXTCOLOR``; hovered and not checked ``MOUSEOVERTEXTCOLOR``; else, or where the widget names none,
    ``TEXTCOLOR``."""
    parts = state.split("+")
    if "Disabled" in parts or is_on(props, "DISABLE"):
        key = "DISABLEDTEXTCOLOR"
    elif "Checked" in parts or "MouseButtonDown" in parts:
        key = "PRESSEDBUTTONTEXTCOLOR"
    else:
        key = "MOUSEOVERTEXTCOLOR" if "MouseOver" in parts else ""
    text_settings = text_setting(props)
    if key:
        value = text_settings.get(key)
        value = props.get(key) if value in (None, "") else value  # [I] the dialogs write them in either place
        found = None if value in (None, "") else files.color(value)
        if found is not None:
            return found
    return files.color(text_settings.get("TEXTCOLOR"))


@dataclass
class SPlacing:
    """What placing one dialog needs besides the widgets: the files, the templates, the components, the state."""

    files: COldGui
    templates: CTemplates
    state: str
    measure: Measure
    components: dict[int, SWidget] = field(default_factory=dict)
    sheet: richtext.CStyleSheet = field(default_factory=richtext.CStyleSheet)
    should_size_to_text: bool = True  # a label sized to its text takes the size of the text the dialog holds


def estimate(
    text: str, font: SFont | None, width_px: float, style: richtext.SStyle | None = None
) -> tuple[float, float]:
    """A text's size without a font measure: half a font size per character, lines 1.25 font sizes apart."""
    size = (style.size if style is not None else None) or (font.size if font is not None else 14.0)
    lines = richtext.plain(text).split("\n") or [""]
    per = max(1, int(width_px / (size * 0.55))) if width_px > 0 else 0
    count = sum(max(1, math.ceil(len(line) / per)) if per else 1 for line in lines)
    longest = max(len(line) for line in lines) * size * 0.55
    return (min(longest, width_px) if per else longest), count * size * 1.25


def build(files: COldGui, dialog: SWidget, state: str = "Normal", screen: tuple[float, float] = REFERENCE_SIZE,
          measure: Measure | None = None, should_size_to_text: bool = True) -> SNode:  # fmt: skip
    """The node tree of a dialog with its widgets in ``state`` (where their background has it), placed on the virtual
    screen ``screen`` (``SCREENS``, ``placing.screen_space``); ``measure`` sizes a text in a font (``estimate`` without
    one). ``should_size_to_text`` off places the dialog as designed: its texts are placeholders (``[SEL_HANDLE_...]`` tags the
    game fills in), so no widget takes its size from one."""
    run = SPlacing(
        files, files.templates(), state, measure or estimate, files.components(), files.sheet, should_size_to_text
    )
    root = _tree(run, dialog)
    placing.layout(placing.SPass(run.measure), root, screen)
    return _with_icons(root, placing.client)


def build_design(files: COldGui, dialog: SWidget, screen: tuple[float, float] = REFERENCE_SIZE,
                 measure: Measure | None = None, should_size_to_text: bool = True) -> SNode:  # fmt: skip
    """``build`` at rest with the design-size placing (``designplacing``): what a caller's builders and checks
    read until a dialog has passed against its screenshots."""
    run = SPlacing(
        files, files.templates(), "Normal", measure or estimate, files.components(), files.sheet, should_size_to_text
    )
    root = _tree(run, dialog)
    designplacing.layout(placing.SPass(run.measure), root, screen)
    return _with_icons(root, designplacing.client)


def _tree(run: SPlacing, dialog: SWidget) -> SNode:
    root = _node(run, dialog, None)
    root.is_visible = True  # the game shows a frame when it opens one: the preview is that moment
    _fill(run, root, dialog)
    _follow_groups(root)
    return root


def _with_icons(root: SNode, client_of: Callable[[SNode], Rect]) -> SNode:
    """Each icon's rectangle by the painter's rule (``pictures2070.icon_rect``), in the placing's own client area."""
    for node in root.walk():
        if node.icon is not None:
            subject = pictures2070.SSubject(
                node.kind, node.props, node.background, node.rect, client_of(node), node.icon
            )
            node.icon_rect = pictures2070.icon_rect(subject, node.icon)
    return root


def _resolved(run: SPlacing, widget: SWidget) -> tuple[dict, list[SWidget]]:
    """A widget's properties and children; an ``INSTANCE`` takes its component's under its own (its own win), the
    component's children before its own."""
    props = run.templates.effective(widget)
    ref = str(props.get("STRUCTTEMPLATEREF") or "").strip()
    component = run.components.get(int(ref)) if widget.kind == "INSTANCE" and ref.lstrip("-").isdigit() else None
    if component is None or component is widget:
        return props, widget.children
    base = run.templates.effective(component)
    merged = dict(base)
    for k, value in props.items():
        merged[k] = {**base[k], **value} if isinstance(value, dict) and isinstance(base.get(k), dict) else value
    return merged, [*component.children, *widget.children]


def _node(run: SPlacing, widget: SWidget, parent: SNode | None) -> SNode:
    files = run.files
    props, _ = _resolved(run, widget)
    state = str(props.get("FILLSTATE") or run.state)  # a fill plan's own state for this widget (``fillplans``)
    background = props.get("BACKGROUND")
    background = background if isinstance(background, str) and background not in ("(invalid)", "") else ""
    visible = is_on(props, "VISIBLE", True) and not is_on(props, "HIDDEN")
    look = rest_look(files, background, state)
    stored = placing.stored_extent(props)
    node = SNode(widget, props, stored, text_of(files, props), background, look, visible, local=stored)
    node.text_color = text_color_of(files, props, state)
    node.font = files.fonts.get(str(text_setting(props).get("FONT") or props.get("FONT") or ""))
    node.selector = str(text_setting(props).get("STYLESELECTOR") or props.get("STYLESELECTOR") or "").strip()
    node.style = run.sheet.get(node.selector)
    node.style_align = run.sheet.own_alignment(node.selector)
    if node.style is not None and node.style.is_upper_case:
        node.text = node.text.upper()
    node.icon = files.icon(props.get("ICONGUID")) if str(props.get("ICONGUID", "-1")).strip() != "-1" else None
    node.is_sized_by_text = run.should_size_to_text
    rest = eventscripts2070.rest_scale(widget.events)
    if rest is not None and not is_on(props, "TOGGLED") and not is_on(props, "SCALEFIXED"):
        node.props = {**node.props, "SCALEX": str(rest), "SCALEY": str(rest)}
    node.size_rules = sizerules2070.rules_of(widget.events, files.size_functions)
    node.change_rules = sizerules2070.rules_of(widget.events, files.size_functions, sizerules2070.ON_CHANGE)
    node.is_even_sized = sizerules2070.is_even_sizing(widget.events)
    if parent is not None:
        parent.children.append(node)
    return node


def _fill(run: SPlacing, node: SNode, widget: SWidget, seen: tuple = ()) -> None:
    """The node's children, in ``ZORDER`` (stable: ties keep the file's order); a card layout rests on one page
    (``_rest_page``)."""
    kids = [
        (_node(run, child, node), child)
        for child in (_resolved(run, widget)[1] if widget not in seen else ())  # a component in itself is not followed
    ]
    if node.kind == "CARDLAYOUT":
        _rest_page([kid for kid, _ in kids])  # the file's order: the cards as they are added
    kids.sort(key=lambda kc: _zorder(kc[0]))
    node.children = [k for k, _ in kids]
    for kid, child in kids:
        _fill(run, kid, child, (*seen, widget))


def _rest_page(cards: list[SNode]) -> None:
    """A card layout at rest (docs/ui/2070/layout.md, "The card at rest"): as the cards are added each one whose
    ``VISIBLE`` is on becomes the current one and the others are hidden, so the last visible card in the file's order
    stays; with none visible none shows."""
    last = next((card for card in reversed(cards) if card.is_visible), None)
    for card in cards:
        card.is_visible = card is last


def _follow_groups(root: SNode) -> None:
    """A card layout whose ``BUTTONGROUP`` names a container of buttons shows, on every layout pass, the card at the
    place of the first toggled button among that container's buttons; with none toggled the card stays. A page a fill
    chose (``PAGEFROM``) is the game's own reading and stays."""
    containers = {node.widget.uid: node for node in root.walk() if node.widget.uid is not None}
    for layout in root.walk():
        group = str(layout.props.get("BUTTONGROUP") or "").strip()
        container = containers.get(int(group)) if layout.kind == "CARDLAYOUT" and group.lstrip("-").isdigit() else None
        if container is None or "PAGEFROM" in layout.props:
            continue
        buttons = [kid for kid in container.children if kid.kind == "BUTTON"]
        place = next((i for i, button in enumerate(buttons) if is_on(button.props, "TOGGLED")), None)
        if place is not None and place < len(layout.children):
            for index, card in enumerate(layout.children):
                card.is_visible = index == place


def _zorder(node: SNode) -> int:
    try:
        return int(node.props.get("ZORDER") or 0)
    except (TypeError, ValueError):
        return 0
