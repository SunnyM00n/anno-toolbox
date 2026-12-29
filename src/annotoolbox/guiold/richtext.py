"""2070's text style sheet: its rules, the declarations each element of a text gets, and a label's class.

``CStyleSheet.read(tree)`` reads ``html4.css`` then ``textstyles.css`` (2070 only; empty for 1404 and 1701);
``declarations(element, ancestors)`` merges every rule that styles an element, as the layout (``richlayout``) takes
them; ``get(name)`` is the ``SStyle`` of a class or element name, what a label's ``STYLESELECTOR`` sets. The rules:
docs/ui/old-gui.md, "Style classes, tables, icons in texts".
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from .gui2070 import decode_text, parse_css
from .richmarkup import attributes as attributes
from .richmarkup import parse, plain_text

SHEETS = ("data/config/gui/html4.css", "data/config/gui/textstyles.css")  # [I] the defaults first, as a browser
SHEET = SHEETS[1]
SIDES = ("top", "right", "bottom", "left")
EM = 14.0  # an ``em`` where the style sets no font size: the page's stand-in size
NAMED = {"white": (255, 255, 255), "black": (0, 0, 0)}  # the colour names the sheet uses
_HEX = re.compile(r"#?([0-9a-fA-F]{6})")


@dataclass(frozen=True)
class SStyle:
    """What a label takes from a class of the sheet (None: the class does not set it)."""

    color: tuple[int, int, int] | None = None
    size: float | None = None  # reference pixels
    is_bold: bool | None = None
    is_italic: bool | None = None
    is_upper_case: bool = False
    width: float | None = None  # an icon's size where the class gives one
    height: float | None = None
    is_block: bool = False  # ``display: block``
    margin: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)  # top, right, bottom, left, in pixels
    padding: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    align: str | None = None  # text-align
    line_height: float | None = None  # pixels
    background: tuple[int, int, int] | None = None
    is_inline: bool = False  # ``display: inline-block``
    picture: str | None = None  # ``background-image``: a background file (``.bkg``) behind the box
    share: float | None = None  # a ``width`` in percent, as a share of the width around it
    gradient: tuple[int, int, int] | None = None  # ``gradient-color``: the colour at the bottom
    selector: str = ""  # the class or element name it was read for: what a label's text is wrapped in

    @property
    def boxed(self) -> bool:
        """Whether it is drawn as a box of its own: an inline block, or anything with a background picture."""
        return self.is_inline or self.picture is not None


def _px(value: str | None, em: float | None = None) -> float | None:
    """A length in pixels: ``12px``, ``12``, or (with ``em``, the font size) ``0.6em``."""
    match = re.fullmatch(r"\s*(-?(?:\d+\.?\d*|\.\d+))\s*(px|em)?\s*", value or "")  # a stray "." is no number
    if match is None or (match.group(2) == "em" and em is None):
        return None
    return float(match.group(1)) * (em if match.group(2) == "em" else 1.0)


def _color(value: str | None) -> tuple[int, int, int] | None:
    text = (value or "").strip()
    match = _HEX.fullmatch(text)
    if match is None:
        return NAMED.get(text.lower())
    return tuple(int(match.group(1)[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _picture(value: str | None) -> str | None:
    """A ``url("data\\...")``'s game path."""
    match = re.fullmatch(r"\s*url\(\s*[\"']?([^\"')]+)[\"']?\s*\)\s*", value or "")
    return re.sub(r"[\\/]+", "/", match.group(1)).lower() if match else None


def _share(value: str | None) -> float | None:
    match = re.fullmatch(r"\s*(\d+\.?\d*|\.\d+)\s*%\s*", value or "")
    return float(match.group(1)) / 100.0 if match else None


def _sides(decl: dict[str, str], name: str, em: float) -> tuple[float, float, float, float]:
    return tuple(_px(decl.get(f"{name}-{side}"), em) or 0.0 for side in SIDES)  # type: ignore[return-value]


def style_of(decl: dict[str, str]) -> SStyle:
    """One rule's declarations: the colour, and a gradient's bottom colour (``gradient-color``) beside it."""
    weight = (decl.get("font-weight") or "").strip()
    bold = None if not weight else weight in ("bold", "bolder") or (weight.isdigit() and int(weight) >= 600)
    style, size = (decl.get("font-style") or "").strip(), _px(decl.get("font-size"))
    em = size or EM
    align, display = (decl.get("text-align") or "").strip() or None, (decl.get("display") or "").strip()
    return SStyle(_color(decl.get("color")), size, bold, None if not style else style == "italic",
                  (decl.get("text-transform") or "").strip() == "uppercase", _px(decl.get("width"), em),
                  _px(decl.get("height"), em), display == "block", _sides(decl, "margin", em),
                  _sides(decl, "padding", em), align, _px(decl.get("line-height"), em),
                  _color(decl.get("background-color")), display == "inline-block",
                  _picture(decl.get("background-image")), _share(decl.get("width")),
                  _color(decl.get("gradient-color")))  # fmt: skip


Step = tuple[str, tuple[str, ...]]  # an element of a text, or a part of a selector: its name ("" any) and classes


@dataclass(frozen=True)
class SRule:
    """A rule of the sheet: its selector's parts (the element it styles last), its declarations, its place."""

    steps: tuple[Step, ...]
    decl: tuple[tuple[str, str], ...]
    order: int

    @property
    def weight(self) -> tuple[int, int, int]:
        """CSS's order: more classes, then more elements, then the later rule win."""
        return sum(len(classes) for _, classes in self.steps), sum(bool(tag) for tag, _ in self.steps), self.order

    def matches(self, element: Step, ancestors: tuple[Step, ...]) -> bool:
        """Whether it styles ``element`` inside ``ancestors`` (outermost first): its last part the element, each
        earlier part an ancestor further out."""
        if not _fits(self.steps[-1], element):
            return False
        position = len(ancestors)
        for step in reversed(self.steps[:-1]):
            position = next((k for k in range(position - 1, -1, -1) if _fits(step, ancestors[k])), -1)
            if position < 0:
                return False
        return True


def _fits(step: Step, element: Step) -> bool:
    return (not step[0] or step[0] == element[0]) and set(step[1]) <= set(element[1])


def selector_steps(selector: str) -> tuple[Step, ...] | None:
    """``td.cell .note b`` as its parts, None for one the page does not read (a state such as ``:hover``)."""
    steps = []
    for part in selector.lower().split():
        match = re.fullmatch(r"([a-z][\w-]*)?((?:\.[a-z][\w-]*)*)", part)
        if match is None or not part:
            return None
        steps.append(
            (match.group(1) or "", tuple(class_name for class_name in match.group(2).split(".") if class_name))
        )
    return tuple(steps) or None


def classes_of(attrs: dict) -> tuple[str, ...]:
    """An element's classes (``class="a b"``), lower case."""
    return tuple((attrs.get("class") or "").lower().split())


class CStyleSheet:
    """The sheet's styles by name (``styles``: a class without its dot, an element name as it is, lower case) and all
    its rules (``rules``), which ``declarations`` and ``match`` apply to an element inside its ancestors."""

    def __init__(self, styles: dict[str, SStyle] | None = None, rules: list[SRule] | None = None) -> None:
        self.m_styles, self.m_rules = styles or {}, rules or []
        self._m_declared: dict[tuple, dict[str, str]] = {}

    @classmethod
    def parse(cls, text: str) -> CStyleSheet:
        styles: dict[str, SStyle] = {}
        rules: list[SRule] = []
        for selectors, decl in parse_css(text):
            for sel in selectors:
                steps = selector_steps(sel)
                if steps is None:
                    continue
                rules.append(SRule(steps, tuple(decl.items()), len(rules)))
                if re.fullmatch(r"\.?[A-Za-z][\w-]*", sel):  # one class or one element
                    name = sel.lstrip(".").lower()
                    styles[name] = replace(style_of(decl), selector=name)
        return cls(styles, rules)

    @classmethod
    def read(cls, tree) -> CStyleSheet:
        """The game's sheets in order, the defaults first; empty where it has none."""
        found = [decode_text(tree.read(path)) for path in SHEETS if tree.exists(path)]
        if not tree.exists(SHEET):
            return cls()
        return cls.parse("\n".join(found))

    def get(self, name: str | None) -> SStyle | None:
        return self.m_styles.get(name.strip().lower()) if name else None

    def declarations(self, element: Step, ancestors: tuple[Step, ...] = ()) -> dict[str, str]:
        """Every declaration of the rules that style ``element`` inside ``ancestors``, merged in CSS's order (a sheet
        built from ``styles`` alone: its classes', then its name's)."""
        key = (element, ancestors)
        if key not in self._m_declared:
            if self.m_rules:
                hits = sorted(
                    (rule for rule in self.m_rules if rule.matches(element, ancestors)), key=lambda r: r.weight
                )
                self._m_declared[key] = {k: value for rule in hits for k, value in rule.decl}
            else:
                self._m_declared[key] = {}
        return self._m_declared[key]

    def own_alignment(self, selector: str) -> tuple[str, str]:
        """The ``text-align`` and ``vertical-align`` the classes of a label's ``STYLESELECTOR`` set (the last class
        that sets one wins), lower case; "" for one no class sets. A label with ``ALIGNMENT_HORIZONTAL`` 4 or
        ``ALIGNMENT_VERTICAL`` 3 takes these (docs/ui/translation.md 2.8)."""
        found = {"text-align": "", "vertical-align": ""}
        for name in selector.replace(",", " ").lower().split():
            decl = self.declarations(("", (name,)))
            for key in found:
                found[key] = decl.get(key, found[key]).strip().lower()
        return found["text-align"], found["vertical-align"]

    def match(self, element: Step, ancestors: tuple[Step, ...] = ()) -> SStyle | None:
        """The style of ``element`` inside ``ancestors``; None for none (a sheet built from ``styles`` alone looks its
        classes, then its name, up)."""
        if not self.m_rules:
            found = next((self.get(class_name) for class_name in element[1] if self.get(class_name)), None)
            return found or self.get(element[0])
        decl = self.declarations(element, ancestors)
        return style_of(decl) if decl else None


def icon_guids(text: str) -> list[str]:
    """The GUIDs of the ``<icon>`` elements of a text."""
    return [element.attrs.get("guid", "") for element in parse(text).walk() if element.name == "icon"]


def picture_paths(text: str) -> list[str]:
    """The pictures the ``<img>`` elements of a text name (a ``[TAG]`` the game fills is none)."""
    found = (element.attrs.get("src", "") for element in parse(text).walk() if element.name == "img")
    return [source for source in found if source and "[" not in source]


def box_pictures(text: str, sheet: CStyleSheet, around: tuple[Step, ...] = ()) -> list[str]:
    """The background pictures a text draws: of every element whose rules set a ``background-image``."""
    found: list[str] = []

    def walk(element, ancestors: tuple[Step, ...]) -> None:
        for child in element.children:
            if isinstance(child, str):
                continue
            picture = _picture(sheet.declarations(child.step, ancestors).get("background-image"))
            if picture:
                found.append(picture)
            walk(child, (*ancestors, child.step))

    walk(parse(text), around)
    return list(dict.fromkeys(found))


def plain(text: str) -> str:
    """The text without its markup (a break as a new line), for measuring."""
    return plain_text(parse(text))
