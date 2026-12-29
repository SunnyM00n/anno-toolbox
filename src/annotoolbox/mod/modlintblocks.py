"""``mod lint`` rules T01 and T02: a block the asset's template lacks, and a script no file backs.

T01: the loader may drop a block the asset's template lacks, silently (engine-notes "Templates of ours"; unverified in
game, and 117 ships a few such assets), so it is an ``info`` row: a strict lint does not fail on it. T02: a
``ScriptFileName`` no file backs (a clicked item without it is dead). Start at ``lint_blocks`` and ``lint_scripts``;
``lint_mod`` runs both when given 117's templates and file lookup, over one reading of the mod's ``.xml`` files
(``read_files``).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .modlintfinding import SFinding

SHOWN = 3  # the assets or scripts a file's finding names
SCRIPT = re.compile(r"<ScriptFileName>\s*([^<]+?)\s*</ScriptFileName>")
# Blocks that stay on an asset whose template lacks them, with the reason: keeping a block that the loader then drops is
# harmless, dropping a block it would keep is not, so these stay until the game shows what it does (unverified: whether
# the loader keeps a block the template lacks; ingame-checklist CF-4, CF-5).
KEPT_BLOCKS = {
    ("Tree", "Ornament"): "the decoration menu may need the ornament block of a 2070 tree (CF-4)",
    ("PirateBuildingKontorUnit", "Locked"): "the pirate kontor is locked as in 2070 (CF-5)",
}


@dataclass
class SXmlFile:
    """One ``.xml`` file of a mod: its path in the mod, its text and its parse (None where it does not parse: X01)."""

    relative: str
    text: str
    root: ET.Element | None


def _parse(text: str) -> ET.Element | None:
    try:
        return ET.fromstring(text)
    except ET.ParseError:
        return None


def _blocks_of(root: ET.Element | None) -> dict[str, set[str]]:
    if root is None:
        return {}
    return {
        template.findtext("Name") or "": {block.tag for block in properties}
        for template in root.iter("Template")
        if (properties := template.find("Properties")) is not None
    }


def template_blocks(text: str) -> dict[str, set[str]]:
    """Template name -> the property blocks its defaults name, over a ``templates.xml`` or a ModOps file that adds
    templates (a ``Template`` with ``Name`` and ``Properties`` children; the ``Template`` text of an asset is no such)."""
    return _blocks_of(_parse(text))


def read_files(mod: Path) -> list[SXmlFile]:
    """Every ``.xml`` below ``mod``, each read and parsed once."""
    out = []
    for path in sorted(mod.rglob("*.xml")):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        out.append(SXmlFile(path.relative_to(mod).as_posix(), text, _parse(text)))
    return out


def lint_blocks(mod: Path, templates_text: str, files: list[SXmlFile] | None = None) -> list[SFinding]:
    """T01 (an ``info`` row) per file of ``mod`` with assets that carry a block their template does not have, with the
    count of such blocks in that file; ``templates_text`` is 117's ``templates.xml``. An asset of a template nobody
    knows is left alone, and so is a block of ``KEPT_BLOCKS``."""
    files = read_files(mod) if files is None else files
    known = template_blocks(templates_text)
    for found in files:
        for name, blocks in _blocks_of(found.root).items():
            known[name] = known.get(name, set()) | blocks  # a template the mod adds counts
    out = []
    for found in files:
        if found.root is None:
            continue  # X01 reports it
        lost = []
        for asset in found.root.iter("Asset"):
            template, values = asset.findtext("Template") or "", asset.find("Values")
            if values is None or template not in known:
                continue
            lost += [
                (asset.findtext("Values/Standard/GUID") or "?", template, block.tag)
                for block in values
                if block.tag not in known[template] and (template, block.tag) not in KEPT_BLOCKS
            ]
        if lost:
            shown = "; ".join(f"{guid} ({template}: {tag})" for guid, template, tag in lost[:SHOWN])
            more = f" and {len(lost) - SHOWN} more" if len(lost) > SHOWN else ""
            out.append(
                SFinding(
                    "T01",
                    found.relative,
                    f"{len(lost)} property block(s) that the asset's template does not have, which the loader may "
                    f"drop: {shown}{more}; write the asset on a template that has the block",
                    is_unverified=True,
                    level="info",
                )
            )
    return out


def lint_scripts(mod: Path, has_base: Callable[[str], bool], files: list[SXmlFile] | None = None) -> list[SFinding]:
    """T02 per file of ``mod`` that names a ``ScriptFileName`` which is neither a file of the mod nor one of 117
    (``has_base``; for a merged mod ``cli.modarchives.packed_lookup`` adds the members of its archives)."""
    out = []
    for found in read_files(mod) if files is None else files:
        missing = sorted(
            {
                name
                for name in SCRIPT.findall(found.text)
                if not (mod / name).is_file() and not has_base(name.replace("\\", "/"))
            }
        )
        if missing:
            more = f" and {len(missing) - SHOWN} more" if len(missing) > SHOWN else ""
            out.append(
                SFinding(
                    "T02",
                    found.relative,
                    f"{len(missing)} script(s) that neither the mod nor 117 has a file for: "
                    f"{', '.join(missing[:SHOWN])}{more}; the action that runs it does nothing",
                )
            )
    return out
