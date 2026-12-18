"""Where a mapped value comes from and how well it is known: provenance and evidence.

Every value a source maps carries an ``SEvidence`` (docs/conventions.md section 4): read from a file, read from the
program, our own, or measured. A measured value names the record it was measured on and never counts as proof.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class EEvidence(Enum):
    """The four grades of evidence, with the letter the docs mark them by."""

    FILE = "F"
    PROGRAM = "E"
    OWN = "I"
    MEASURED = "M"

    @property
    def mark(self) -> str:
        """The doc mark: the letter in brackets."""
        return f"[{self.value}]"


@dataclass(frozen=True)
class SEvidence:
    """The grade of a value; ``record`` names the measured record or the file a value was read from."""

    grade: EEvidence
    record: str = ""

    @property
    def is_proof(self) -> bool:
        """Whether a value of this grade can count as proof: a measured one cannot."""
        return self.grade is not EEvidence.MEASURED


@dataclass(frozen=True)
class SProvenance:
    """Where an element or value was read: the source's key, its file and the node in it."""

    source: str
    file: str = ""
    node: str = ""
