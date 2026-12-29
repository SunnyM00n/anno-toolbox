"""The release check for a mod's author: a build against the build that went out last (docs/tool-suite.md, "Release").

``snapshot(build)`` reads the keys other things hold on to: the assets the mod adds (GUID, template, name; a save, a
dependent mod and a player's profile name them) and the targets its operations patch (a ``ModOp``'s ``GUID`` and
``Path``). ``write_snapshot`` keeps one beside the project when a release goes out. ``compare(released, current)``
names what a release must not do: change or remove a GUID, change a template, rename an asset, drop a target; new
keys are free. ``check`` adds the mod lint and the GUID band rule, so one list says whether a build may go out.
Stdlib; no Qt.
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from ...infra.buildcache import write_atomic
from ...mod import modlint, modlintscope
from ...mod.guidrange import SBandTable

FORMAT = 1
FILE = "released.json"  # beside project.json
ERROR = "error"


class CReleaseError(ValueError):
    """A released snapshot that cannot be read."""


@dataclass
class SSnapshot:
    assets: dict[int, tuple[str, str]] = field(default_factory=dict)  # GUID -> (template, name)
    targets: list[str] = field(default_factory=list)  # "GUID|Path" of every patching ``ModOp``, sorted, one each

    def to_json(self) -> dict:
        return {
            "format": FORMAT,
            "assets": {str(guid): list(pair) for guid, pair in sorted(self.assets.items())},
            "targets": self.targets,
        }


def _read_file(data: bytes, snap: SSnapshot) -> None:
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return
    for part in modlintscope.added(data):
        for asset in ET.fromstring(part).iter("Asset"):
            text = (asset.findtext("Values/Standard/GUID") or "").strip()
            if text.isdigit():
                name = (asset.findtext("Values/Standard/Name") or "").strip()
                snap.assets.setdefault(int(text), ((asset.findtext("Template") or "").strip(), name))
    for operation in root.iter("ModOp"):
        guid = operation.get("GUID")
        if guid is not None and operation.get("Skip") is None:
            snap.targets.append(f"{guid}|{operation.get('Path') or ''}")


def snapshot(build: Path) -> SSnapshot:
    """The keys of a built mod folder (nested mods included)."""
    snap = SSnapshot()
    for path in sorted(build.rglob("*.xml")):
        try:
            _read_file(path.read_bytes(), snap)
        except OSError as error:
            raise CReleaseError(f"{path} is not readable: {error}") from error
    snap.targets = sorted(set(snap.targets))
    return snap


def write_snapshot(project_folder: Path, snap: SSnapshot) -> Path:
    path = project_folder / FILE
    write_atomic(
        path, (json.dumps(snap.to_json(), indent=1) + "\n").encode("utf-8")
    )  # a killed write must not block the next check
    return path


def read_snapshot(project_folder: Path) -> SSnapshot | None:
    """The snapshot of the last release, or None before the first one; ``CReleaseError`` for a file that is not one."""
    path = project_folder / FILE
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["format"] != FORMAT:
            raise CReleaseError(f"{path} is format {data['format']}, this version reads {FORMAT}")
        assets = {int(guid): (str(row[0]), str(row[1])) for guid, row in data["assets"].items()}
        return SSnapshot(assets, [str(target) for target in data["targets"]])
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
        if isinstance(error, CReleaseError):
            raise
        raise CReleaseError(f"{path} is not a release snapshot: {error!r}") from error


def compare(released: SSnapshot, current: SSnapshot) -> list[modlint.SFinding]:
    """What the current build breaks of the released one: R01 a GUID gone (or moved to a new one under the same name),
    R02 a template changed, R03 a name changed, R04 a patched target gone."""
    out: list[modlint.SFinding] = []
    by_name = {name: guid for guid, (_, name) in current.assets.items() if name}
    for guid, (template, name) in sorted(released.assets.items()):
        now = current.assets.get(guid)
        if now is None:
            moved = by_name.get(name)
            hint = f"; the asset {name!r} now has GUID {moved}" if moved is not None else ""
            out.append(
                modlint.SFinding("R01", str(guid), f"the released GUID {guid} ({name}) is gone{hint}", level=ERROR)
            )
            continue
        if now[0] != template:
            out.append(
                modlint.SFinding("R02", str(guid), f"{guid} ({name}) was a {template}, now a {now[0]}", level=ERROR)
            )
        if now[1] != name:
            out.append(modlint.SFinding("R03", str(guid), f"{guid} was named {name!r}, now {now[1]!r}", level=ERROR))
    gone = sorted(set(released.targets) - set(current.targets))
    out += [
        modlint.SFinding("R04", target, f"the released operation on {target} is gone", level=ERROR) for target in gone
    ]
    return out


@dataclass
class SReleaseReport:
    findings: list[modlint.SFinding] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def is_ok(self) -> bool:
        """Whether the build may go out: no finding of level error (lint warnings are shown, not blocking)."""
        return not any(finding.level == ERROR for finding in self.findings)


def check(
    build: Path,
    project_folder: Path,
    folders: list[Path] | None = None,
    guid_bands: Sequence[SBandTable] = (),
) -> SReleaseReport:
    """The release check of ``build``: against the project's last release (none yet: only the lint) and the mod lint
    with the project's GUID band table."""
    report = SReleaseReport()
    released = read_snapshot(project_folder)
    if released is None:
        report.notes.append("no release recorded yet: nothing to compare with")
    else:
        report.findings += compare(released, snapshot(build))
    lint = modlint.lint_mod(build, folders=folders, guid_bands=guid_bands)
    report.findings += lint.findings
    report.notes += lint.notes
    return report
