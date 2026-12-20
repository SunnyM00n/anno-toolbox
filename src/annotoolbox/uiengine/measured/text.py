"""The measured values of text: the text atoms' leading, a label's box, line breaking and cutting, glyph details and
markup (``labels``, ``textmetrics``, ``textmarkup``; docs/ui/117/layout.md "Measured, open"). ``ENTRIES`` is read
through ``measured.value``; ``textrules`` holds the rules that read it.
"""

from __future__ import annotations

from .record import SMeasured

_LAYOUT = "the text layout: no file states it (open, stays measured)"
_PROBE = "the text probe, 146 labels"

ENTRIES: tuple[SMeasured, ...] = (
    SMeasured("text.atoms_leading", 1.2, None, "the running game: 381 of 384 shown labels that are given none", "2026-12-05",
              "the default of the text atoms' property container: no shipped file states it (searched 2026-12-08); stays "
              "measured"),
    SMeasured("text.atoms_take_stored", True, False, "the running game: 3 labels of two scenes", "2026-12-05",
              "how the property container is copied to the atoms (open)"),
    SMeasured("text.box_by_sizing_mode", True, False, "the running game: 37,416 labels", "2026-12-01", _LAYOUT),
    SMeasured("text.box_starts_at_text", True, False, "the running game: 1,216 of 1,216 boxes", "2026-12-01", _LAYOUT),
    SMeasured("text.baseline_on_plane_bottom", True, False, f"{_PROBE}; the running game: 4,986 of 4,998 labels", "2026-12-01",
              _LAYOUT),
    SMeasured("text.first_line_is_font_height", True, False, f"{_PROBE}; the running game: 4,986 of 4,998 labels", "2026-12-01",
              _LAYOUT),
    SMeasured("text.ellipsis", "...", chr(0x2026), _PROBE, "2026-12-01", _LAYOUT),
    SMeasured("text.long_word_splits", True, False, _PROBE, "2026-12-01", _LAYOUT),
    SMeasured("text.clip_reports_plane", True, False, f"{_PROBE}; the running game: 1,608 + 801 labels", "2026-12-01", _LAYOUT),
    SMeasured("text.vertical_keeps_whole_lines", True, False, f"{_PROBE}; the running game: 1,608 + 801 labels", "2026-12-01",
              _LAYOUT),
    SMeasured("text.trailing_blanks_no_room", True, False, "the running game: the wrapped labels without markup", "2026-12-01",
              _LAYOUT),
    SMeasured("text.leading_blanks_take_room", True, False, "the running game: 47 markup labels", "2026-12-05", _LAYOUT),
    SMeasured("text.soft_hyphen_no_room", True, False, "the running game: 5 of 5 labels", "2026-12-01", _LAYOUT),
    SMeasured("text.missing_space_is_space", True, False, "the running game: 50 of 50 labels with U+00A0", "2026-12-01", _LAYOUT),
    SMeasured("text.unknown_tag_shown", True, False, "the running game: 47 markup labels", "2026-12-05",
              "the markup's rule for a tag outside its set: no file states it (open, stays measured)"),
    SMeasured("text.picture_centred_counts_whole", True, False, "the running game: 13 labels [I]", "2026-12-01", _LAYOUT),
)  # fmt: skip
