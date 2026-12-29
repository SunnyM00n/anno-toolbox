"""Static analysis of C and C++ code with Visual Studio's tools: reading MSVC ``/analyze`` and clang-tidy output, and the
baseline of known warnings that only NEW ones fail against.

Used by ``build_native.py --analyze``. Where to start: ``native/d3d12/README.md`` ("Static analysis"); a warning's key is
its tool, file name, check and message without the line, so a moved line or a moved folder is not a new warning.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections import Counter
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from nowindow import NO_WINDOW

# the five style checks that made 3,300 of 3,700 first-run warnings (Annex K "use memcpy_s", swappable parameters,
# unchecked printf results, assignments in conditions, widening of a product, struct padding) are left out
TIDY_CHECKS = (
    "-*,clang-analyzer-*,bugprone-*,cert-*,"
    "-clang-analyzer-security.insecureAPI.DeprecatedOrUnsafeBufferHandling,-bugprone-easily-swappable-parameters,"
    "-cert-err33-c,-bugprone-assignment-in-if-condition,-bugprone-implicit-widening-of-multiplication-result,"
    "-clang-analyzer-optin.performance.Padding"
)
MSVC_LINE = re.compile(
    r"^(?P<file>.+?)\((?P<line>\d+)(?:,\d+)?\)\s*:\s*(?P<kind>warning|error)\s+(?P<check>C\d+)\s*:\s*(?P<text>.*)$"
)
TIDY_LINE = re.compile(
    r"^(?P<file>(?:[A-Za-z]:)?[^:\r\n]+):(?P<line>\d+):\d+: (?P<kind>warning|error): (?P<text>.*) \[(?P<check>[\w.,\-]+)\]$"
)
POSITION = re.compile(r"\b(line|column)s?:? '?\d+(?:, \d+)*'?|'[A-Za-z]:\\[^']*'", re.IGNORECASE)


@dataclass(frozen=True)
class SWarning:
    """One warning: ``file`` is as the tool printed it (made absolute by the reader), ``kind`` warning or error."""

    tool: str
    file: str
    line: int
    check: str
    message: str
    kind: str = "warning"

    @property
    def key(self) -> tuple[str, str, str, str]:
        """What the baseline counts: no line, no folder, no position inside a message."""
        name = self.file.replace("\\", "/").rsplit("/", 1)[-1]
        return (self.tool, name, self.check, POSITION.sub("<where>", self.message))


def parse(tool: str, text: str, base: Path, keep: Callable[[Path], bool]) -> list[SWarning]:
    """The warnings of a tool's output (``tool`` is ``msvc`` or ``tidy``) in files ``keep`` accepts, once each."""
    pattern = MSVC_LINE if tool == "msvc" else TIDY_LINE
    seen: set[tuple[str, int, str, str]] = set()
    found: list[SWarning] = []
    for raw in text.splitlines():
        hit = pattern.match(raw.strip())
        if not hit:
            continue
        path = Path(hit["file"].replace("\\", "/"))  # MSVC prints Windows paths, also when read on Linux
        path = (path if path.is_absolute() else base / path).resolve()
        if not keep(path):
            continue
        item = SWarning(tool, str(path), int(hit["line"]), hit["check"], hit["text"].strip(), hit["kind"])
        if (item.file, item.line, item.check, item.message) not in seen:
            seen.add((item.file, item.line, item.check, item.message))
            found.append(item)
    return found


def count_keys(warnings: Iterable[SWarning]) -> Counter:
    return Counter(w.key for w in warnings)


VERDICTS = ("fp", "harmless", "defect", "untriaged")
Key = tuple[str, str, str, str]


@dataclass
class SEntry:
    """What the baseline says of one key: how many, and the verdict of the reading with its note and date."""

    count: int
    verdict: str = "untriaged"
    note: str = ""
    read: str = ""


@dataclass
class SBaseline:
    """The known warnings: entries by key, the class verdicts (``classes``) that cover keys with none of their own."""

    entries: dict[Key, SEntry] = field(default_factory=dict)
    classes: list[dict[str, str]] = field(default_factory=list)
    note: str = ""
    tools: dict[str, str] = field(default_factory=dict)

    def counts(self) -> Counter:
        return Counter({key: entry.count for key, entry in self.entries.items()})

    def verdict(self, key: Key) -> str:
        """The entry's own verdict, else its class's (``tool`` and ``check`` match, ``contains`` is in the message)."""
        entry = self.entries.get(key)
        if entry and entry.verdict != "untriaged":
            return entry.verdict
        for row in self.classes:
            same = row.get("tool", key[0]) == key[0] and row["check"] == key[2]
            if same and row.get("contains", "") in key[3]:
                return row["verdict"]
        return "untriaged"

    def limited(self, tools: list[str], names: set[str] | None) -> SBaseline:
        """The part a partial run compares against: its tools, and (when ``names``) its files by name."""
        keep = {k: e for k, e in self.entries.items() if k[0] in tools and (names is None or k[1] in names)}
        return SBaseline(keep, self.classes, self.note, self.tools)

    def merged(self, found: Counter, today: str) -> SBaseline:
        """From a whole run: verdict and note stay for the keys still there, new keys are untriaged, gone ones drop."""
        entries = {}
        for key, count in found.items():
            old = self.entries.get(key)
            entries[key] = SEntry(count, old.verdict, old.note, old.read) if old else SEntry(count, read=today)
        return SBaseline(entries, self.classes, self.note, self.tools)


def load_baseline(path: Path) -> SBaseline:
    """The baseline; no file is an empty one. Both forms are read: a row ``[tool, file, check, message, count]``
    (untriaged) and an object with ``verdict``, ``note`` and ``read``."""
    if not path.is_file():
        return SBaseline()
    data = json.loads(path.read_text(encoding="utf-8"))
    entries: dict[Key, SEntry] = {}
    for row in data["entries"]:
        if isinstance(row, list):
            *key, count = row
            entries[tuple(key)] = SEntry(count)
            continue
        entry = SEntry(row["count"], row.get("verdict", "untriaged"), row.get("note", ""), row.get("read", ""))
        if entry.verdict not in VERDICTS:
            raise ValueError(f"{path}: verdict {entry.verdict!r} of {row['file']} {row['check']} is none of {VERDICTS}")
        entries[(row["tool"], row["file"], row["check"], row["message"])] = entry
    return SBaseline(entries, data.get("classes", []), data.get("note", ""), data.get("tools", {}))


def write_baseline(path: Path, baseline: SBaseline) -> None:
    """The baseline as JSON, one entry a line so a diff shows what changed."""
    rows = []
    for key, e in sorted(baseline.entries.items()):
        row = dict(
            zip(("tool", "file", "check", "message"), key, strict=True), count=e.count, verdict=e.verdict, note=e.note
        )
        row["read"] = e.read
        rows.append(json.dumps(row, ensure_ascii=False))
    classes = [json.dumps(c, ensure_ascii=False) for c in baseline.classes]
    head = json.dumps({"note": baseline.note, "tools": baseline.tools}, ensure_ascii=False)[:-1]
    text = head + ', "classes": [\n' + ",\n".join(classes) + '\n], "entries": [\n' + ",\n".join(rows) + "\n]}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def new_against(warnings: list[SWarning], baseline: Counter) -> list[SWarning]:
    """The warnings beyond the baseline's count of their key (the last ones of a key, in file order)."""
    left = Counter(baseline)
    fresh: list[SWarning] = []
    for item in warnings:
        if left[item.key] > 0:
            left[item.key] -= 1
        else:
            fresh.append(item)
    return fresh


def untriaged_keys(warnings: list[SWarning], baseline: SBaseline) -> set[Key]:
    """The keys of the warnings that are in the baseline but have no verdict of their own or their class's."""
    return {w.key for w in warnings if w.key in baseline.entries and baseline.verdict(w.key) == "untriaged"}


def summary(warnings: list[SWarning], baseline: SBaseline, fresh: list[SWarning], base: Path, whole_run: bool) -> str:
    """The report text: counts per tool and check, verdicts, the new warnings, and (whole runs) the fixed ones."""
    counts = baseline.counts()
    lines = []
    for tool in sorted({w.tool for w in warnings} | {key[0] for key in counts}):
        mine = [w for w in warnings if w.tool == tool]
        lines.append(f"{tool}: {len(mine)} warnings, {sum(1 for w in fresh if w.tool == tool)} new")
        for check, count in Counter(w.check for w in mine).most_common(8):
            lines.append(f"    {check}: {count}")
    if whole_run:
        lines.append(f"fixed since the baseline: {sum((counts - count_keys(warnings)).values())}")
    seen = Counter(baseline.verdict(w.key) for w in warnings if w.key in baseline.entries)
    lines.append("verdicts: " + ", ".join(f"{v} {seen[v]}" for v in VERDICTS))
    lines.append(f"DEFECT (known, to fix): {seen['defect']}")
    for key in sorted(
        k for k in {w.key for w in warnings} if baseline.verdict(k) == "defect" and k in baseline.entries
    ):
        lines.append(f"  {key[1]}: {key[0]} {key[2]}: {key[3]}")
    open_keys = sorted(untriaged_keys(warnings, baseline))
    lines.append(f"UNTRIAGED (read it, then give it a verdict): {len(open_keys)} keys")
    for key in open_keys[:30]:
        lines.append(f"  {key[1]}: {key[0]} {key[2]}: {key[3]}")
    lines.append(f"NEW against the baseline: {len(fresh)}")
    for item in fresh:
        shown = _shown(item.file, base)
        lines.append(f"  {shown}:{item.line}: {item.tool} {item.check}: {item.message}")
    return "\n".join(lines) + "\n"


def fails(warnings: list[SWarning], baseline: SBaseline, fresh: list[SWarning]) -> bool:
    """A run fails for a new warning and for a known one nobody has judged."""
    return bool(fresh) or bool(untriaged_keys(warnings, baseline))


def _shown(file: str, base: Path) -> str:
    try:
        return Path(file).relative_to(base.resolve()).as_posix()
    except ValueError:
        return file


def failure_lines(text: str, count: int = 15) -> str:
    """The first lines of a compile output that say what failed (errors, else the tail)."""
    lines = text.strip().splitlines()
    errors = [line for line in lines if " error " in line or "Error:" in line or "FAILED" in line]
    return "\n".join((errors or lines[-count:])[:count])


def find_tidy(env: dict[str, str]) -> str:
    """Visual Studio's clang-tidy (``VCINSTALLDIR`` of the developer environment), else the one on the path."""
    install = env.get("VCINSTALLDIR")
    if install:
        candidate = Path(install) / "Tools" / "Llvm" / "x64" / "bin" / "clang-tidy.exe"
        if candidate.is_file():
            return str(candidate)
    found = shutil.which("clang-tidy")
    if not found:
        raise SystemExit("no clang-tidy: install Visual Studio's 'C++ Clang tools for Windows' component")
    return found


def run_tidy(
    database: Path, files: list[str], env: dict[str, str], cwd: Path, checks: str = TIDY_CHECKS, jobs: int = 8
) -> str:
    """clang-tidy over ``files`` (one process each, ``jobs`` at once) with the compile database in ``database``."""
    tidy = find_tidy(env)

    def one(file: str) -> str:
        command = [tidy, "-p", str(database), f"--checks={checks}", "--quiet", "--use-color=false", file]
        done = subprocess.run(command, env=env, cwd=cwd, capture_output=True, text=True, check=False, **NO_WINDOW)
        return (done.stdout or "") + (done.stderr or "")

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return "\n".join(pool.map(one, files))
