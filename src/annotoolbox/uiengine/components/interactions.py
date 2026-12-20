"""The interaction components in Play mode: what a press, a drag, the wheel, the focus, a fired event and the clock do
through them, on the widgets a layout left (``layout.SFrame.hits``). One module per component holds its rule;
this one finds the widgets that carry them and joins the results as ``playinput.SOutcome`` or held values.
A component event (``RestoreFocus``, ``OpenURL`` ...) fires when its value in the frame turns true (``fired``
compares with the frame before). ``playmode`` calls ``pressed``, ``carry_values``, ``wheel``, ``tick``, ``fired``.
docs/apps/ui-editor.md "Play mode".
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from ...infra.i18n import tr
from .. import bindings, playinput, scrollpanel, textentry
from ..layout import apply
from ..playinput import SOutcome
from ..playstate import name_of
from . import (
    autoclose,
    dragdrop,
    focusrestore,
    gamepad,
    hyperlink,
    listanimation,
    mousehandlerposition,
    randomvalue,
    removal,
    scrollrequest,
    sound,
    spriteanimation,
    widgetmarker,
    zoom,
)
from . import interaction as ids

# the event (or action) properties each component is watched for
EVENTS = {
    ids.FOCUS_RESTORE: (focusrestore.RESTORE,),
    ids.HYPERLINK: (hyperlink.OPEN_URL,),
    ids.SCROLL_REQUEST: (scrollrequest.REQUEST,),
    ids.LIST_ANIMATION: (listanimation.START, listanimation.STOP),
    ids.SPRITE_ANIMATION: (spriteanimation.START, spriteanimation.STOP),
    ids.ZOOM: (zoom.CYCLE,),
    ids.SOUND: (sound.PLAY,),
    randomvalue.RANDOM_VALUE_GUID: (randomvalue.GENERATE,),
}
HEARD = 12  # the sounds a session keeps in its list
HEARTBEAT = 0.1  # seconds between the clock's steps while a timed component is on show


@dataclass
class SSession:
    """What the interaction components keep during one Play session: the focus each popup saved, the events true in
    the frame before (``seen``), when each timed component started (seconds), those a ``Stop`` holds and what the
    clock last gave."""

    saved: focusrestore.SSaved = field(default_factory=focusrestore.SSaved)
    seen: set = field(default_factory=set)
    started: dict = field(default_factory=dict)
    halted: set = field(default_factory=set)
    given: dict = field(default_factory=dict)
    generator: random.Random = field(default_factory=lambda: random.Random(randomvalue.SEED))  # Play mode's draws
    glides: dict = field(default_factory=dict)  # (trail, component) -> (``zoom.SGlide``, last step in seconds, scale)
    removing: dict = field(default_factory=dict)  # (item's trail, component) -> its list's trail, until it has left
    deleted: set = field(
        default_factory=set
    )  # the search boxes whose DeleteButtonReleased was true in the frame before
    heard: list = field(default_factory=list)  # the ``sound.SSoundEvent``s fired, the newest last (at most ``HEARD``)
    heard_count: int = 0  # how many sounds the session fired in all (``heard`` keeps the last ones)
    m_marks: tuple = (None, {})  # (the frame, its holders by component): ``holders``

    def clear(self) -> None:
        """Forget the session: nothing saved, started, seen, gliding, leaving or heard."""
        self.saved, self.seen, self.started, self.halted = focusrestore.SSaved(), set(), {}, set()
        self.given, self.m_marks, self.glides, self.removing = {}, (None, {}), {}, {}
        self.deleted = set()
        self.heard, self.heard_count = [], 0
        self.generator = random.Random(randomvalue.SEED)


def holders(ctx, frame, session: SSession, guid: str) -> list:
    """(hit, the component's uid) of every placed widget of ``frame`` that has the component ``guid``, in drawing order."""
    if session.m_marks[0] is not frame:
        marks: dict[str, list] = {}
        seen: set = set()
        for hit in frame.hits if frame is not None else ():
            if hit.trail in seen:
                continue
            seen.add(hit.trail)
            for template, uid in playinput.comps(ctx, hit).items():
                marks.setdefault(template, []).append((hit, uid))
        session.m_marks = (frame, marks)
    return session.m_marks[1].get(guid, [])


def _one(ctx, hit, guid: str):
    return playinput.comps(ctx, hit).get(guid)


# a press, a right press


def pressed(ctx, frame, session: SSession, under: list) -> dict:
    """What a press at a point gives the widgets (trail -> {path: value}, held while the press lasts): the ``Close`` of
    each ``AutoClose`` popup it lands outside of."""
    popups = holders(ctx, frame, session, ids.AUTO_CLOSE)
    closed = autoclose.closing(popups, holders(ctx, frame, session, ids.AUTO_CLOSE_EXCEPTION), under)
    return {hit.trail: {(uid, autoclose.CLOSE): True} for hit, uid in closed}


def context_press(ctx, frame, session: SSession, under: list) -> SOutcome | None:
    """A right press: the topmost widget under it with an enabled ``ContextMenuMarker`` shows its menu
    (``ShowsContextmenu`` on); None where there is none."""
    found = hyperlink.context_target(holders(ctx, frame, session, ids.CONTEXT_MENU), under)
    if found is None:
        return None
    hit, uid = found
    return SOutcome(
        kept=[(hit.trail, (uid, hyperlink.SHOWS), True)], note=tr("ui.play_context_menu", name=hit.element.name or "")
    )


def close_menus(ctx, frame, session: SSession) -> SOutcome | None:
    """A left press takes the context menus down: every marker whose menu is shown goes back to off [I]."""
    shown = hyperlink.shown(holders(ctx, frame, session, ids.CONTEXT_MENU))
    return SOutcome(kept=[(hit.trail, (uid, hyperlink.SHOWS), False) for hit, uid in shown]) if shown else None


# removing a list item


def _asks(ctx, hit) -> bool:
    """Whether a binding reads the item's ``StartRemovingFromWidget``: in the file around it or the file it places."""
    graphs = [hit.scope.m_graph] if getattr(hit.scope, "m_graph", None) is not None else []
    element = hit.element
    root = ctx.m_files.root(element.template) if element.kind == "container" and element.template else None
    return removal.is_asked([*graphs, *([bindings.read(root)] if root is not None else [])])


def begin_removal(ctx, frame, session: SSession, trails: list) -> SOutcome | None:
    """The Delete key on the item with the keyboard focus or under the pointer (``trails``: the placings that may
    be it, the innermost last): the innermost one in a list with a ``DynamicWidgetRemoval`` that a binding asks for
    fires ``StartRemovingFromWidget``; None where there is none."""
    for trail in reversed(trails):
        hit = playinput.by_trail(frame, trail)
        uid = _one(ctx, hit, removal.GUID) if hit is not None else None
        parent = playinput.by_trail(frame, trail[:-1]) if hit is not None else None
        if hit is None or uid is None or trail[-1][1] is None or parent is None:
            continue
        if "list" not in playinput.kinds(ctx, parent):
            continue
        if not _asks(ctx, hit) or (trail, uid) in session.removing:
            continue
        session.removing[(trail, uid)] = parent.trail
        return SOutcome(
            kept=[(trail, path, held) for path, held in removal.begin(uid).items()],
            note=tr("ui.play_removing", name=getattr(hit.element, "name", "") or ""),
        )
    return None


def finish_removals(ctx, frame, session: SSession) -> list:
    """(the list's trail, the item's shown index) of each item whose animation has called ``RemovingCompleted``;
    one that is no longer in the frame stops waiting."""
    out = []
    for key, list_trail in list(session.removing.items()):
        trail, uid = key
        hit = playinput.by_trail(frame, trail)
        if hit is None:
            del session.removing[key]
        elif removal.is_done(hit, uid):
            del session.removing[key]
            out.append((list_trail, trail[-1][1]))
    return out


# drag and drop


@dataclass
class SCarry:
    """A press on a ``Drag`` widget: its trail, its component, where it began, and whether the pointer has moved since
    (a press that did not move is still a click)."""

    trail: tuple
    uid: int
    origin: tuple[float, float]
    has_moved: bool = False


def begin_carry(ctx, under: list, point: tuple[float, float]) -> SCarry | None:
    """The drag a press starts: the topmost widget under the pointer with an enabled ``Drag`` that has a type."""
    for hit in reversed(under):
        uid = _one(ctx, hit, ids.DRAG)
        if uid is not None and dragdrop.source(hit, uid):
            return SCarry(hit.trail, uid, point)
    return None


def carry_values(ctx, frame, session: SSession, carry: SCarry, under: list, point: tuple[float, float]) -> dict:
    """The held values of a drag at ``point`` (trail -> {path: value}): the drag's and every drop zone's flags."""
    source = playinput.by_trail(frame, carry.trail)
    carry.has_moved = carry.has_moved or point != carry.origin
    if source is None:
        return {}
    return dragdrop.values(holders(ctx, frame, session, ids.DROP_ZONE), source, carry.uid, under)


def drop(ctx, frame, session: SSession, carry: SCarry, under: list) -> dict:
    """What a release gives at the end of a drag: ``DropSuccessful`` on the current drop zone."""
    source = playinput.by_trail(frame, carry.trail)
    found = dragdrop.current(holders(ctx, frame, session, ids.DROP_ZONE), source, carry.uid, under) if source else None
    return {} if found is None else {found[0].trail: {(found[1], dragdrop.Z_DROPPED): True}}


# the pointer's hover, the wheel, the tip


def hovering(ctx, under: list, point: tuple[float, float]) -> dict:
    """What the pointer over a widget gives it (trail -> {path: value}): a ``Zoom``'s ``IsFocused`` and its place, a
    ``MouseHandlerPosition``'s ``RelativeMousePosition``."""
    out: dict = {}
    for hit in under:
        uid = _one(ctx, hit, ids.ZOOM)
        if uid is not None:
            place = zoom.cursor(hit, uid, playinput.local(hit, *point))
            out.setdefault(hit.trail, {}).update({(uid, zoom.IS_FOCUSED): True, (uid, zoom.CURSOR): place})
        uid = _one(ctx, hit, mousehandlerposition.MOUSE_HANDLER_POSITION_GUID)
        found = mousehandlerposition.relative(hit, uid, point) if uid is not None else None
        if found is not None:
            out.setdefault(hit.trail, {})[(uid, mousehandlerposition.RELATIVE_MOUSE_POSITION)] = found
    return out


def button_trails(ctx, under: list) -> frozenset:
    """The trail a press lands on if it is a ``MouseHandlerPosition`` widget (empty otherwise): the scene's hit list
    gives the press to the topmost widget with a mouse handler only [R]."""
    for hit in reversed(under):
        if _one(ctx, hit, mousehandlerposition.MOUSE_HANDLER_POSITION_GUID) is not None:
            return frozenset({hit.trail})
        if playinput.mouse_enabled(ctx, hit) is not None:
            break
    return frozenset()


def buttons(ctx, frame, session: SSession, left: frozenset, right: frozenset) -> dict:
    """``IsLeftMouseDown`` and ``IsRightMouseDown`` of the ``MouseHandlerPosition`` widgets a button is held on
    (trail -> {path: value}); ``left`` and ``right`` are the trails a press of that button landed on."""
    out: dict = {}
    if not (left or right):
        return out
    for hit, uid in holders(ctx, frame, session, mousehandlerposition.MOUSE_HANDLER_POSITION_GUID):
        values = mousehandlerposition.down(uid, hit.trail in left, hit.trail in right)
        if values:
            out[hit.trail] = values
    return out


def wheel(ctx, session: SSession, under: list, point: tuple[float, float], steps: int, now_s: float) -> SOutcome | None:
    """The wheel over a ``Zoom`` widget zooms it at the pointer: its ``ScaleTarget`` is set and ``Scale`` glides to
    it (``tick``); None where none is under it or nothing changes."""
    for hit in reversed(under):
        uid = _one(ctx, hit, ids.ZOOM)
        fraction = playinput.local(hit, *point)
        found = zoom.wheeled(hit, uid, steps, fraction) if uid is not None else None
        if found is not None and uid is not None:
            return _aim(session, hit, uid, found, fraction, now_s)
    return None


def _aim(session: SSession, hit, uid: int, end: dict, fraction: tuple[float, float], now_s: float) -> SOutcome:
    """Set a zoom's ``ScaleTarget`` from the end state ``end`` and start the glide to it at ``now_s``."""
    glide = zoom.begin(hit, uid, end, fraction)
    if glide is not None:
        session.glides[(hit.trail, uid)] = (glide, now_s, glide.scale)
    return SOutcome(kept=[(hit.trail, (uid, zoom.SCALE_TARGET), end[zoom.SCALE_TARGET])])


def lines(ctx, under: list) -> list[str]:
    """The stand-in for the hovered world object's tip, which the preview does not have: a widget marker's object as a
    name line (the topmost widget first)."""
    out = []
    for hit in reversed(under):
        marker = _one(ctx, hit, ids.WIDGET_MARKER)
        target = widgetmarker.context(hit, marker) if marker is not None else None
        found = (
            widgetmarker.line(name_of(ctx, target.key) if hasattr(target, "key") else str(target))
            if target is not None
            else ""
        )
        if found:
            out.append(found)
    return out


# the focus and the pad


def focus_moved(ctx, frame, session: SSession, old: tuple | None, new: tuple | None) -> None:
    """Tell the ``FocusRestore`` popups the focus went from ``old`` to ``new``."""
    focusrestore.note(session.saved, holders(ctx, frame, session, ids.FOCUS_RESTORE), old, new)


def pad_values(ctx, frame, session: SSession) -> dict:
    """The ``State`` of every ``GamepadCursor`` (trail -> {path: value}): by the widget under the cursor's own place."""
    out = {}
    for hit, uid in holders(ctx, frame, session, ids.GAMEPAD_CURSOR):
        x, y = apply(hit.matrix, 0.0, 0.0)
        under = [other for other in playinput.under(frame, x, y, ctx) if not ids.below(other.trail, hit.trail)]
        out[hit.trail] = {
            (uid, gamepad.STATE): gamepad.cursor_state(under, lambda other: playinput.mouse_enabled(ctx, other))
        }
    return out


def consumes_pad(ctx, frame, focus: tuple | None) -> bool:
    """Whether the widget with the focus swallows the pad's events (``InputGamepad``)."""
    hit = playinput.by_trail(frame, focus) if focus is not None else None
    uid = _one(ctx, hit, ids.INPUT_GAMEPAD) if hit is not None else None
    return uid is not None and gamepad.consumes(hit, uid)


def prompt_note(ctx, frame, session: SSession, focus: tuple | None) -> str:
    """The text of the ``GamepadButtonPrompt`` the pad shows for the focused widget, empty without one."""
    found = gamepad.prompt_for(holders(ctx, frame, session, ids.GAMEPAD_PROMPT), focus) if focus is not None else None
    if found is None or not gamepad.text_id(*found):
        return ""
    text = ctx.m_files.text_of(gamepad.text_id(*found), ctx.m_language) or ""
    key = gamepad.feedback(*found)
    return f"{text} {tr('ui.play_pad_key', key=f'{key:08x}')}" if key else text


# fired events and the clock


def _risen(ctx, frame, session: SSession) -> list:
    """(hit, component guid, uid, property) of each watched event true now that was not in the frame before."""
    now, out = set(), []
    for guid, properties in EVENTS.items():
        for hit, uid in holders(ctx, frame, session, guid):
            for property_id in properties:
                if ids.is_true(hit, uid, property_id, False):
                    now.add((hit.trail, uid, property_id))
                    if (hit.trail, uid, property_id) not in session.seen:
                        out.append((hit, guid, uid, property_id))
    session.seen = now
    return out


def fired(ctx, frame, session: SSession, now_s: float, focus: tuple | None = None) -> SOutcome:
    """What the events that fired since the last frame do: the focus goes back (``RestoreFocus``; ``focus``: where it is
    now), the address is named (``OpenURL``), a panel scrolls to the widget (``RequestScrolling``), a countdown or
    sprite animation starts or stops (``now_s`` is when), a ``Zoom`` takes its next step, a ``Sound`` joins
    ``session.heard``."""
    out = SOutcome()
    for hit, guid, uid, property_id in _risen(ctx, frame, session):
        key = (hit.trail, uid)
        if guid == ids.FOCUS_RESTORE:
            acted, trail = focusrestore.restored(session.saved, hit, uid, focus)
            if acted:
                out.focus, out.is_focus_cleared = trail, trail is None
        elif guid == ids.HYPERLINK:
            out.note = hyperlink.note(hit, uid)
        elif guid == ids.SCROLL_REQUEST:
            out.kept += _reveal(ctx, frame, hit)
        elif guid == ids.SOUND:
            _hear(ctx, session, hit, uid)
        elif guid == ids.ZOOM:
            found = zoom.cycled(hit, uid)
            if found is not None:
                out.kept += _aim(session, hit, uid, found, (0.5, 0.5), now_s).kept
        elif guid == randomvalue.RANDOM_VALUE_GUID:
            drawn = randomvalue.draw(hit, uid, session.generator)
            if drawn is not None:  # the game's generator is seeded from the clock: this draw is Play mode's own
                out.kept += [
                    (hit.trail, (uid, randomvalue.RANDOM_VALUE), drawn),
                    (hit.trail, (uid, randomvalue.ON_GENERATED), True),
                ]
                out.note = tr("ui.play_random_draw", name=hit.element.name or "", value=f"{drawn:g}")
        elif property_id == listanimation.START or (
            property_id == spriteanimation.START and spriteanimation.sprites(hit, uid)
        ):
            session.started[key] = now_s
            session.halted.discard(key)
        elif property_id in (listanimation.STOP, spriteanimation.STOP):
            session.halted.add(key)  # it holds where it stands
    return out


def _hear(ctx, session: SSession, hit, uid: int) -> None:
    """A ``Sound`` posts its event: it joins the session's list (the newest last, ``HEARD`` kept)."""
    event = sound.event_of(ctx, hit, uid)
    if event is not None:
        session.heard, session.heard_count = [*session.heard, event][-HEARD:], session.heard_count + 1


def _reveal(ctx, frame, hit) -> list:
    """The scroll that shows ``hit``: its nearest ancestor that is a scroll panel moves."""
    for length in range(len(hit.trail) - 1, 0, -1):
        panel = playinput.by_trail(frame, hit.trail[:length])
        if panel is not None and "scrollpanel" in playinput.kinds(ctx, panel):
            found = scrollrequest.reveal(frame, panel, hit, playinput.marks_content(ctx))
            return [found] if found is not None else []
    return []


def tick(ctx, frame, session: SSession, now_s: float) -> list:
    """The values the clock gives at ``now_s`` that differ from the last step's (trail, path, value): a sprite
    animation's sprite (its ``CurrentSprite``, ``Completed`` and the picture's ``UVScale`` and ``UVOffset``; one with
    ``AutoStart`` begins when first seen, one that has not started stands at its first sprite) and a list animation's
    ``CountdownFinished`` and ``LastElementFinished``, and each gliding zoom's ``Scale`` and ``Position``."""
    out = _glided(frame, session, now_s)
    for hit, uid in holders(ctx, frame, session, ids.SPRITE_ANIMATION):
        key = (hit.trail, uid)
        if (
            key not in session.started
            and ids.is_true(hit, uid, spriteanimation.AUTO_START, False)
            and spriteanimation.sprites(hit, uid)
        ):
            session.started[key] = now_s
        if key in session.halted:
            continue
        sprite, is_done = (
            spriteanimation.at(hit, uid, now_s - session.started[key])
            if key in session.started
            else (spriteanimation.rest(hit, uid), False)
        )
        scale, offset = spriteanimation.cut(hit, uid, sprite)
        values = {
            (uid, spriteanimation.CURRENT): sprite,
            (spriteanimation.UV_SCALE,): scale,
            (spriteanimation.UV_OFFSET,): offset,
        }
        if key in session.started:
            values[(uid, spriteanimation.COMPLETED)] = is_done
        out += _changed(session, hit, values)
    lists = holders(ctx, frame, session, ids.LIST_ANIMATION)
    siblings = _siblings(frame) if lists else {}
    for hit, uid in lists:
        key = (hit.trail, uid)
        if key not in session.started or key in session.halted:
            continue
        items = siblings.get(hit.trail[:-1], [hit.trail])
        wait, is_last = listanimation.delay(hit, uid, items.index(hit.trail), len(items))
        is_done = now_s - session.started[key] >= wait - 1e-9
        out += _changed(
            session, hit, {(uid, listanimation.FINISHED): is_done, (uid, listanimation.LAST): is_done and is_last}
        )
    return out


def search_cleared(ctx, frame, session: SSession) -> list:
    """The values (trail, path, value) a search box takes when its ``DeleteButtonReleased`` has just turned true: its
    text empty. One that stays true clears once."""
    out, now = [], set()
    for hit in frame.hits if frame is not None else ():
        if hit.trail in now or "search" not in playinput.kinds(ctx, hit):
            continue
        if hit.values.get((textentry.DELETE_RELEASED,)) is True:
            now.add(hit.trail)
            if hit.trail not in session.deleted:
                out += [(hit.trail, path, held) for path, held in textentry.cleared().items()]
    session.deleted = now
    return out


def scroll_infos(ctx, frame, session: SSession) -> list:
    """The ``ScrollInfo`` values (``Position``, ``ContentSize``, ``VisibleSize``) of every scroll panel on show that
    differ from those last given (trail, path, value): what the bindings that read them take."""
    out, seen, is_marked = [], set(), playinput.marks_content(ctx)
    for hit in frame.hits if frame is not None else ():
        if hit.trail not in seen and "scrollpanel" in playinput.kinds(ctx, hit):
            out += _changed(session, hit, scrollpanel.info(frame, hit, is_marked))
        seen.add(hit.trail)
    return out


def _glided(frame, session: SSession, now_s: float) -> list:
    """One step of every gliding zoom (trail, path, value): ``Scale`` towards its target by ``zoom.GLIDE_SPEED`` a
    second since the last step; a glide that has arrived, or whose widget has left the frame, ends."""
    out = []
    for key, (glide, last, scale) in list(session.glides.items()):
        trail, uid = key
        source = playinput.by_trail(frame, trail)
        if source is None:
            del session.glides[key]
            continue
        held = ids.value(source, uid, zoom.SCALE)
        depth = float(held[2]) if isinstance(held, (tuple, list)) and len(held) > 2 else 1.0
        values, is_arrived = zoom.step(glide, scale, now_s - last, depth)
        out += [(trail, (uid, property_id), kept) for property_id, kept in values.items()]
        if is_arrived:
            del session.glides[key]
        else:
            session.glides[key] = (glide, now_s, values[zoom.SCALE][0])
    return out


def is_timed(ctx, frame, session: SSession) -> bool:
    """Whether the frame shows a component that needs the clock (a sprite or list animation, a zoom gliding)."""
    return bool(
        session.glides
        or holders(ctx, frame, session, ids.SPRITE_ANIMATION)
        or holders(ctx, frame, session, ids.LIST_ANIMATION)
    )


def _siblings(frame) -> dict:
    """The placed widgets of each parent (parent trail -> its children's trails, in drawing order)."""
    out: dict = {}
    for hit in frame.hits:
        children = out.setdefault(hit.trail[:-1], [])
        if hit.trail not in children:
            children.append(hit.trail)
    return out


def _changed(session: SSession, hit, values: dict) -> list:
    """The (trail, path, value) of ``values`` (path -> value) that differ from what the clock gave before."""
    out = []
    for path, held in values.items():
        key = (hit.trail, path)
        if session.given.get(key) != held:
            session.given[key] = held
            out.append((hit.trail, path, held))
    return out
