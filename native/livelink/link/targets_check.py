"""Every engine target the link's code uses is in a list the link start resolves (livelink_start.c). That start polls
only its own lists, so a target in none of them stays unresolved and ``hlib_target`` answers NULL. build.cmd test."""

import re
import sys
from pathlib import Path

CORE = Path(__file__).resolve().parents[1]
# the framework code the link calls into that uses targets: whole files, or one function of a file that holds more
FRAMEWORK = {
    "framework/luacmd.c": None,
    "framework/uiframe.c": None,
    "framework/engine_participants.c": None,
    "framework/engine_session.c": "hlib_first_session",
}


def code(path: Path) -> str:
    """A C source without its comments."""
    return re.sub(r"/\*.*?\*/|//[^\n]*", " ", path.read_text(encoding="utf-8"), flags=re.S)


def target_ids() -> set[str]:
    """The ids of targets.h's enum (its other T_ names are numbers, not targets)."""
    text = code(CORE / "targets.h")
    # the enum includes its id files (target_ids_N.h); the public tree has them inline
    text = re.sub(r'#include "(target_ids_\d+\.h)"', lambda m: code(CORE / m[1]), text)
    body = re.search(r"(?s)\benum \{(.*?)\bT_COUNT\b", text)
    return set(re.findall(r"\bT_[A-Z0-9_]+\b", body[1])) if body else set()


def function_body(text: str, name: str) -> str:
    found = re.search(rf"(?ms)^[^\n;]*\b{name}\([^;{{]*\{{.*?^\}}", text)
    if not found:
        sys.exit(f"targets_check: {name} was not found")
    return found.group(0)


def used() -> dict[str, str]:
    """Each target the link's code names, with one file that does."""
    sources = {f"link/{p.name}": code(p) for p in sorted((CORE / "link").glob("*.c")) if not p.stem.endswith("_test")}
    for rel, function in FRAMEWORK.items():
        text = code(CORE / rel)
        sources[rel] = function_body(text, function) if function else text
    ids = target_ids()
    return {name: rel for rel, text in sources.items() for name in re.findall(r"\bT_[A-Z0-9_]+\b", text) if name in ids}


def resolved() -> set[str]:
    """The targets of every list ``link_start_tool`` hands to ``hlib_resolve_only``."""
    start = function_body(code(CORE / "link/livelink_start.c"), "link_start_tool")
    lists = dict(re.findall(r"\*?(\w+) = (\w+_targets)\(&\w+\)", start))
    asked = set(re.findall(r"hlib_resolve_only\((\w+),", start))
    sources = [code(p) for folder in ("framework", "link") for p in sorted((CORE / folder).glob("*.c"))]
    found: set[str] = set()
    for variable, function in lists.items():
        if variable not in asked:
            continue
        for text in sources:
            returned = re.search(rf"(?s)\b{function}\(int \*n\) \{{[^}}]*?return (\w+);", text)
            array = returned and re.search(rf"(?s)\b{returned.group(1)}\[\] = \{{(.*?)\}};", text)
            if array:
                found |= set(re.findall(r"\bT_[A-Z0-9_]+\b", array.group(1)))
    return found


def main() -> int:
    uses, have = used(), resolved()
    missing = sorted(set(uses) - have)
    for name in missing:
        print(f"targets_check: {name} (used in {uses[name]}) is in no list the link start resolves")
    if missing or not uses or not have:
        return 1
    print(f"targets_check: all passed ({len(uses)} targets used, {len(have)} resolved)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
