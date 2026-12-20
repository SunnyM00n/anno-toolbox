"""What a movie's timelines and code give the neutral view: frame labels as states, animated depths as tracks, and the
screens' data fields and events as slots (no Qt).

``timeline_of`` finds the frames a tree row stands for (the stage, a sprite, or a placement of one);
``label_states`` turns its labelled frame ranges into states, ``depth_tracks`` the depths whose position or alpha
changes from frame to frame into tracks (a held value: the movie plays no tweens), and ``code_slots`` reads the code
blocks into one slot per data field a screen takes and per event it raises or listens to (``feuscreens``). A block that
does not read gives no slots. docs/formats/anno2205-fire-runtime.md, "States" and "Screens".
"""

from __future__ import annotations

from ..formats import feuabcread, feuedit, feuread, feuscreens, feutimeline
from ..uimodel import curves
from ..uimodel.records import EStateKind, SDataSlot, SKey, SProperty, SState, STrack
from ..uimodel.values import EValueKind

TWIPS = 20
FIELD_KINDS = {"Boolean": EValueKind.BOOL, "int": EValueKind.NUMBER, "uint": EValueKind.NUMBER,
               "Number": EValueKind.NUMBER, "String": EValueKind.TEXT}  # fmt: skip


def timeline_of(movie: feuread.SMovie, defs: dict, kind: str, key: tuple) -> list[feutimeline.SFrame] | None:
    """The frames of a tree row: a timeline row (``key`` the sprite's id, 0 the stage) or a placement of a sprite;
    None for a row without frames."""
    if kind == "timeline":
        tags = movie.tags if key[0] == 0 else defs[key[0]].children
    elif kind == "place":
        owner, index = key
        placed = feuread.read_placement((movie.tags if owner == 0 else defs[owner].children)[index]).char_id
        tag = defs.get(placed) if placed is not None else None
        tags = tag.children if tag is not None and tag.code == feuread.DEFINE_SPRITE else None
    else:
        return None
    return feutimeline.frames(tags) if tags is not None else None


def label_states(timeline: list[feutimeline.SFrame] | None) -> tuple[SState, ...]:
    """Each frame label of the timeline as a named state with the frames it covers."""
    return tuple(
        SState(
            EStateKind.NAMED, found.label,
            (SProperty("first_frame", EValueKind.NUMBER, found.first), SProperty("last_frame", EValueKind.NUMBER, found.last)),
        )
        for found in feutimeline.label_ranges(timeline or [])
    )  # fmt: skip


def _held(moments: list[tuple[float, object]]) -> tuple[SKey, ...]:
    """The keys of a value that changes: its first value and each later change, each held to the next."""
    keys: list[SKey] = []
    for time_s, value in moments:
        if not keys or keys[-1].value != value:
            keys.append(SKey(time_s, value, curves.HOLD))
    return tuple(keys)


def depth_tracks(node_id: str, timeline: list[feutimeline.SFrame] | None, rate: float) -> tuple[STrack, ...]:
    """A track per animated depth and property: ``depth <n> position`` (pixels) and ``depth <n> alpha`` (the colour
    transform's alpha multiplier). A depth whose value never changes has none."""
    found: dict[tuple[int, str], list[tuple[float, object]]] = {}
    for frame in timeline or []:
        time_s = (frame.number - 1) / rate if rate else 0.0
        for obj in frame.objects:
            found.setdefault((obj.depth, "position"), []).append(
                (time_s, (obj.matrix.tx / TWIPS, obj.matrix.ty / TWIPS))
            )
            alpha = obj.cxform.multipliers[3] if obj.cxform is not None else 1.0
            found.setdefault((obj.depth, "alpha"), []).append((time_s, alpha))
    tracks = []
    for (depth, name), moments in sorted(found.items()):
        keys = _held(moments)
        if len(keys) > 1:
            tracks.append(STrack(node_id, f"depth {depth} {name}", keys))
    return tuple(tracks)


def code_slots(movie: feuread.SMovie) -> tuple[SDataSlot, ...]:
    """The screens' data fields (kind by the conversion the frame applies) and events (the callbacks the movie offers,
    the calls it makes to the game, the listeners it adds) of every code block of the movie."""
    slots: list[SDataSlot] = []
    for tag in feuedit.abc_tags(movie):
        try:
            reports = feuscreens.analyse(feuabcread.read(feuread.read_abc(tag).abc))
        except feuread.CFeuError:
            continue
        for name, report in reports.items():
            slots += [SDataSlot(f"{name}.{data.name}", FIELD_KINDS.get(data.type_name, EValueKind.REFERENCE))
                      for data in report.data_fields]  # fmt: skip
            slots += [SDataSlot(f"{name}.{callback}", EValueKind.EVENT, "callback") for callback in report.callbacks]
            slots += [SDataSlot(f"{name}.{call.target}.{call.name}", EValueKind.EVENT, "call to the game")
                      for call in report.external_calls]  # fmt: skip
            slots += [SDataSlot(f"{name}.{item.receiver}:{item.event}", EValueKind.EVENT, item.handler)
                      for item in report.listeners]  # fmt: skip
    return tuple(slots)
