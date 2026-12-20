"""The preview's baseline: the values the game really shows, derived from the layouts the running game showed in many sessions and shipped as
``data/ui-baseline-117.json`` (references and plain values only: a text id, a picture path, a flag).

Per widget file and widget (its name CRC), and per placing context where that changes the value, the file holds the
value the game held most often, with its share. ``CBaseline.apply`` hands the layout what fills a value the preview
would make up: a label's filler text, an image's stand-in picture, the items of a list nothing is known of. It never
replaces a computed value: ``disagreement`` and ``CRecordedCount`` report where the two differ (``SConflict``).
docs/apps/ui-editor.md, "The baseline".
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from ..formats import phoenixedit
from . import listlayout, pictures, placeholders, previewdefaults, textnumbers

DATA = Path(__file__).parent / "data" / "ui-baseline-117.json"
# the built-in properties it fills (``layout``), as value paths
VISIBLE, IMAGE_ID = (phoenixedit.BUILTIN["Visible"],), (phoenixedit.BUILTIN["DynamicImageId"],)
TEXT = (phoenixedit.BUILTIN["Text"],)
BASELINE_TEXT = (0xBA5E1E01,)  # a label's baseline text, handed to ``labels.label_text`` among its values


@dataclass(frozen=True)
class SConflict:
    """A recorded value the preview's rules computed otherwise: the computed one is shown."""

    file: str  # the widget file's GUID
    widget: str  # the widget's name CRC (hex)
    context: str  # the placing container the record belongs to, "" for any
    field: str  # "visible" or "items"
    computed: object
    recorded: object
    share: int  # of the recordings that held it, percent (0: not kept with the value)

    @property
    def key(self) -> tuple[str, str, str, str]:
        return self.file, self.widget, self.context, self.field

    def describe(self, name: str = "") -> str:
        """One line: the widget (``name`` where known), what was computed and what the game held."""
        who = f"{name or self.widget} of {self.file[:8]}"
        share = f" in {self.share} % of the recordings" if self.share else ""
        return f"{who}: {self.field} computed {self.computed}, the game held {self.recorded}{share}"


class CRecordedCount(int):
    """The items the game held in a placed list, with whose record it is, so that a list the rules count otherwise
    can report it (``conflict``)."""

    m_file: str
    m_widget: str
    m_context: str
    m_share: int

    def __new__(cls, count: int, file: str, widget: str, context: str, share: int) -> CRecordedCount:
        found = super().__new__(cls, count)
        found.m_file, found.m_widget, found.m_context, found.m_share = file, widget, context, share
        return found

    def __repr__(self) -> str:  # a part of what the layout keeps a result by: two widgets' records stay apart
        return f"recorded({int(self)}, {self.m_file}, {self.m_widget}, {self.m_context})"

    def conflict(self, computed: int) -> SConflict:
        return SConflict(
            self.m_file, self.m_widget, self.m_context, "items", computed, int(self), self.m_share
        )  # fmt: skip


@dataclass(frozen=True)
class SOwn:
    """What the game held of one own property of a widget file: a flag (``value`` a bool), an enum entry's id
    (``is_enum``) or a number, and the share of the sessions that held it, in percent."""

    value: object
    share: int
    is_enum: bool = False


class CBaseline:
    """The shipped values; ``for_install`` binds them to an install (which texts and pictures it has)."""

    def __init__(self, data: dict, files=None) -> None:
        self.m_data, self.m_files = data, files
        self.m_entries: dict[str, dict] = data.get("files", {})
        self.m_contexts: dict[str, dict] = data.get("contexts", {})
        self.m_exists: dict[str, bool] = {}  # picture path -> whether the install has it
        self.m_own_cache: dict[str, dict[int, SOwn]] = {}

    @property
    def build(self) -> int:
        return int(self.m_data.get("game_build") or 0)

    def counts(self) -> dict:
        return dict(self.m_data.get("counts") or {})

    def for_install(self, files) -> CBaseline:
        """The same values over the files of an install."""
        return CBaseline(self.m_data, files)

    def own(self, file: str) -> dict[int, SOwn]:
        """The own properties of the widget file ``file`` the game held in most of the sessions, by UniqueId: a flag, an
        enum entry's id or a number that is no player's. A preview that has no value given by the placing file reads
        these before it makes one up (precedence: given > recorded > made up)."""
        found = self.m_own_cache.get(file)
        if found is None:
            held = self.m_data.get("own", {}).get(file, {})
            found = self.m_own_cache[file] = {
                int(uid, 16): SOwn(entry[0], entry[1], len(entry) > 2) for uid, entry in held.items()
            }
        return found

    def entry(self, file: str, crc: str, context: str = "") -> dict:
        """What the game held for the widget ``crc`` of the widget file ``file``, as the placing ``context`` changes
        it: ``{field: [value, share %]}`` (fields ``t`` text id, ``n`` plain text, ``i`` picture, ``v`` visibility)."""
        found = self.m_entries.get(file, {}).get(crc, {})
        if context:
            found = {**found, **self.m_contexts.get(file, {}).get(context, {}).get(crc, {})}
        return found

    def text(self, ctx, entry: dict) -> str | None:
        """The text the baseline gives, in the language of ``ctx``: a text id's line, a character's name from the
        preview settings' cast, a sample number of a recorded number's shape (never the recorded value), or a text
        without digits ("" for a label the game left empty) as it is; None where the install has no line."""
        if "t" in entry:
            return self.m_files.text_of(entry["t"][0], ctx.m_language) if self.m_files is not None else None
        if "r" in entry:
            return _person(ctx, entry["r"][0]).name
        plain = entry["n"][0] if "n" in entry else None
        if plain is None or not any(c.isdigit() for c in plain):
            return plain
        if self.m_files is None:
            return None
        return textnumbers.CTypedSample(textnumbers.shaped(self.m_files, ctx.m_language, plain), "recorded")

    def picture(self, ctx, entry: dict) -> str | None:
        """The picture the baseline gives: its path, "" where the game showed none, a character's portrait or logo
        from the preview settings' cast; None where the install has no file for it."""
        if "p" in entry:
            who = _person(ctx, entry["p"][0][:2])
            return who.emblem_icon if entry["p"][0][2] == "emblem" else who.portrait_icon
        held = entry.get("i")
        if not held:
            return None
        value = held[0]
        if value == "":
            return ""
        tree = getattr(self.m_files, "m_tree", None)
        if tree is None:
            return None
        if value not in self.m_exists:
            self.m_exists[value] = any(tree.exists(path) for path in pictures.candidates(value))
        return value if self.m_exists[value] else None

    def apply(self, ctx, file: str, crc: str, context: str, kind: str, values: dict, written: dict) -> dict:
        """What the baseline fills in an instance's ``values``: the label's baseline text where its own is a filler or
        none, the image's picture where it is a stand-in, and the items a placed list held (used only where nothing
        is known of them, ``listlayout.element_count``). Never a computed value: ``disagreement`` reports those.
        ``written`` is not used here. Empty where nothing applies."""
        entry = self.entry(file, crc, context)
        if not entry:
            return {}
        out: dict = {}
        if kind == "container" and "c" in entry:
            out[(listlayout.RECORDED,)] = CRecordedCount(entry["c"][0], file, crc, context, _share(entry["c"]))
        if kind == "label":
            current = values.get(TEXT)
            if current is None or placeholders.is_filler(current):
                text = self.text(ctx, entry)
                if text is not None:
                    out[BASELINE_TEXT] = text
        elif kind == "image":
            current = values.get(IMAGE_ID)
            if isinstance(current, str) and current.startswith(placeholders.PICTURE):
                shown = self.picture(ctx, entry)
                if shown is not None:
                    out[IMAGE_ID] = shown
        return out

    def disagreement(
        self, file: str, crc: str, context: str, values: dict, written: dict
    ) -> SConflict | None:  # fmt: skip
        """The visibility a binding computed (``written``) where the game held the other one; None where they agree
        or nothing was computed."""
        held = self.entry(file, crc, context).get("v")
        computed = values.get(VISIBLE)
        if not held or VISIBLE not in written or not isinstance(held[0], bool) or computed == held[0]:
            return None
        return SConflict(file, crc, context, "visible", computed, held[0], _share(held))


def _share(held: list) -> int:
    return int(held[1]) if len(held) > 1 and isinstance(held[1], (int, float)) else 0


def per_hover(scope, guid: str | None) -> bool:
    """Whether a label of the file ``scope`` evaluates shows what is hovered: a binding writes its text from a
    property of the file named for a tooltip. The game fills it for each hover, so no text the game showed once
    belongs to an always placed copy."""
    return any(
        target.kind == "path"
        and target.instance == guid
        and tuple(target.ids) == TEXT
        and any(
            source.ids and "tooltip" in scope.m_own_info.get(source.ids[0], {}).get("name", "").lower()
            for source in binding.sources
        )  # fmt: skip
        for binding in scope.m_graph.bindings
        for target in binding.targets
    )


def _person(ctx, who: list) -> previewdefaults.SCharacter:
    """The preview settings' character of a role and its place in the role's list (the first where the cast is
    shorter)."""
    cast = previewdefaults.current(ctx).cast(who[0])
    return cast[who[1]] if who[1] < len(cast) else cast[0]


@lru_cache(maxsize=1)
def shipped() -> CBaseline | None:
    """The shipped file, None where it is missing or not this format."""
    try:
        data = json.loads(DATA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return CBaseline(data) if isinstance(data, dict) and data.get("format") == 1 else None
