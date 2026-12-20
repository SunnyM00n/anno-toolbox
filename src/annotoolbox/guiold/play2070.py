"""A placed dialog of 2070's interface played: the pointer's events on its widgets, the effects, sequences, toggle
groups and card pages they start, drags, tooltips, and each widget's state at a moment.

Start at ``CPlaySession(files, root)``: feed it ``move``, ``press`` and ``release`` (either button), ``wheel``, ``key``
and ``leave`` with the time in milliseconds, call ``advance`` before drawing the tree, ``look`` for a widget's state
and ``restore`` when done.
Nothing runs the dialog's Lua or the game's own logic (docs/ui/old-gui-engine.md, "O6: what is built").
"""

from __future__ import annotations

from dataclasses import dataclass

from . import (
    backgrounds,
    cards2070,
    eventscripts2070,
    focus2070,
    input2070,
    placing,
    scene,
    sliders2070,
    sounds2070,
    tooltips2070,
)
from .controls2070 import CControls, nearest
from .gui2070 import is_on
from .motion2070 import CMotion
from .placing import SNode

FIRE_CUES = {"Show": "show", "BeforeHide": "hide"}  # an event -> the role of the sound it plays
SLIDER_KEYS = {"Left": -1, "Down": -1, "Right": 1, "Up": 1, "PageUp": 1, "PageDown": -1}  # [I]
COMBO_KEYS = {"Up": -1, "Down": 1}  # [I]
FOCUS_KINDS = ("SLIDER", "COMBOBOX", "TEXTFIELD")  # [I] the widgets a press gives the keys to


@dataclass
class _SCardRun:
    old: SNode
    new: SNode
    kind: int
    is_flipping: bool
    since_ms: float
    duration_ms: float


@dataclass(frozen=True)
class SLookNow:
    """The state a widget is drawn in, and for a cross-fade the state before it and the time since [R]."""

    state: str
    previous: str = ""
    elapsed_ms: float | None = None
    has_focus: bool = False  # the keyboard's widget: a button draws its ``Keyboardfocus`` state over its own [F]


@dataclass(frozen=True)
class STip:
    text: str
    anchor: tuple
    alignment: str


def _is_effect_panel(card: SNode) -> bool:
    inner = card.children[0] if card.kind == "INSTANCE" and card.children else card
    return inner.kind == "EFFECTPANEL"


class CPlaySession:
    """One placed dialog being played. ``m_unread`` collects the script statements nothing was done for, ``m_cues`` the
    sounds asked for, ``m_requests`` the main menu's page calls (``pages2070`` does them) and ``m_focus`` is the
    keyboard's widget."""

    def __init__(self, files, root: SNode) -> None:
        self.m_files, self.m_root = files, root
        self.m_motion = CMotion()
        self.m_parents = {child: node for node in root.walk() for child in node.children}
        self.m_toggled = {node: True for node in root.walk() if is_on(node.props, "TOGGLED")}
        self.m_hover: SNode | None = None
        self.m_pressed: SNode | None = None
        self.m_unread: dict[str, int] = {}  # statement -> how often an event asked for it
        self.m_tip = tooltips2070.CTooltipTimer()
        self.m_point = (0.0, 0.0)
        self._m_cards: dict[SNode, _SCardRun] = {}
        self._m_visible = {node: node.is_visible for node in root.walk()}
        self._m_pages: dict[SNode, bool] = {}  # a card -> whether it is the one its layout shows
        self._m_drag: tuple[SNode, tuple[float, float]] | None = None  # a source pressed, and where
        self.m_is_dragging = False
        self._m_zones: list[SNode] = []
        self._m_over: SNode | None = None
        self._m_states: dict[SNode, str] = {}
        self._m_fades: dict[SNode, tuple[str, float]] = {}  # a widget -> the state before, when it changed
        self._m_text_colors = {node: node.text_color for node in root.walk()}
        self.m_controls = CControls(root)
        self.m_focus: SNode | None = None
        self.m_cues: list[sounds2070.SCue] = []
        self.m_requests: list[eventscripts2070.SPageRequest] = []
        self._m_held_slider: SNode | None = None
        self._m_right: SNode | None = None  # the widget the right button went down on

    # a widget's properties

    def is_disabled(self, node: SNode | None) -> bool:
        while node is not None:
            if is_on(node.props, "DISABLE"):
                return True
            node = self.m_parents.get(node)
        return False

    def is_toggled(self, node: SNode) -> bool:
        return self.m_toggled.get(node, False)

    def state_of(self, node: SNode) -> str:
        """The state a widget shows: checked, disabled, pressed or hovered (only a button takes the pointer's)."""
        if node in self._m_zones and self.m_is_dragging:
            return "DZ_DropOverHighlight" if node is self._m_over else "DZ_MatchingHighlight"
        kept = str(node.props.get("FILLSTATE") or "")
        is_button = node.kind == "BUTTON"
        checked = self.is_toggled(node) and is_on(node.props, "TOGGLEBUTTON")
        base = "Checked" if checked or kept.startswith("Checked") else "Normal"
        if self.is_disabled(node):
            return f"{base}+Disabled"
        if is_button and node is self._m_right and node is self.m_hover:
            return "Rightclick"  # [F] the state's name; that the right button shows it is [I]
        if is_button and node is self.m_pressed and node is self.m_hover:
            return f"{base}+MouseButtonDown"
        if is_button and node in (self.m_pressed, self.m_hover) and not self.m_is_dragging:
            return f"{base}+MouseOver"
        return kept or base

    # events

    def chain(self, node: SNode | None) -> list[SNode]:
        """A widget and its ancestors, nearest first."""
        out = []
        while node is not None:
            out.append(node)
            node = self.m_parents.get(node)
        return out

    def find(self, node: SNode, path: str) -> SNode | None:
        """The widget a script's ``GetWindow(path)`` reaches from ``node``: ``..`` the parent, else a child by name."""
        found: SNode | None = node
        for part in path.split("/") if path else []:
            if found is None:
                break
            if part == "..":
                found = self.m_parents.get(found)
            else:
                found = next((child for child in found.children if child.widget.path_id == part), None)
        return found

    def fire(self, node: SNode, event: str, now_ms: float, is_on: bool = False) -> None:
        """What an event of a widget starts: its sound, its sequence's part, then its scripts' actions."""
        if event in FIRE_CUES:
            self.sound(node, FIRE_CUES[event], now_ms)
        path = str(node.props.get("EVENT_REACTION_SEQUENCE") or "").strip()
        sequence = self.m_files.sequence(path) if path else None
        if sequence is not None:  # a name with no file starts nothing [R]
            self.m_motion.play_sequence(node, sequence, event, now_ms)
        for entry in node.widget.events:
            if entry.type != event or entry.script is None:
                continue
            script = eventscripts2070.read(entry.script)
            for statement in script.unread:
                self.m_unread[statement] = self.m_unread.get(statement, 0) + 1
            for action in script.actions:
                self._act(node, action, now_ms, is_on)

    def _act(self, sender: SNode, action: eventscripts2070.SAction, now_ms: float, is_on: bool) -> None:
        if action.guard is not None:
            what, wanted = action.guard
            found = {"enabled": not self.is_disabled(sender), "toggled": self.is_toggled(sender), "on": is_on}[what]
            if found != wanted:
                return
        target = self.find(sender, action.path)
        if target is None:
            return
        if action.kind == "menu" and action.request is not None:
            self.m_requests.append(action.request)
        elif action.kind == "stop":
            self.m_motion.stop(target, now_ms)
        elif action.kind == "page":
            card = next((child for child in target.children if child.widget.path_id == action.child), None)
            if card is not None:
                self.show_card(target, card, now_ms)
        elif action.effect is not None and not (action.needs_enabled and self.is_disabled(target)):
            if action.does_stop:
                self.m_motion.stop(target, now_ms)
            self.m_motion.play(target, action.effect, now_ms)

    def sound(self, node: SNode, role: str, now_ms: float) -> None:
        """List the sound a role of a widget plays (nothing is played: ``sounds2070``)."""
        found = sounds2070.cue(node, role, now_ms)
        if found is not None:
            self.m_cues.append(found)

    def start(self, now_ms: float) -> None:
        """The dialog opens: every shown widget's ``Show``, parents first."""
        self._fire_shown(self.m_root, "Show", now_ms)
        self._refresh(now_ms)

    def _fire_shown(self, node: SNode, event: str, now_ms: float) -> None:
        if self._is_shown(node):
            self.fire(node, event, now_ms)
            for child in node.children:
                self._fire_shown(child, event, now_ms)

    def _is_shown(self, node: SNode) -> bool:
        return self._m_pages.get(node, self._m_visible.get(node, node.is_visible))

    # cards

    def shown_card(self, layout: SNode) -> SNode | None:
        return next((card for card in layout.children if self._is_shown(card)), None)

    def show_card(self, layout: SNode, card: SNode, now_ms: float) -> None:
        """A card layout shows another of its cards, with its transition."""
        old = self.shown_card(layout)
        if old is card or card not in layout.children:
            return
        for child in layout.children:
            self._m_pages[child] = child is card
        self._m_cards.pop(layout, None)
        kind = int(placing.prop(layout, "TRANSITIONTYPE") or 0)
        duration = float(placing.prop(layout, "TRANSITIONDURATION", "300") or 0)
        if old is not None:
            flips = _is_effect_panel(old) and _is_effect_panel(card)
            if duration > 0 and cards2070.lasts(kind, flips):
                self._m_cards[layout] = _SCardRun(old, card, kind, flips, now_ms, duration)
            self._fire_shown_card(old, "BeforeHide", now_ms)
        self._fire_shown_card(card, "Show", now_ms)

    def _fire_shown_card(self, card: SNode, event: str, now_ms: float) -> None:
        self.fire(card, event, now_ms)
        for child in card.children:
            self._fire_shown(child, event, now_ms)

    def _card_looks(self, now_ms: float) -> dict[SNode, cards2070.SCardLook]:
        out = {card: cards2070.PLAIN if shown else cards2070.HIDDEN for card, shown in self._m_pages.items()}
        for layout, run in list(self._m_cards.items()):
            share = (now_ms - run.since_ms) / run.duration_ms
            size = placing.client(layout)[2:]
            out[run.old], out[run.new] = cards2070.card_looks(run.kind, share, size, run.is_flipping)
            if share >= 1.0:
                del self._m_cards[layout]
        return out

    # the pointer

    def move(self, x: float, y: float, now_ms: float) -> None:
        self.m_point = (x, y)
        self.advance(now_ms)
        found = input2070.hit(self.m_root, x, y)
        if self._m_drag is not None and not self.m_is_dragging:
            source, (from_x, from_y) = self._m_drag
            if max(abs(x - from_x), abs(y - from_y)) > input2070.drag_threshold(source):
                self.m_is_dragging, self._m_zones = True, input2070.drop_zones(self.m_root)
                self.sound(source, "drag", now_ms)
        if self.m_is_dragging:
            self._m_over = input2070.zone_at(self._m_zones, x, y)
        if self._m_held_slider is not None:
            self.set_slider(self._m_held_slider, sliders2070.value_at(self._m_held_slider, x, y), now_ms)
        self._enter(found, now_ms)
        self._refresh(now_ms)

    def leave(self, now_ms: float) -> None:
        """The pointer left the dialog."""
        self._enter(None, now_ms)
        self.m_pressed, self._m_drag, self.m_is_dragging = None, None, False
        self._m_held_slider, self._m_right = None, None
        self._refresh(now_ms)

    def _enter(self, found: SNode | None, now_ms: float) -> None:
        before = self.m_hover
        if found is before:
            return
        self.m_hover = found
        if self.m_is_dragging:  # the dialogs hold their hover animations during a drag [F]
            return
        old_area, new_area = self.chain(before), self.chain(found)
        if before is not None:
            self.fire(before, "MouseExit", now_ms)
        for node in old_area:
            if node not in new_area:
                self.fire(node, "MouseExitArea", now_ms)
        for node in reversed(new_area):
            if node not in old_area:
                self.fire(node, "MouseEnterArea", now_ms)
        if found is not None:
            self.fire(found, "MouseEnter", now_ms)
        self.m_tip.hover(self._tip_owner(found), now_ms)

    def press(self, now_ms: float, is_right_button: bool = False) -> None:
        """The left (``is_right`` False) or the right button goes down on the widget under the pointer."""
        if self._close_list(now_ms):  # an open list takes the press, whether it picks a row or not [I]
            return
        node = self.m_hover
        if node is None:
            return
        if is_right_button:
            self._m_right = node
            self._refresh(now_ms)
            return
        self.m_pressed = node
        self._take_focus(node, now_ms)
        source = next((item for item in self.chain(node) if input2070.is_drag_source(item)), None)
        self._m_drag = None if source is None else (source, self.m_point)
        self.m_tip.hover(None, now_ms)
        if not self.is_disabled(node):
            self.fire(node, "MouseDown", now_ms)
            self._press_slider(node, now_ms)
            if is_on(node.props, "AUTODOWN"):
                self._click(node, now_ms)
        self._refresh(now_ms)

    def release(self, now_ms: float, is_right_button: bool = False) -> None:
        if is_right_button:
            node, self._m_right = self._m_right, None
            if node is not None and node is self.m_hover and not self.is_disabled(node):
                self.sound(node, "right_click", now_ms)
                self.fire(node, "RightClick", now_ms)  # [I] the old editor's ``OnRightClick`` without its ``On``
            self._refresh(now_ms)
            return
        node, self.m_pressed = self.m_pressed, None
        was_dragging, self.m_is_dragging, self._m_drag = self.m_is_dragging, False, None
        over, self._m_zones, self._m_over = self._m_over, [], None
        slider, self._m_held_slider = self._m_held_slider, None
        if slider is not None:
            self.sound(slider, "release", now_ms)
        if node is not None and was_dragging:
            self._drop(node, over, now_ms)
        elif node is not None and self.is_disabled(node):
            if node is self.m_hover:
                self.sound(node, "click_disabled", now_ms)
        elif node is not None:
            self.fire(node, "MouseUp", now_ms)  # [I] before the click
            if node is self.m_hover and not is_on(node.props, "AUTODOWN"):
                self._click(node, now_ms)
        self._refresh(now_ms)

    def _drop(self, node: SNode, zone: SNode | None, now_ms: float) -> None:
        """A drag ended: its source's drop sound, ok over a zone and refused elsewhere [I: every zone accepts]."""
        source = next((item for item in self.chain(node) if input2070.is_drag_source(item)), node)
        self.sound(source, "drop_ok" if zone is not None else "drop_fail", now_ms)

    def _click(self, node: SNode, now_ms: float) -> None:
        turned_off = False
        if node.kind == "BUTTON" and is_on(node.props, "TOGGLEBUTTON"):
            was_on = self.is_toggled(node)
            self.toggle(node, now_ms)
            turned_off = was_on and not self.is_toggled(node)
        self.sound(node, "click_off" if turned_off else "click", now_ms)
        combo = nearest(self.chain(node), "COMBOBOX")
        if combo is not None:
            self.m_controls.m_combos[combo].toggle()
        self.fire(node, "Click", now_ms)
        self.fire(node, "MouseClick", now_ms)

    def group_of(self, node: SNode) -> list[SNode]:
        """The toggle buttons of a widget's ``GROUP`` in the dialog, itself among them."""
        group = str(node.props.get("GROUP") or "").strip()
        if not group:
            return [node]
        return [
            item
            for item in self.m_root.walk()
            if item.kind == "BUTTON" and str(item.props.get("GROUP") or "").strip() == group
        ]

    def toggle(self, node: SNode, now_ms: float) -> None:
        """A toggle button is clicked: it turns over; in a group it turns on and the others off [I: the one that is on
        stays on]."""
        members = self.group_of(node)
        turned_on = True if len(members) > 1 else not self.is_toggled(node)
        if turned_on == self.is_toggled(node):
            return
        for other in members:
            if other is not node and self.is_toggled(other):
                self.m_toggled[other] = False
                self.fire(other, "ButtonToggled", now_ms, is_on=False)
        self.m_toggled[node] = turned_on
        self.fire(node, "ButtonToggled", now_ms, is_on=turned_on)
        self._follow_group(node, members, now_ms)

    def _follow_group(self, node: SNode, members: list[SNode], now_ms: float) -> None:
        """A card layout whose ``BUTTONGROUP`` is the buttons' container shows the card of the toggled button's place
        [I]."""
        container = self.m_parents.get(node)
        if container is None or container.widget.uid is None or not self.is_toggled(node):
            return
        for layout in self.m_root.walk():
            if layout.kind == "CARDLAYOUT" and placing.prop(layout, "BUTTONGROUP") == str(container.widget.uid):
                index = [item for item in members if self.m_parents.get(item) is container].index(node)
                if index < len(layout.children):
                    self.show_card(layout, layout.children[index], now_ms)

    # focus and keys

    def _is_usable(self, node: SNode) -> bool:
        return all(self._is_shown(item) for item in self.chain(node)) and not self.is_disabled(node)

    def set_focus(self, node: SNode | None, now_ms: float) -> None:
        """Give the keyboard to a widget (None: to none); the old and the new one get ``KeyboardFocusChanged``."""
        if node is self.m_focus:
            return
        old, self.m_focus = self.m_focus, node
        for item in (old, node):
            if item is not None:
                self.fire(item, "KeyboardFocusChanged", now_ms)
        self._refresh(now_ms)

    def _take_focus(self, node: SNode, now_ms: float) -> None:
        """A press gives the focus to the nearest widget above it that Tab visits or that takes keys, else takes it
        away [I]."""
        found = next(
            (item for item in self.chain(node) if item.kind in FOCUS_KINDS or is_on(item.props, "TABSTOP")), None
        )
        self.set_focus(found if found is not None and self._is_usable(found) else None, now_ms)

    def key(self, name: str, now_ms: float, is_shift_held: bool = False) -> None:
        """A key went down: Tab walks the focus, the arrows move a focused slider or combo box, Space clicks the focused
        button, Return and Escape press the button the frame names. Names are ``focus2070``'s (``Tab``, ``Return``,
        ``Escape``, ``Space``) and ``Left`` ``Right`` ``Up`` ``Down`` ``PageUp`` ``PageDown``."""
        if name == focus2070.TAB:
            order = focus2070.tab_order(self.m_root, self._is_shown)
            self.set_focus(focus2070.step(order, self.m_focus, is_shift_held), now_ms)
            return
        self.fire(self.m_focus or self.m_root, "KeyPressed", now_ms)
        if self._key_control(name, now_ms):
            return
        focused = self.m_focus
        if name == focus2070.SPACE:
            is_button = focused is not None and focused.kind == "BUTTON" and self._is_usable(focused)
            button = focused if is_button else None
        else:
            button = focus2070.key_button(self.m_root, name, self._is_usable)
        if button is not None:
            self._click(button, now_ms)
        self._refresh(now_ms)

    def _key_control(self, name: str, now_ms: float) -> bool:
        """A key for a slider or combo box that has the focus (or an open list); True when it took it."""
        focus = self.m_focus
        listed = self.m_controls.open_combo()
        if listed is not None and name in (focus2070.ESCAPE, focus2070.RETURN):
            self.m_controls.m_combos[listed].m_is_open = False
            return True
        if focus is None or self.is_disabled(focus):
            return False
        if focus.kind == "SLIDER" and name in SLIDER_KEYS:
            direction = SLIDER_KEYS[name]
            self.set_slider(
                focus, sliders2070.stepped(focus, self.slider_value(focus), direction, name.startswith("Page")), now_ms
            )
            return True
        if focus.kind == "COMBOBOX" and name in COMBO_KEYS:
            if self.m_controls.m_combos[focus].step(COMBO_KEYS[name]):
                self.fire(focus, "SelectionChanged", now_ms)
            return True
        return False

    # the pointer's wheel, sliders and combo boxes

    def wheel(self, x: float, y: float, notches: float, now_ms: float, is_horizontal: bool = False) -> None:
        """The wheel turned ``notches`` over a point (positive: away from the user). The widget under it gets
        ``MouseWheelMoved``; a slider with ``SLIDER_ENABLE_WHEEL`` takes it, else the nearest scroll box that can move."""
        found = input2070.hit(self.m_root, x, y)
        if found is None or notches == 0 or self.m_controls.open_combo() is not None:
            return
        self.fire(found, "MouseWheelMoved", now_ms)
        chain = self.chain(found)
        slider = nearest(chain, "SLIDER")
        if slider is not None and sliders2070.has_wheel(slider) and not self.is_disabled(slider):
            value = sliders2070.stepped(slider, self.slider_value(slider), 1 if notches > 0 else -1)
            self.set_slider(slider, value, now_ms)
        else:
            self.m_controls.scroll(chain, notches, is_horizontal)

    def slider_value(self, node: SNode) -> float:
        return self.m_controls.m_sliders[node]

    def set_slider(self, node: SNode, value: float, now_ms: float) -> bool:
        """A slider takes a value; True when it changed (``SliderValueChanged``, and its move sound)."""
        value = sliders2070.clamped(node, value)
        if value == self.m_controls.m_sliders[node]:
            return False
        self.m_controls.m_sliders[node] = value
        self.sound(node, "move", now_ms)
        self.fire(node, "SliderValueChanged", now_ms)
        return True

    def _press_slider(self, node: SNode, now_ms: float) -> None:
        slider = nearest(self.chain(node), "SLIDER")
        if slider is not None:
            self._m_held_slider = slider
            self.sound(slider, "press", now_ms)
            self.set_slider(slider, sliders2070.value_at(slider, *self.m_point), now_ms)

    def set_items(self, node: SNode, items: list[str]) -> None:
        """The entries of a combo box: the dialog holds none, its code fills them (``combos2070``)."""
        self.m_controls.m_combos[node].m_items = list(items)

    def _close_list(self, now_ms: float) -> bool:
        """A press while a list is open: the row under it is taken, else the list shuts; True when one was open."""
        listed = self.m_controls.open_combo()
        if listed is None:
            return False
        combo = self.m_controls.m_combos[listed]
        row = combo.row_at(listed, *self.m_point)
        if row is None:
            combo.m_is_open = False
        elif combo.select(row):
            self.fire(listed, "SelectionChanged", now_ms)
        return True

    # tooltips

    def _tip_owner(self, node: SNode | None) -> SNode | None:
        """The widget whose tooltip the pointer on ``node`` asks for: itself, else [I] its nearest ancestor with one."""
        for item in self.chain(node):
            if self._tip_text(item):
                return item
        return None

    def _tip_text(self, node: SNode) -> str:
        return tooltips2070.text_of(self.m_files.text, node.props, self.is_disabled(node), self.is_toggled(node))

    def tooltip(self, now_ms: float) -> STip | None:
        """The tooltip showing now: its text, what it stands by and on which side."""
        owner = self.m_tip.shown(now_ms)
        if not isinstance(owner, SNode):
            return None
        uid, name = tooltips2070.anchor_of(owner.props)
        anchor = next(
            (
                item
                for item in self.m_root.walk()
                if (uid and str(item.widget.uid) == uid) or (name and item.widget.path_id == name)
            ),
            owner,
        )
        return STip(self._tip_text(owner), anchor.rect, tooltips2070.alignment_of(owner.props))

    # the frame of a moment

    def _refresh(self, now_ms: float) -> None:
        """Note the widgets whose state changed, for their cross-fade and their text colour."""
        for node in self.m_root.walk():
            state = self.state_of(node)
            before = self._m_states.get(node, str(node.props.get("FILLSTATE") or "Normal"))
            if state == before:
                continue
            self._m_states[node] = state
            since = now_ms
            running = self._m_fades.get(node)
            if running is not None and running[0] == state and backgrounds.blends(before, state):
                since = now_ms - backgrounds.reversed_start(now_ms - running[1])  # turned round [R]
            self._m_fades[node] = (before, since)
            color = scene.text_color_of(self.m_files, node.props, state)
            node.text_color = color if state != "Normal" else self._m_text_colors[node]

    def look(self, node: SNode, now_ms: float) -> SLookNow:
        state = self._m_states.get(node) or str(node.props.get("FILLSTATE") or "Normal")
        fade = self._m_fades.get(node)
        has_focus = node is self.m_focus
        if fade is None or now_ms - fade[1] >= backgrounds.BLEND_MS:
            return SLookNow(state, has_focus=has_focus)
        return SLookNow(state, fade[0], now_ms - fade[1], has_focus)

    def advance(self, now_ms: float) -> None:
        """Write the moment's values into the tree, for the painter."""
        self.m_motion.apply(now_ms, self._card_looks(now_ms), self.m_controls.shifts())

    def is_busy(self, now_ms: float) -> bool:
        """Whether a later moment draws something else: a motion, a card, a cross-fade or a tooltip's delay."""
        fading = any(now_ms - since < backgrounds.BLEND_MS for _, since in self._m_fades.values())
        return self.m_motion.is_busy() or bool(self._m_cards) or fading or self.m_tip.is_waiting(now_ms)

    def restore(self) -> None:
        """The tree as designed again."""
        self.m_motion.restore()
        for node, visible in self._m_visible.items():
            node.is_visible = visible
        for node, color in self._m_text_colors.items():
            node.text_color = color
