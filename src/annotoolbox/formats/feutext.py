"""The HTML a Fire text field starts with: paragraphs with an alignment, runs with a face, size, colour and spacing.

A ``DefineEditText`` with the HTML flag holds Flash's small markup: ``<p align="center"><font face="Roboto Light"
size="22" color="#e6e6e6" letterSpacing="-1.000000" kerning="0">50%</font></p>``. ``parse`` gives the paragraphs and
runs; ``plain`` gives the text without the markup. Other tags raise ``CFeuError`` (none occurs in the 2205 install).
"""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser

from .feuread import CFeuError


@dataclass(frozen=True)
class SRun:
    text: str
    face: str
    size: float
    color: tuple[int, int, int]
    letter_spacing: float  # in pixels, may be negative
    kerning: bool


@dataclass(frozen=True)
class SParagraph:
    align: str  # left, center, right or justify
    runs: tuple[SRun, ...]


class _Reader(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.m_paragraphs: list[SParagraph] = []
        self.m_runs: list[SRun] = []
        self.m_align: str | None = None
        self.m_font: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        if tag == "p" and self.m_align is None:
            self.m_align = values.get("align", "left")
        elif tag == "font" and self.m_font is None and self.m_align is not None:
            self.m_font = values
        else:
            raise CFeuError(f"markup <{tag}> not understood here")

    def handle_endtag(self, tag: str) -> None:
        if tag == "font":
            self.m_font = None
        elif tag == "p" and self.m_align is not None:
            self.m_paragraphs.append(SParagraph(self.m_align, tuple(self.m_runs)))
            self.m_align, self.m_runs = None, []

    def handle_data(self, data: str) -> None:
        if self.m_font is None or self.m_align is None:
            if data.strip():
                raise CFeuError(f"text {data!r} outside a font run")
            return
        font = self.m_font
        try:
            color = int(font.get("color", "#000000").lstrip("#"), 16)
            run = SRun(
                data,
                font.get("face", ""),
                float(font.get("size", "0")),
                (color >> 16 & 255, color >> 8 & 255, color & 255),
                float(font.get("letterspacing", "0")),  # the parser lower-cases attribute names
                font.get("kerning", "0") != "0",
            )
        except ValueError as error:
            raise CFeuError(f"font attribute not a number: {error}") from None
        self.m_runs.append(run)


def parse(markup: str) -> list[SParagraph]:
    """The paragraphs of a markup text; a paragraph without a font run (an empty line) has no runs."""
    reader = _Reader()
    reader.feed(markup)
    reader.close()
    if reader.m_align is not None:
        raise CFeuError("a paragraph is not closed")
    return reader.m_paragraphs


def plain(markup: str) -> str:
    """The text of the paragraphs, one line each."""
    return "\n".join("".join(run.text for run in paragraph.runs) for paragraph in parse(markup))
