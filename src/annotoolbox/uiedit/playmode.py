"""The UI editor's Play mode (Qt): the Design / Play switch (toolbar, View menu, F5 and Shift+F5), the preview's pointer
and keys taken by the input (``playinput``) while it is on, what they set laid out (``playstate``), the info tip and
the keyboard focus drawn over the preview, the scene's start animation played, and the choices the game keeps
written to the Preview settings (``CStore.set(..., play=True)``). docs/ui-editor.md "Play mode".

``install(window, view_menu)`` is the window's entry; ``CPlayController`` the mode; ``CPlayedList`` the Preview
settings' list of the choices. Play mode never edits the file; Design mode never writes to the store.
"""

from __future__ import annotations

import time

from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

from ..infra.i18n import N_, tr
from ..suite import widgets
from ..uiengine import (
    animationrun,
    animations,
    backdrop,
    bindings,
    focus,
    playinput,
    playstate,
    previewdefaults,
    textentry,
)
from ..uiengine.components import interactions, tipshow
from ..uiengine.layout import apply
from ..uiengine.playinput import SOutcome
from ..uiengine.scopevalues import ADDED, ANIMATION
from . import canvas, phoenixdraw, playswitch, soundplay, tipcard
from .playtyping import CPlayTyping

FOCUS = (120, 255, 160)
STEP_MS = 33  # the start animation's frame; an info tip has no rest time (the game's code has none)
BEAT_MS = int(interactions.HEARTBEAT * 1000)  # the clock of the sprite and list animations
LIST_ROW = 28.0  # a row of an open combo box's list, reference pixels [I]
# Qt's keys by the names ``focus.route`` takes, and the arrows as the pad's D-pad
QT_KEYS = {Qt.Key.Key_Up: "Up", Qt.Key.Key_Down: "Down", Qt.Key.Key_Left: "Left", Qt.Key.Key_Right: "Right",
           Qt.Key.Key_Tab: "Tab", Qt.Key.Key_Backtab: "Backtab", Qt.Key.Key_Return: "Return",
           Qt.Key.Key_Enter: "Enter", Qt.Key.Key_Space: "Space"}  # fmt: skip
PAD_ARROWS = {"Up": "DpadUp", "Down": "DpadDown", "Left": "DpadLeft", "Right": "DpadRight"}


class CPlayController(CPlayTyping, QObject):
    """Play mode of one UI window: on or off, what the input set (``state``), the choices the store holds; typing is
    ``playtyping.CPlayTyping``."""

    def __init__(self, window) -> None:
        super().__init__(window)
        self.m_window, self.m_active = window, False
        self.m_state = playstate.CPlayState()
        self.m_store: previewdefaults.CStore | None = None
        self.m_choices: dict = {}
        self.m_pointer: QPointF | None = None  # in the reference space
        self.m_pressed: playstate.Trail | None = None  # the widget a press went to, until the release
        self.m_focus: playstate.Trail | None = None  # the keyboard's widget
        self.m_is_pad = False  # View > Arrow keys as the D-pad
        self.m_tip = tipcard.CTipView()  # the info tip on show
        self.m_widget_at = QPointF()  # the pointer in the preview widget's pixels (where a tip with no area hangs)
        self.m_sounds = soundplay.CSoundPlayer(window)  # plays the sounds heard when View > Play the UI sounds is on
        self._m_heard = 0  # how many of the session's sounds were handed to the player
        self._m_rest = QTimer(self, singleShot=True, interval=0)  # the tip of the last move, once the moves are in
        self._m_rest.timeout.connect(self._show_tip)
        self._m_intro, self._m_intro_seconds = None, 0.0  # the start animation being played: (guid, seconds)
        self._m_call: animationrun.SCall | None = None  # the show or hide call being run
        self._m_clock = QTimer(self, interval=STEP_MS)
        self._m_clock.timeout.connect(self._tick)
        self._m_ages = QTimer(self, interval=STEP_MS)  # the animations a change started, played over time
        self._m_ages.timeout.connect(self._age_step)
        self._m_still = None  # the latest change whose animations were found standing still
        self._m_is_waiting, self._m_longest = False, {}  # a layout asked for while one runs; each file's play span
        self._m_has_timer = False
        self._m_keys: tuple = (None, set())  # the files the shown frame placed
        self.m_drag: playinput.SDrag | None = None  # a scroll bar's handle or a draggable button being dragged
        self.m_session = interactions.SSession()  # the interaction components' state for the session
        self.m_carry: interactions.SCarry | None = None  # a press on a ``Drag`` widget
        self.m_press_values: dict = {}  # what the press held gives the widgets (an ``AutoClose``'s ``Close``)
        self.m_down: tuple[frozenset, frozenset] = (frozenset(), frozenset())  # trails a left, a right press landed on
        self.m_edit: textentry.SEdit | None = None  # the text field or search box being typed in
        self.m_edit_trail: playstate.Trail | None = None
        self.m_rules = textentry.SRules()
        self.m_clipboard = ""  # the text fields' own clipboard (Ctrl+C, X, V)
        self.m_is_overwriting = False  # Insert: a typed character replaces the one at the caret
        self.m_pick: int | None = None  # the entry Up and Down chose in the search box being typed in
        self.m_pulse: dict = {}  # events a key fired (``AcceptTextInput``), held until the next key or press
        self._m_beat = QTimer(self, interval=BEAT_MS)  # the sprite and list animations' clock
        self._m_beat.timeout.connect(self._beat)
        self._m_zero = time.monotonic()

    # the switch

    def set_active(self, is_on: bool) -> None:
        """Play mode on or off; off shows the file as designed again (what was set stays for the next time)."""
        window = self.m_window
        for action, checked in (
            (getattr(window, "play_mode_action", None), is_on),
            (getattr(window, "design_mode_action", None), not is_on),
        ):
            if action is not None:
                action.setChecked(checked)
        if is_on == self.m_active:
            return
        self.m_active = is_on
        playinput.forget()
        focus.forget()
        self.m_state.m_passing.clear()
        self.m_pressed, self.m_focus, self._m_heard = None, None, 0
        self.m_tip.clear()
        self.m_session.clear()
        self.m_carry, self.m_press_values = None, {}
        self.m_down, self.m_edit, self.m_edit_trail, self.m_pulse = (frozenset(), frozenset()), None, None, {}
        if is_on:
            self._m_zero = time.monotonic()
            self._m_beat.start()
            self._start_intro()
            self._apply()
            window.statusBar().showMessage(tr("ui.play_on"))
        else:
            self._m_beat.stop()
            self._stop_intro()
            self._m_ages.stop()
            self.m_drag = None
            window._when_idle(lambda: window._set_view(play=None))
            window.statusBar().showMessage(tr("ui.play_off"))
        window.preview.update()

    def file(self) -> str:
        doc = self.m_window.doc
        return doc.m_key if doc is not None else ""

    def _apply(self, outcome: SOutcome | None = None) -> None:
        """Lay the preview out with what the input set (only the placings it reaches are placed again)."""
        if outcome is not None:
            before = self.m_state.entries(self.file())
            for trail, path, value in outcome.kept:
                self.m_state.keep(self.file(), trail, path, value)
            for trail, first in outcome.scrolls:
                self.m_state.scroll(self.file(), trail, first)
            for trail, shown in outcome.removals:
                self.m_state.remove(self.file(), trail, shown)
            self.m_state.touch(self.file(), before, self.m_state.entries(self.file()), time.monotonic())
        if self.m_active:
            self._lay_out(is_whole=outcome is not None and bool(outcome.choices))
        store = self.m_store
        if outcome is not None and store is not None:
            for name, value in outcome.choices.items():
                store.set(name, value, is_play_mode=True)  # what read the field follows once this layout is done
        if outcome is not None and outcome.open:
            self.m_window.open_file(outcome.open)
        if outcome is not None and outcome.note:
            self.m_window.statusBar().showMessage(outcome.note)

    def _set_passing(self, passing: dict) -> None:
        """Take the hover values the input passes now and time the changes."""
        before = self.m_state.entries(self.file())
        self.m_state.m_passing = passing
        self.m_state.touch(self.file(), before, self.m_state.entries(self.file()), time.monotonic())

    def _trees(self) -> dict:
        """Play mode's values for the next layout, timed: the animations a change started play from then."""
        now, longest = time.monotonic(), self._longest_animation()
        latest = max(self.m_state.m_since.get(self.file(), {}).values(), default=None)
        if self.m_state.running(self.file(), now, longest) and latest != self._m_still:
            self._m_ages.start()
        else:
            self._m_ages.stop()
        return self.m_state.trees(self.file(), self.m_state.ages(self.file(), now, longest))

    def _lay_out(self, is_whole: bool = False, is_tick: bool = False) -> None:
        """Place what Play mode's values changed, off the window's thread: one layout at a time, the newest values
        win, the last finished frame stays shown meanwhile (``playstate.replay``; ``whole``: the whole file, as for
        a choice that every reader of its field follows; ``tick``: a step of the animations' clock)."""
        window = self.m_window
        if not self.m_active:
            return
        if window._m_is_placing:
            if not self._m_is_waiting:
                self._m_is_waiting = True
                window._when_idle(self._waited)
            return
        trees, doc, ctx = self._trees(), window.doc, window.m_ctx
        if doc is None or ctx is None:
            return
        if is_whole or window._m_view or ctx.m_play is None or window.m_frame is None:
            window._set_view(play=trees)
            return
        if trees == ctx.m_play:
            return
        old, frame = ctx.m_play, window.m_frame
        ctx.m_play, window._m_is_placing = trees, True
        shown = window.preview.m_backdrop
        window.m_background.run(
            lambda: backdrop.with_items(shown, ctx, playstate.replay(ctx, doc.m_key, doc.m_root, frame, old, trees)),
            lambda result: self._replayed(doc, frame, result, is_tick),
            window.m_is_layout_synchronous,
        )

    def _replayed(self, doc, before, result, is_tick: bool) -> None:
        """A replay is done (``(frame, backdrop items)`` or an error): shown as any layout; a step of the clock that
        changed nothing stops the clock until the next change (no animation is playing), unless a Timer may be waiting
        to fire."""
        if (
            is_tick
            and not self._m_has_timer
            and not isinstance(result, Exception)
            and _drawn(result[0]) == _drawn(before)
        ):
            self._m_still = max(self.m_state.m_since.get(self.file(), {}).values(), default=None)
            self._m_ages.stop()
        self.m_window._placed(doc, result)

    def _age_step(self) -> None:
        """One step of the clock that plays the animations a change started."""
        self._lay_out(is_tick=True)

    def _waited(self) -> None:
        """Lay out again once the layout that was running is done."""
        self._m_is_waiting = False
        self._lay_out()

    def _longest_animation(self) -> float:
        """How long the changes' animations, chains and Timers may play in the files the preview shows
        (``animationrun.play_span``); ``_m_has_timer`` says whether one of them has a Timer."""
        frame, files = self.m_window.m_frame, self.m_window.game.m_files if self.m_window.game is not None else None
        if self._m_keys[0] is not frame:  # the files a frame placed, once per frame
            self._m_keys = (
                frame,
                {span.key for span in playstate.walk_spans(frame.spans if frame is not None else ())},
            )
        keys = {self.file(), *self._m_keys[1]}
        for key in keys - set(self._m_longest):
            root, ctx = files.root(key) if files is not None else None, self.m_window.m_ctx
            self._m_longest[key] = (0.0, False) if root is None or ctx is None else animationrun.play_span(ctx, root)
        self._m_has_timer = any(self._m_longest.get(k, (0.0, False))[1] for k in keys)
        return max((self._m_longest.get(k, (0.0, False))[0] for k in keys), default=0.0)

    def reset_choices(self) -> None:
        """Back to the design state: the choices kept in the Preview settings and what this session set."""
        self.m_state.clear()
        self.m_session.clear()
        if self.m_store is not None:
            self.m_store.reset(is_played=True)
        self._apply()

    # the store's choices

    def store_opened(self, store: previewdefaults.CStore) -> None:
        """A game was opened: its store holds the choices; the preview reads them from now on."""
        self.m_store, self.m_choices = store, previewdefaults.play_choices(store.m_defaults)
        store.m_listeners.append(lambda defaults, kept_store=store: self._store_changed(kept_store, defaults))
        if self.m_window.m_ctx is not None:
            self.m_window.m_ctx.m_play_choices = playstate.SChoices(dict(self.m_choices))

    def _store_changed(self, store, defaults) -> None:
        if store is not self.m_store:
            return
        new_choices = previewdefaults.play_choices(defaults)
        changed = {
            choice_name
            for choice_name in {*new_choices, *self.m_choices}
            if new_choices.get(choice_name) != self.m_choices.get(choice_name)
        }
        if not changed:
            return
        self.m_choices = new_choices
        snapshot = playstate.SChoices(dict(new_choices))

        def follow() -> None:
            ctx = self.m_window.m_ctx
            if ctx is not None:
                for name in changed:
                    for token in playstate.choice_tokens(name):  # what looked for it before it existed too
                        ctx.m_memo.forget(token)
            self.m_window._set_view(play_choices=snapshot)

        self.m_window._when_idle(follow)

    # the pointer

    def _hits(self) -> list:
        """The widgets under the pointer, none without one."""
        frame = self.m_window.m_frame
        if self.m_pointer is None:
            return []
        return playinput.under(frame, self.m_pointer.x(), self.m_pointer.y(), self.m_window.m_ctx)

    def _passing(self) -> dict:
        """The hover (and the press held) on what the pointer is over, the keyboard's widget and a wheel's segment."""
        ctx, frame, out = self.m_window.m_ctx, self.m_window.m_frame, {}
        for hit in self._hits():
            values = playinput.hover_values(ctx, hit)
            if values:
                out[hit.trail] = values
        focused = playinput.by_trail(frame, self.m_focus) if self.m_focus is not None else None
        if focused is not None:
            out.setdefault(focused.trail, {}).update(playinput.hover_values(ctx, focused))
        if self.m_pointer is not None:
            wheel = playinput.wheel_focus(ctx, frame, (self.m_pointer.x(), self.m_pointer.y()))
            if wheel is not None:
                out.setdefault(wheel[0].trail, {})[(playinput.FOCUSED,)] = wheel[1]
        if self.m_pressed is not None and self.m_pressed in out:
            held = playinput.by_trail(frame, self.m_pressed)
            if held is not None:
                out[self.m_pressed].update(playinput.press_values(ctx, held, False))
        if self.m_drag is not None and self.m_drag.kind == "draggable":  # its DragStarted while the drag lasts
            out.setdefault(self.m_drag.trail, {})[(playinput.DRAG_STARTED,)] = True
        for trail, values in self._component_values(ctx, frame).items():
            out.setdefault(trail, {}).update(values)
        return out

    def _component_values(self, ctx, frame) -> dict:
        """What the interaction components hold now: a ``Zoom`` under the pointer, the press's ``Close``, a drag's and
        the drop zones' flags, the pad cursor's state (pad mode)."""
        found: dict = {trail: dict(values) for trail, values in self.m_press_values.items()}
        for trail, values in self.m_pulse.items():
            found.setdefault(trail, {}).update(values)
        pointer = self.m_pointer
        point = (pointer.x(), pointer.y()) if pointer is not None else None
        sources = []
        if point is not None:
            under = self._hits()
            sources.append(interactions.hovering(ctx, under, point))
            if self.m_carry is not None:
                sources.append(interactions.carry_values(ctx, frame, self.m_session, self.m_carry, under, point))
        if self.m_is_pad:
            sources.append(interactions.pad_values(ctx, frame, self.m_session))
        sources.append(interactions.buttons(ctx, frame, self.m_session, *self.m_down))
        for source in sources:
            for trail, values in source.items():
                found.setdefault(trail, {}).update(values)
        return found

    def _follow(self) -> None:
        """Lay the preview out again when what the pointer and the focus pass has changed."""
        passing = self._passing()
        if passing != self.m_state.m_passing:
            self._set_passing(passing)
            self._apply()

    def mouse(self, kind: str, position: QPointF, widget_at: QPointF) -> None:
        """The pointer moved, was pressed or released (``kind``) at a point of the reference space."""
        if self.m_window.m_frame is None or self.m_window.m_ctx is None:
            return
        self.m_pointer, self.m_widget_at = position, widget_at
        ctx, frame, point = self.m_window.m_ctx, self.m_window.m_frame, (position.x(), position.y())
        if kind == "press":
            if self._pick_from_list(point):
                return
            hit = playinput.target(ctx, self._hits())
            self.m_pressed = hit.trail if hit is not None else None
            self.m_down = (interactions.button_trails(ctx, self._hits()), self.m_down[1])
            self.m_pulse = {}
            self._press_text(hit)
            self.m_drag = playinput.begin_drag(ctx, frame, self._hits(), point)
            self.m_carry = interactions.begin_carry(ctx, self._hits(), point)
            self.m_press_values = interactions.pressed(ctx, frame, self.m_session, self._hits())
            menus = interactions.close_menus(ctx, frame, self.m_session)
            if menus is not None:
                self._apply(menus)
            self._drag_or_slide(point)
        elif kind == "move":
            if self.m_tip.clear():
                self.m_window.preview.update()
            self._m_rest.start()
            if self.m_pressed is not None or self.m_drag is not None:
                self._drag_or_slide(point)
        elif kind == "release":
            pressed, drag, self.m_pressed, self.m_drag = self.m_pressed, self.m_drag, None, None
            self.m_down = (frozenset(), self.m_down[1])
            hits = self._hits()
            carry, self.m_carry, self.m_press_values = self.m_carry, None, {}
            if carry is not None and carry.has_moved:  # a drag ends over a drop zone or none: no click
                dropped = interactions.drop(ctx, frame, self.m_session, carry, hits)
                passing = self._passing()
                for trail, values in dropped.items():
                    passing.setdefault(trail, {}).update(values)
                self._set_passing(passing)
                self._apply()
                return
            if drag is not None and drag.kind == "draggable":  # a drag ends: its DragStopped, no click
                held = playinput.by_trail(frame, drag.trail)
                self._follow_release(held, {(playinput.DRAG_STOPPED,): True})
                self._apply()
                return
            if pressed is not None and any(candidate.trail == pressed for candidate in hits):
                held = playinput.by_trail(frame, pressed)
                outcome = playinput.click(ctx, frame, hits, point, self.file(), self._models())
                self._follow_release(held)
                self._apply(outcome)
                return
        self._follow()

    def _models(self):
        """The game's models, None without a game."""
        game = self.m_window.game
        return game.m_models if game is not None else None

    def _follow_release(self, held, extra: dict | None = None) -> None:
        """The release events on the widget that was pressed, while the pointer stays on it."""
        passing = self._passing()
        if held is not None:
            passing.setdefault(held.trail, {}).update(playinput.press_values(self.m_window.m_ctx, held, True))
            passing[held.trail].update(extra or {})
        self._set_passing(passing)

    def _drag_or_slide(self, point) -> None:
        """A press held and moved: a scroll bar or a draggable button follows the pointer, else a slider."""
        ctx, frame = self.m_window.m_ctx, self.m_window.m_frame
        if self.m_drag is not None:
            scrolls = self.m_state.m_scrolls.get(self.file(), {})
            self._apply(playinput.drag_to(ctx, frame, self.m_drag, point, scrolls))
            return
        outcome = playinput.slide(ctx, frame, self._hits(), point)
        if outcome is not None:
            self._apply(outcome)

    def wheel(self, position: QPointF, steps: int) -> None:
        """The wheel over a list or a grid scrolls it by an element (a grid by a row), over a scroll panel its
        content."""
        frame, ctx = self.m_window.m_frame, self.m_window.m_ctx
        if frame is None or ctx is None:
            return
        self.m_pointer = position
        hits = self._hits()
        zoomed = interactions.wheel(ctx, self.m_session, hits, (position.x(), position.y()), steps, self._now())
        if zoomed is not None:  # a map area under the wheel zooms before anything under it scrolls
            self._apply(zoomed)
            self._pace()
            return
        for hit in reversed(hits):
            panned = playinput.scroll_panel(ctx, frame, hit, steps)
            if panned is not None:
                self._apply(panned)
                return
            first = self.m_state.first(self.file(), hit.trail)
            found = playinput.scroll(ctx, frame, [hit], steps, first)
            if found is not None:
                self._apply(SOutcome(scrolls=[found]))
                return

    def context_menu(self, position: QPointF) -> None:
        """A right press at a point of the reference space: a note where a widget with a ``ContextMenuMarker`` is."""
        ctx = self.m_window.m_ctx
        if self.m_window.m_frame is None or ctx is None:
            return
        self.m_pointer = position
        self.m_down = (self.m_down[0], interactions.button_trails(ctx, self._hits()))
        self._apply(interactions.context_press(ctx, self.m_window.m_frame, self.m_session, self._hits()))
        self._follow()

    def context_release(self) -> None:
        """The right button was released: ``IsRightMouseDown`` goes off."""
        self.m_down = (self.m_down[0], frozenset())
        self._follow()

    def _now(self) -> float:
        """Seconds since Play mode went on (the clock of the timed components)."""
        return time.monotonic() - self._m_zero

    def _pace(self) -> None:
        """The clock steps at the animations' frame while a zoom glides, else at the heartbeat."""
        self._m_beat.setInterval(STEP_MS if self.m_session.glides else BEAT_MS)

    def frame_shown(self) -> None:
        """A layout was shown (``uiwindow._show_frame``): the events that fired in it act (a focus restored, an address
        named, a panel scrolled to a widget, a countdown or sprite animation started, a zoom stepped), the scroll
        panels' ``ScrollInfo`` goes to the bindings that read it and the list items whose removal finished leave."""
        ctx, frame = self.m_window.m_ctx, self.m_window.m_frame
        if not self.m_active or ctx is None or frame is None:
            return
        outcome = interactions.fired(ctx, frame, self.m_session, self._now(), self.m_focus)
        self._play_heard(ctx)
        if outcome.is_focus_cleared or (outcome.focus is not None and playinput.by_trail(frame, outcome.focus)):
            self._focus_to(outcome.focus)
        outcome.kept += interactions.scroll_infos(ctx, frame, self.m_session)
        cleared = interactions.search_cleared(ctx, frame, self.m_session)  # a search box's delete button was released
        outcome.kept += cleared
        if self.m_edit is not None and any(trail == self.m_edit_trail for trail, _, _ in cleared):
            self.m_edit = textentry.SEdit()
        outcome.removals = interactions.finish_removals(ctx, frame, self.m_session)
        if outcome.kept or outcome.note or outcome.removals:
            self._apply(outcome)
        self._pace()

    def _play_heard(self, ctx) -> None:
        """Hand the sounds fired since the last frame to the player and show the list (a session cleared starts over)."""
        session = self.m_session
        if session.heard_count < self._m_heard:  # the session was cleared: its sounds count from the start again
            self._m_heard = 0
        fresh = session.heard_count - self._m_heard
        for event in session.heard[max(0, len(session.heard) - fresh) :] if fresh > 0 else ():
            self.m_sounds.play(ctx, event)
        if fresh > 0:
            self.m_window.preview.update()
        self._m_heard = session.heard_count

    def _beat(self) -> None:
        """One step of the sprite and list animations' clock and of the zooms' glide: the values that changed are kept."""
        ctx, frame = self.m_window.m_ctx, self.m_window.m_frame
        if not self.m_active or ctx is None or frame is None or self.m_window._m_is_placing:
            return
        kept = interactions.tick(ctx, frame, self.m_session, self._now())
        if kept:
            self._apply(SOutcome(kept=kept))
        self._pace()

    def leave(self) -> None:
        """The pointer left the preview: drop what it held."""
        self.m_pointer, self.m_pressed, self.m_drag = None, None, None
        self.m_tip.clear()
        self.m_carry, self.m_press_values, self.m_down = None, {}, (frozenset(), frozenset())
        self._m_rest.stop()
        self._follow()
        self.m_window.preview.update()

    # a combo box's list, drawn over the preview while it is open

    def _open_list(self):
        """The open combo box: its hit, its entries and each entry's row (reference space), or None."""
        frame, ctx = self.m_window.m_frame, self.m_window.m_ctx
        if frame is None or ctx is None:
            return None
        for trail, values in self.m_state.m_kept.get(self.file(), {}).items():
            if values.get((playinput.COMBO_OPEN,)):
                hit = playinput.by_trail(frame, trail)
                if hit is not None and "combo" in playinput.kinds(ctx, hit):
                    names = playinput.entries(ctx, hit, self._models())
                    (x0, y0), (x1, y1) = (apply(hit.matrix, *corner) for corner in ((0, 0), hit.size))
                    rows = [QRectF(x0, y1 + i * LIST_ROW, max(x1 - x0, 120.0), LIST_ROW) for i in range(len(names))]
                    return hit, names, rows
        return None

    def _pick_from_list(self, point) -> bool:
        """A press on an entry of the open combo box's list picks it; True when it did."""
        found = self._open_list()
        if found is None:
            return False
        hit, _names, rows = found
        index = next((i for i, row in enumerate(rows) if row.contains(QPointF(*point))), None)
        if index is None:
            return False
        self._apply(playinput.pick_entry(self.m_window.m_ctx, self.m_window.m_frame, hit, index))
        return True

    def _show_tip(self) -> None:
        """Show the info tip of the widget under the pointer that has rested."""
        if self.m_active and self.m_pointer is not None and self.m_window.m_ctx is not None:
            ctx, hits = self.m_window.m_ctx, self._hits()
            shown = tipshow.shown_tip(ctx, self.m_window.m_frame, self.m_session, hits)
            self.m_tip.set(shown, self.m_widget_at)
            self.m_window.preview.update()

    # the keyboard

    def move_focus_to(self, step: str) -> bool:
        """A step of the focus (a direction, ``next`` or ``previous``): to the neighbour the data names, else the next
        or the nearest widget that way, within its focus group (``focus.move``); True when it moved."""
        ctx, frame = self.m_window.m_ctx, self.m_window.m_frame
        if ctx is None or frame is None:
            return False
        found = focus.move(focus.candidates(ctx, frame), self.m_focus, step)
        if found is None or found.hit.trail == self.m_focus:
            return False
        self._focus_to(found.hit.trail)
        return True

    def _focus_to(self, trail: playstate.Trail | None) -> None:
        """Move the keyboard's (or the pad's) focus to the widget ``trail`` (None: to none): its flags and events, the
        popups that save where it came from, the prompt of the widget in pad mode."""
        ctx, frame = self.m_window.m_ctx, self.m_window.m_frame
        kept = focus.change(ctx, frame, self.m_focus, trail)
        interactions.focus_moved(ctx, frame, self.m_session, self.m_focus, trail)
        self.m_focus = trail
        self._follow()
        if kept:
            self._apply(SOutcome(kept=kept))
        self._text_focus(trail)
        note = interactions.prompt_note(ctx, frame, self.m_session, trail) if self.m_is_pad else ""
        if note:
            self.m_window.statusBar().showMessage(note)
        self.m_window.preview.update()

    def key_name(self, event) -> str:
        """A key as ``focus.route`` names it; the arrows are the pad's D-pad while View > Arrow keys as the D-pad is
        on (the keyboard has no pad)."""
        name = QT_KEYS.get(event.key(), "")
        if name == "Tab" and event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            name = "Shift+Tab"
        return PAD_ARROWS.get(name, name) if self.m_is_pad else name

    def key(self, event) -> bool:
        """A key: typed into the text field or search box that has the focus, else the Delete key of a list item that
        plays an animation before it leaves, else routed by the focus rules (``focus.route``); True when taken."""
        self.m_pulse = {}
        if self.m_edit is not None and self._type(event):
            return True
        if event.key() == Qt.Key.Key_Delete and self._remove_item():
            return True
        return self.route_key(self.key_name(event))

    # removing a list item

    def _remove_item(self) -> bool:
        """The Delete key: the item with the focus or else under the pointer that a binding waits to animate out starts
        its removal (``interactions.begin_removal``); True when one did."""
        ctx, frame = self.m_window.m_ctx, self.m_window.m_frame
        if ctx is None or frame is None:
            return False
        around = [self.m_focus[:size] for size in range(1, len(self.m_focus) + 1)] if self.m_focus is not None else []
        for trails in (around, [hit.trail for hit in self._hits()]):
            outcome = interactions.begin_removal(ctx, frame, self.m_session, trails)
            if outcome is not None:
                self._apply(outcome)
                return True
        return False

    def route_key(self, name: str) -> bool:
        """A key or a pad button (``focus.KEYS``): the press keys press the widget that has the focus, left and right
        move a slider or step a toggle, a step moves the focus (a ``FocusNavigationConfig`` may switch the D-pad off);
        True when taken."""
        frame, ctx = self.m_window.m_frame, self.m_window.m_ctx
        if ctx is None or frame is None:
            return False
        step = focus.route(name, focus.is_dpad_navigating(ctx, frame))
        hit = playinput.by_trail(frame, self.m_focus) if self.m_focus is not None else None
        if step == "press":
            if hit is None:
                return False
            self._follow_release(hit)
            point = apply(hit.matrix, hit.size[0] / 2, hit.size[1] / 2)
            self._apply(playinput.click(ctx, frame, [hit], point, self.file(), self._models()))
            return True
        if not step:
            return False
        if self.m_is_pad and name in focus.PAD_KEYS and interactions.consumes_pad(ctx, frame, self.m_focus):
            return True  # the widget with the focus swallows the pad's direction (``InputGamepad``)
        kinds = playinput.kinds(ctx, hit) if hit is not None and step in ("left", "right") else set()
        if hit is not None and "switch" in kinds:
            point = apply(hit.matrix, hit.size[0] * (0.25 if step == "left" else 0.75), hit.size[1] / 2)
            self._apply(playinput.click(ctx, frame, [hit], point, self.file(), self._models()))
            return True
        if "slider" in kinds:
            self._step_slider(hit, 0.1 if step == "right" else -0.1)
            return True
        return self.move_focus_to(step)

    def _step_slider(self, hit, by: float) -> None:
        """Move a slider by ``by`` of its range."""
        ctx, frame = self.m_window.m_ctx, self.m_window.m_frame
        value = float(hit.values.get((playinput.S_VALUE,)) or 0.0)
        min_value, max_value = playinput.slider_range(hit)
        fraction = (value - min_value) / (max_value - min_value) + by if max_value != min_value else 0.0
        point = apply(hit.matrix, hit.size[0] * min(1.0, max(0.0, fraction)), hit.size[1] / 2)
        self._apply(playinput.slide(ctx, frame, [hit], point))

    # drawn over the preview

    def paint(self, painter) -> None:
        """The keyboard's widget outlined (the painter in the reference space), an open combo box's list, the info tip
        at the pointer."""
        if not self.m_active:
            return
        frame = self.m_window.m_frame
        hit = playinput.by_trail(frame, self.m_focus) if self.m_focus is not None and frame is not None else None
        if hit is not None:
            canvas.CPainterCanvas(painter, phoenixdraw.DRAWING).outline(hit.matrix, hit.size, FOCUS, 2.0)
            if self.m_edit is not None and hit.trail == self.m_edit_trail:  # the text being typed, caret as |
                (x0, y0), (x1, y1) = (apply(hit.matrix, *corner) for corner in ((0, 0), hit.size))
                row = QRectF(x0, max(y0, y1) + 2, max(abs(x1 - x0), 160.0), LIST_ROW)
                painter.setPen(QPen(QColor(*FOCUS)))
                painter.setBrush(QColor(28, 24, 20, 235))
                painter.drawRect(row)
                painter.setPen(QColor(240, 232, 214))
                painter.drawText(
                    row.adjusted(8, 0, -8, 0),
                    int(Qt.AlignmentFlag.AlignVCenter),
                    textentry.line(self.m_edit, self.m_rules)
                    + ("" if self.m_pick is None else "   " + tr("ui.play_entry", n=self.m_pick + 1)),
                )
        found = self._open_list()
        if found is not None:
            _, names, rows = found
            for name, row in zip(names, rows, strict=True):
                painter.setPen(QPen(QColor(200, 170, 110)))
                painter.setBrush(QColor(28, 24, 20, 235))
                painter.drawRect(row)
                painter.setPen(QColor(240, 232, 214))
                painter.drawText(row.adjusted(8, 0, -8, 0), int(Qt.AlignmentFlag.AlignVCenter), name)
        painter.resetTransform()
        preview = self.m_window.preview
        tipcard.paint_heard(painter, self.m_session.heard, (float(preview.width()), float(preview.height())))
        self.m_tip.paint(painter, preview)

    # the scene's start animation

    def _start_intro(self) -> None:
        """Play the open file's animation that its AddedToScene event starts, once, then hold its end."""
        doc = self.m_window.doc
        self._m_intro = None
        if doc is None:
            return
        graph, by_guid = bindings.read(doc.m_root), {item.guid: item for item in animations.read(doc.m_root)}
        for binding in graph.bindings:
            if not any(source.kind == "path" and source.ids and source.ids[-1] == ADDED for source in binding.sources):
                continue
            for target in binding.targets:
                animation = by_guid.get(target.steps[-1][1]) if target.mode == ANIMATION and target.steps else None
                if (
                    animation is not None
                    and animation.seconds > 0
                    and (self._m_intro is None or animation.seconds > self._m_intro[1])
                ):
                    self._m_intro = (animation.guid, animation.seconds)
        if self._m_intro is not None:
            self._m_intro_seconds = 0.0
            self._m_clock.start()

    def _tick(self) -> None:
        """One step of the start animation's clock: advance the time and show it."""
        if self._m_intro is None or not self.m_active:
            self._m_clock.stop()
            return
        if not self.m_window.preview.isVisible():
            return
        self._m_intro_seconds = min(self._m_intro[1], self._m_intro_seconds + STEP_MS / 1000)
        self.m_window._set_view(animation=(self._m_intro[0], self._m_intro_seconds))
        if self._m_intro_seconds >= self._m_intro[1]:
            self._m_clock.stop()
            self._report_call()

    def run_call(self, call: str) -> None:
        """Raise the scene's ``SHOW`` or ``HIDE`` call (``animationrun``), run what it starts to its end and say whether
        the file answers it: a hide that never answers leaves the scene on screen in the game."""
        doc = self.m_window.doc
        if doc is None:
            return
        if not self.m_active:
            self.set_active(True)
        self._stop_intro()
        self._m_call = animationrun.read_call(doc.m_root, call)
        if self._m_call.animation is not None:
            self._m_intro, self._m_intro_seconds = self._m_call.animation, 0.0
            self._m_clock.start()
        else:
            self._report_call()

    def _report_call(self) -> None:
        """Say what the call just run did: unanswered, answered, or not reacted to at all."""
        found, self._m_call = self._m_call, None
        if found is None:
            return
        answer = animationrun.ANSWERS[found.name]
        if not found.is_bound:
            text = tr("ui.play_call_not_bound", call=found.name)
        elif not found.is_answered:
            text = tr("ui.play_call_never_answers", call=found.name, answer=answer)
        else:
            seconds = found.animation[1] if found.animation else 0.0
            text = tr("ui.play_call_answered", call=found.name, seconds=seconds, answer=answer)
        self.m_window.statusBar().showMessage(text)

    def _stop_intro(self) -> None:
        """Stop the start animation and show the file without it."""
        self._m_clock.stop()
        if self._m_intro is not None:
            self._m_intro = None
            self.m_window._set_view(animation=None)


def _drawn(frame) -> list:
    """What a frame draws, to tell whether a step of the animations' clock moved anything."""
    return (
        [(item.kind, item.matrix, item.size, item.alpha, item.color, item.picture, item.text) for item in frame.items]
        if frame
        else []
    )


class CPlayedList(QTreeWidget):
    """The Preview settings' list of the choices Play mode made: each field's path of names and its value."""

    def __init__(self) -> None:
        super().__init__()
        self.setHeaderLabels([tr("ui.play_choice_field"), tr("common.value")])
        self.setRootIsDecorated(False)
        self.setMaximumHeight(120)
        self.setToolTip(tr("ui.play_choices_tip"))
        self.setAccessibleName(tr("ui.play_choices"))
        self.setVisible(False)

    def show_choices(self, store: previewdefaults.CStore | None) -> None:
        """List the choices Play mode made, or hide the list when there are none."""
        self.clear()
        found = previewdefaults.play_choices(store.m_defaults) if store is not None else {}
        for name, value in sorted(found.items()):
            QTreeWidgetItem(self, [name, str(value)])
        self.setVisible(bool(found))


def install(window, view_menu) -> CPlayController:
    """The window's Play mode: its switch in a toolbar and the View menu, and the preview's input routed to it."""
    play = window.play = CPlayController(window)
    window.preview.m_play = play
    view_menu.addSeparator()
    playswitch.switch_actions(window, play.set_active, view_menu, has_bar=False)  # the canvas toolbar shows them
    window.reset_play_action = view_menu.addAction(tr("ui.preview_reset_played"), play.reset_choices)
    for call, text in ((animationrun.SHOW, N_("ui.play_show_scene")), (animationrun.HIDE, N_("ui.play_hide_scene"))):
        action = view_menu.addAction(tr(text), lambda call=call: play.run_call(call))
        setattr(window, f"{call.lower()}_action", action)
    pad = widgets.kept_switch(window, view_menu, tr("ui.play_arrows_as_dpad"), lambda: None, ("ui", "arrows_as_dpad"),
                              is_checked_by_default=False)  # fmt: skip
    pad.toggled.connect(lambda is_on: setattr(play, "m_is_pad", is_on))
    play.m_is_pad = pad.isChecked()
    sounds = widgets.kept_switch(window, view_menu, tr("ui.play_sounds_play"), lambda: None, ("ui", "play_sounds"),
                                 is_checked_by_default=False)  # fmt: skip
    sounds.toggled.connect(lambda is_on: setattr(play.m_sounds, "m_is_on", is_on))
    play.m_sounds.m_is_on = sounds.isChecked()
    return play
