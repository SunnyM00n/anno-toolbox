"""How many cache entries name each blob (docs/build-cache.md, "The blob index"): a small database beside the cache, so
the cleanup that removes the blobs no entry names looks up its few candidates instead of reading every entry.

Start at ``CBlobIndex``. A count is raised before the entry that names the blob is written and lowered after the entry
is removed, so a wrong count is always too high (a blob stays), never too low. Every failed lookup answers "named"; a
failed write is reported to the caller, which then does not write the entry."""

from __future__ import annotations

import sqlite3
from collections import Counter
from collections.abc import Iterable
from contextlib import closing
from pathlib import Path

TIMEOUT_S = 60.0  # [I] a writer waits this long for another process's short transaction
CHUNK = 400  # names per lookup (the database's limit on parameters is far above)
COMPLETE = "complete"


class CBlobIndex:
    """The number of entries that name each blob hash. ``is_complete`` says every entry of the cache is counted: true
    from the start for a cache that held no blobs, else after ``rebuild``."""

    def __init__(self, path: Path):
        self.m_path = path

    def exists(self) -> bool:
        return self.m_path.is_file()

    def _connect(self) -> sqlite3.Connection:
        if not self.exists():  # connecting would make an empty file that ``exists`` then takes for an index
            raise sqlite3.OperationalError("no blob index")
        return sqlite3.connect(self.m_path, timeout=TIMEOUT_S)

    def create(self, is_complete: bool) -> None:
        """Make the database if it is not there; ``is_complete`` is what a new one says of itself."""
        self.m_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.m_path, timeout=TIMEOUT_S)) as connection, connection:
            connection.execute("CREATE TABLE IF NOT EXISTS blobs (sha TEXT PRIMARY KEY, count INTEGER) WITHOUT ROWID")
            connection.execute("CREATE TABLE IF NOT EXISTS meta (name TEXT PRIMARY KEY, value TEXT)")
            connection.execute("INSERT OR IGNORE INTO meta VALUES (?, ?)", (COMPLETE, "1" if is_complete else "0"))

    def is_complete(self) -> bool:
        try:
            with closing(self._connect()) as connection:
                row = connection.execute("SELECT value FROM meta WHERE name = ?", (COMPLETE,)).fetchone()
        except sqlite3.Error:
            return False
        return row is not None and row[0] == "1"

    @staticmethod
    def _add(connection: sqlite3.Connection, shas: Iterable[str], step: int) -> None:
        connection.executemany(
            "INSERT INTO blobs VALUES (?, ?) ON CONFLICT(sha) DO UPDATE SET count = MAX(0, count + ?)",
            [(sha, max(0, step), step) for sha in shas],
        )

    def change(self, added: Iterable[str], removed: Iterable[str]) -> bool:
        """One entry names ``added`` now and no longer names ``removed``; False when that could not be written."""
        try:
            with closing(self._connect()) as connection, connection:
                self._add(connection, set(added), 1)
                self._add(connection, set(removed), -1)
        except sqlite3.Error:
            return False
        return True

    def named(self, shas: list[str]) -> set[str]:
        """The ``shas`` some entry names; all of them when the database cannot be read."""
        found: set[str] = set()
        try:
            with closing(self._connect()) as connection:
                for start in range(0, len(shas), CHUNK):
                    part = shas[start : start + CHUNK]
                    marks = ",".join("?" * len(part))
                    query = f"SELECT sha FROM blobs WHERE count > 0 AND sha IN ({marks})"
                    found.update(row[0] for row in connection.execute(query, part))
        except sqlite3.Error:
            return set(shas)
        return found

    def snapshot(self) -> dict[str, int]:
        with closing(self._connect()) as connection:
            return dict(connection.execute("SELECT sha, count FROM blobs"))

    def rebuild(self, counts: Counter[str], before: dict[str, int]) -> None:
        """Set the counts to ``counts`` (read from every entry, taking long) plus what writers changed meanwhile:
        the counts now less ``before``, the snapshot taken when the read began. Marks the index complete."""
        with closing(self._connect()) as connection, connection:
            now = dict(connection.execute("SELECT sha, count FROM blobs"))
            merged = {
                sha: max(0, counts.get(sha, 0) + now.get(sha, 0) - before.get(sha, 0))
                for sha in counts.keys() | now.keys()
            }
            connection.execute("DELETE FROM blobs")
            connection.executemany("INSERT INTO blobs VALUES (?, ?)", merged.items())
            connection.execute("INSERT OR REPLACE INTO meta VALUES (?, '1')", (COMPLETE,))
