"""The gap map as a table, a JSON file and a document (docs/gap-map-2070.md, ``scripts/gapmap.py``).

``render_json`` is the whole map, ``render_document`` a new document, ``merge_document`` the same document again: only the
generated section is replaced, and the hand-kept review table keeps its cells (a system new to the map gets an empty row).
The review columns are for the three reviewers: the library modules of today (2070 only) and the action.
"""

from __future__ import annotations

import json

from ..patterns import patterndata
from . import gapmap
from .gapmap import EGapClass, EMatchLevel, SGapMap, SGapRow, SMatch

BEGIN = "<!-- generated:begin gap-map -->"
END = "<!-- generated:end gap-map -->"
REVIEW_BEGIN = "<!-- review:begin -->"
REVIEW_END = "<!-- review:end -->"
SHOWN_ITEMS = 6
NO_VALUE = "-"
_ACTIONS = {
    "2070": "keep, shrink, retire or build",
    "1800": "carry as data, as an extension or not portable",
    "2205": "carry as data, as an extension or not portable",
}
_LEVEL_WORDS = {
    EMatchLevel.STRONG: "shared items",
    EMatchLevel.STATED: "stated",
    EMatchLevel.NAMED: "by name or area",
    EMatchLevel.NONE: "weak",
}


def class_label(gap_class: EGapClass, game: str, against: str) -> str:
    """The class in words: ``117 has it``, ``a sibling has it``, ``only 2070``."""
    return {
        EGapClass.HAS_IT: f"{against} has it",
        EGapClass.SIBLING_HAS_IT: "a sibling has it",
        EGapClass.ONLY_THIS_GAME: f"only {game}",
    }[gap_class]


def headline(gap_map: SGapMap) -> str:
    """The counts in one sentence."""
    counts, levels = gapmap.class_counts(gap_map), gapmap.level_counts(gap_map)
    differs = sum(1 for row in gap_map.rows if row.sheet_check == "differs")
    has_it = counts[EGapClass.HAS_IT]
    by_level = ", ".join(f"{levels[level]} {_LEVEL_WORDS[level]}" for level in levels)
    return (
        f"{len(gap_map.rows)} systems of {gap_map.game}: {has_it} that {gap_map.against} has ({by_level}), "
        f"{counts[EGapClass.SIBLING_HAS_IT]} that only a sibling has, {counts[EGapClass.ONLY_THIS_GAME]} only in "
        f"{gap_map.game}; the sheet's own verdict on {gap_map.against} differs from the match for {differs}"
    )


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ") or NO_VALUE


def _evidence(match: SMatch) -> str:
    parts = []
    for label, names in (("templates", match.templates), ("tags", match.tags), ("Lua", match.lua_classes)):
        if names:
            more = f" +{len(names) - SHOWN_ITEMS}" if len(names) > SHOWN_ITEMS else ""
            parts.append(f"{label}: {', '.join(names[:SHOWN_ITEMS])}{more}")
    parts += [word for flag, word in ((match.is_same_name, "same name"), (match.is_same_area, "same area")) if flag]
    if match.note:
        parts.append(match.note)
    return "; ".join(parts)


def _match_text(match: SMatch | None, with_game: bool) -> str:
    if match is None:
        return ""
    name = f"{match.game} `{match.system}`" if with_game else f"`{match.system}`"
    return f"{name} ({_LEVEL_WORDS[match.level]}, {match.score:.2f})"


def _core_cells(row: SGapRow) -> tuple[str, str]:
    cores = []
    for feed in row.cores:
        mark = " (candidate)" if feed.is_candidate else ""
        cores.append(f"{feed.core}{mark}: scope {feed.scope}; supply {feed.supply}; transfers {feed.transfers}")
    return "<br>".join(cores), "<br>".join(feed.generalise for feed in row.cores)


def _sheet_cell(row: SGapRow) -> str:
    if not row.sheet_words:
        return ""
    return " + ".join(row.sheet_words) + (" (differs)" if row.sheet_check == "differs" else "")


def _row_cells(gap_map: SGapMap, row: SGapRow) -> list[str]:
    system = row.system
    core, generalise = _core_cells(row)
    return [
        f"`{system.name}`",
        system.area,
        f"{len(system.templates)} / {len(system.tags)} / {len(system.lua_classes)}",
        class_label(row.gap_class, gap_map.game, gap_map.against),
        _match_text(row.against, with_game=False),
        _evidence(row.against) if row.against else "",
        "; ".join(_match_text(match, with_game=True) for match in row.siblings),
        _sheet_cell(row),
        core,
        generalise,
    ]


def render_table(gap_map: SGapMap) -> str:
    """The map as a Markdown table, one row per system."""
    head = [
        "System",
        "Area",
        "Templates / tags / Lua",
        "Class",
        f"Best match in {gap_map.against}",
        "Shared items",
        "In a sibling",
        f"Sheet says of {gap_map.against}",
        "Feeds core",
        "Core must generalise",
    ]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(_cell(cell) for cell in _row_cells(gap_map, row)) + " |" for row in gap_map.rows]
    return "\n".join(lines) + "\n"


def render_section(gap_map: SGapMap) -> str:
    """The generated section, from its begin mark to its end mark."""
    return (
        f"{BEGIN}\n\n"
        f"Generated by `scripts/gapmap.py {gap_map.game} --against {gap_map.against}` from the stored system files; "
        "edits here are lost.\n\n"
        f"{headline(gap_map)}.\n\n"
        f"{render_table(gap_map)}\n{END}"
    )


def _review_head(game: str) -> list[str]:
    columns = ["System", "Library modules today", "Action", "Note"] if game == "2070" else ["System", "Action", "Note"]
    return ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]


def _review_row(game: str, name: str) -> str:
    return f"| `{name}` |" + (" |" * (3 if game == "2070" else 2))


def _review_names(text: str) -> set[str]:
    start, stop = text.find(REVIEW_BEGIN), text.find(REVIEW_END)
    if start < 0 or stop < start:
        raise patterndata.CPatternError("the document has no review table (its begin and end marks)")
    names = set()
    for line in text[start:stop].splitlines()[3:]:
        if line.startswith("|"):
            names.add(line.split("|")[1].strip().strip("`"))
    return names


def render_document(gap_map: SGapMap) -> str:
    """A new document: the reading guide, the generated section and an empty review table."""
    game, against = gap_map.game, gap_map.against
    review = "\n".join(_review_head(game) + [_review_row(game, row.system.name) for row in gap_map.rows])
    lines = [
        f"# Gap map: {game} against {against}",
        "",
        f"Each system of {game}'s reference sheet held against the systems of {against} and of the other games, with the "
        "planned library core it would feed. The sections marked generated are written by `scripts/gapmap.py` and are never "
        "edited by hand; the review table below them is the reviewers' (it keeps its cells when the map is made again).",
        "",
        "## How to read the map",
        "",
        "- **Class:** the games' systems are matched by shared templates, tags and Lua classes, by the system's name and "
        f"area, and by the relations written in `gamedata/gaps/gapmapcores.py`. `{against} has it` is any match above nothing; "
        "`a sibling has it` is no match in the compared game and one in another game; `only "
        f"{game}` is no match at all.",
        f"- **Match level:** shared items (at least {gapmap.MIN_SHARED} shared templates, tags and Lua classes), stated "
        "(a relation of the hand-kept table), by name (the same system name or the same area, with no more evidence). "
        "The number three is our own choice, not the data's, and two games name the same thing differently, so a system "
        "of 2070 or 2205 often shares fewer items than the games share ideas. The score is the shared items' weight "
        "over the lighter system's, a rarer item weighing more; it ranks the candidates and proves nothing.",
        "- **Sheet says:** what the system's own file says of 117 (kept, reshaped, dropped); `differs` marks a match "
        "that contradicts a one-sided verdict, to be looked at first.",
        "- **Feeds core:** the planned library core the system would feed, from a hand-kept table: the scope of the "
        "account, how supply reaches a consumer, how a transfer works, and what the core must generalise so that it "
        "stays game-agnostic. A candidate is one no design names yet.",
        f"- **Action** (reviewers): {_ACTIONS[game]}.",
        "",
        "## The map",
        "",
        render_section(gap_map),
        "",
        "## Review",
        "",
        REVIEW_BEGIN,
        review,
        REVIEW_END,
        "",
    ]
    return "\n".join(lines)


def merge_document(existing: str, gap_map: SGapMap) -> str:
    """``existing`` with the generated section made again and a row added for each system the review table lacks."""
    start, stop = existing.find(BEGIN), existing.find(END)
    if start < 0 or stop < start:
        raise patterndata.CPatternError("the document has no generated section (its begin and end marks)")
    text = existing[:start] + render_section(gap_map) + existing[stop + len(END) :]
    known = _review_names(text)
    missing = [_review_row(gap_map.game, row.system.name) for row in gap_map.rows if row.system.name not in known]
    if not missing:
        return text
    cut = text.find(REVIEW_END)
    return text[:cut] + "\n".join(missing) + "\n" + text[cut:]


def _match_json(match: SMatch | None) -> dict | None:
    if match is None:
        return None
    return {
        "game": match.game,
        "system": match.system,
        "level": match.level.value,
        "score": match.score,
        "templates": list(match.templates),
        "tags": list(match.tags),
        "lua_classes": list(match.lua_classes),
        "is_same_name": match.is_same_name,
        "is_same_area": match.is_same_area,
        "note": match.note,
    }


def _row_json(row: SGapRow) -> dict:
    system = row.system
    return {
        "system": system.name,
        "area": system.area,
        "summary": system.summary,
        "template_count": len(system.templates),
        "tag_count": len(system.tags),
        "lua_class_count": len(system.lua_classes),
        "class": row.gap_class.value,
        "against": _match_json(row.against),
        "siblings": [_match_json(match) for match in row.siblings],
        "sheet": {"words": list(row.sheet_words), "fact": row.sheet_fact, "check": row.sheet_check},
        "cores": [
            {
                "core": feed.core,
                "scope": feed.scope,
                "supply": feed.supply,
                "transfers": feed.transfers,
                "generalise": feed.generalise,
                "is_candidate": feed.is_candidate,
            }
            for feed in row.cores
        ],
    }


def render_json(gap_map: SGapMap) -> str:
    """The whole map as JSON text (LF, one trailing newline)."""
    data = {
        "game": gap_map.game,
        "against": gap_map.against,
        "thresholds": {"min_shared": gapmap.MIN_SHARED},
        "counts": {gap_class.value: count for gap_class, count in gapmap.class_counts(gap_map).items()},
        "levels": {level.value: count for level, count in gapmap.level_counts(gap_map).items()},
        "systems": [_row_json(row) for row in gap_map.rows],
    }
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"
