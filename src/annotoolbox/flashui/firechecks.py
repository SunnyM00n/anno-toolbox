"""The checks of the Fire source's own: what is wrong with a movie rather than with how it is laid out (no Qt).

``checks(movie, ui, path, frame)`` is the source's ``checks`` entry: pictures the install has no file for, pictures
larger than the preview draws, texts whose font descriptor the movie lacks, frame labels two frames of one timeline
share, and the data a screen reads that no data slot carries (``feuscreens``). Each finding is an
``SFrameFinding``; the Flash page's checks dock lists them after the shared layout checks.
docs/ui/2205/flash-ui-editor.md, "Frames, checks and the comparison".
"""

from __future__ import annotations

from ..formats import feuabcread, feuedit, feuread, feuscreens
from ..othergames import ui2205
from ..uicore.framerules import SFrameFinding

MAX_PICTURE_PX = 8192  # the preview draws no picture or stage larger than this wide or high
BASE_DEPTH = 16  # a screen's class chain is followed this far up: a movie's code can name its own base


def picture_findings(movie: feuread.SMovie, ui: ui2205.CUiFiles | None) -> list[SFrameFinding]:
    """Pictures the install has no file for (an atlas entry no table lists), and pictures too large to be drawn."""
    found = []
    for _code, image in feuedit.images(movie):
        if ui is not None:
            is_resolved = (
                ui.atlas_entry(image.atlas_name or "") is not None if image.atlas_name else bool(ui.image(image.path))
            )
            if not is_resolved:
                found.append(SFrameFinding("picture", f"{image.path} does not resolve: the install has no file for it"))
        if max(image.width, image.height) > MAX_PICTURE_PX:
            found.append(
                SFrameFinding("note", f"{image.path} is {image.width} x {image.height}: larger than {MAX_PICTURE_PX}")
            )
    stage = movie.stage
    if max(stage[1] - stage[0], stage[3] - stage[2]) / 20 > MAX_PICTURE_PX:
        found.append(SFrameFinding("note", f"the stage is larger than {MAX_PICTURE_PX} pixels"))
    return found


def font_findings(movie: feuread.SMovie) -> list[SFrameFinding]:
    """A text that names a font id no font descriptor of the movie carries."""
    known = {font.font_id for font in feuedit.fonts(movie)}
    return [
        SFrameFinding("font", f"text {text.char_id} names font {text.font_id}, which the movie has no descriptor for")
        for text in feuedit.texts(movie)
        if text.font_id is not None and text.font_id not in known
    ]


def _label_findings(tags: list[feuread.STag], where: str) -> list[SFrameFinding]:
    frames: dict[str, list[int]] = {}
    number = 1
    for tag in tags:
        if tag.code == feuread.FRAME_LABEL:
            frames.setdefault(feuread.cstr(tag.body, 0)[0], []).append(number)
        elif tag.code == feuread.SHOW_FRAME:
            number += 1
    return [
        SFrameFinding("label", f"{where}: the label {label!r} is on frames {', '.join(map(str, numbers))}")
        for label, numbers in frames.items()
        if len(numbers) > 1
    ]


def label_findings(movie: feuread.SMovie) -> list[SFrameFinding]:
    """Frame labels that more than one frame of a timeline (the stage, a sprite) carries: a jump to one is ambiguous."""
    found = _label_findings(movie.tags, "the stage")
    for cid, tag in feuread.definitions(movie).items():
        if tag.code == feuread.DEFINE_SPRITE:
            found += _label_findings(tag.children or [], f"sprite {cid}")
    return found


def data_findings(movie: feuread.SMovie) -> list[SFrameFinding]:
    """The data fields a screen's ``UpdateGameData`` reads that neither it nor a class it extends carries as a data
    slot (a field ``GetData`` brings and a setter takes)."""
    found = []
    for tag in feuedit.abc_tags(movie):
        try:
            reports = feuscreens.analyse(feuabcread.read(feuread.read_abc(tag).abc))
        except feuread.CFeuError:
            continue
        for name, report in reports.items():
            carried, chain, current = set(), 0, report
            while current is not None and chain < BASE_DEPTH:
                carried |= {data.name for data in current.data_fields}
                current, chain = reports.get(current.super_name), chain + 1
            found += [
                SFrameFinding("data", f"{name} reads {field}, which no data slot of it or its base carries")
                for field in dict.fromkeys(report.data_reads)
                if field not in carried
            ]
    return found


def checks(movie: feuread.SMovie, ui: ui2205.CUiFiles | None, key: str, frame=None, root=None) -> list[SFrameFinding]:
    """Every check of one movie (``key``: its path; ``frame`` and ``root``, the placed frame and the open file's root,
    are not asked here)."""
    return picture_findings(movie, ui) + font_findings(movie) + label_findings(movie) + data_findings(movie)
