"""What a mod lint finds: `SFinding` (one rule hit) and `SLintResult` (all of them, and whether the mod passes)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field


@dataclass(frozen=True)
class SFinding:
    code: str
    where: str  # a path inside the mod, with ``:line`` for an operation
    message: str
    is_unverified: bool = False  # the reference read it in the code but never saw it in the game
    level: str = "warning"  # "info": harmless by the reading of the loader, listed for completeness; "error"
    replaces: tuple[tuple[str, str], ...] = ()  # (code, text) of findings at the same place this one stands for

    def line(self) -> str:
        note = " (not verified in game)" if self.is_unverified else ""
        tag = f"{self.level} " if self.level in ("info", "error") else ""
        return f"{tag}{self.code} {self.where}: {self.message}{note}"


@dataclass
class SLintResult:
    files: int = 0  # ModOps documents read
    op_count: int = 0
    findings: list[SFinding] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)  # checks that could not run

    @property
    def ok(self) -> bool:
        return all(finding.level == "info" for finding in self.findings)

    def lines(self, per_code: int = 5) -> list[str]:
        """A summary: the count per rule, then the first ``per_code`` findings of each."""
        out = [f"{self.files} ModOps files, {self.op_count} operations: {len(self.findings)} finding(s)", *self.notes]
        counts = Counter(finding.code for finding in self.findings)
        for code, count in sorted(counts.items()):
            shown = [finding for finding in self.findings if finding.code == code][:per_code]
            out += [f"  {finding.line()}" for finding in shown]
            if count > per_code:
                out.append(f"  {code}: ... and {count - per_code} more")
        return out
