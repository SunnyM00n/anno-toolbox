"""An RDA archive written with threads: the members of the next blocks are read, hashed and compressed while the
current one is written, so a big archive takes the time of its slowest step, not of the sum. The file is the one
``CRdaWriter`` writes (same order, same bytes). Start at ``CRdaThreadedWriter.add_blocks``."""

from __future__ import annotations

import hashlib
import itertools
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

from .rda import FLAG_CONTIGUOUS, encode
from .rdawrite import BLOCK_MEMBERS, CRdaWriter, Member, SStored, check_flags

AHEAD_PER_THREAD = 4  # members read per thread before the writer takes them: a bound on the memory held [I]

type Level = int | Callable[[str], int]
type Prepared = tuple[bytes | SStored, bytes | None, bytes | None]


class CRdaThreadedWriter(CRdaWriter):
    """``CRdaWriter`` whose ``add_blocks`` prepares the members in ``jobs`` threads; ``add_block`` is the serial one."""

    def __init__(self, dest: str | Path, *args, jobs: int = 1, **kwargs) -> None:
        super().__init__(dest, *args, **kwargs)
        self._m_jobs = max(1, jobs)
        self._m_pool: ThreadPoolExecutor | None = None
        self._m_ahead: Iterator[Prepared] | None = None

    def __enter__(self) -> CRdaThreadedWriter:
        return self

    def _prepare(self, source: Member, flags: int, level: int) -> Prepared:
        """One member's bytes, their digest and their stored form (a member that is empty or already stored has no
        digest and no stored form)."""
        data = source if isinstance(source, bytes | SStored) else Path(source).read_bytes()
        if isinstance(data, SStored) or not data:
            return data, None, None
        return data, hashlib.blake2b(data, digest_size=16).digest(), encode(data, flags, level, self.m_version.seed)

    def _ordered(self, items: list[tuple[Member, int, int]]) -> Iterator[Prepared]:
        """``_prepare`` of each ``(source, flags, level)`` in order, a few per thread ahead of the consumer."""
        if self._m_pool is None:
            self._m_pool = ThreadPoolExecutor(self._m_jobs, thread_name_prefix="rda-write")
        pending: deque[Future] = deque()
        todo = iter(items)
        try:
            for _ in range(len(items)):
                for source, flags, level in itertools.islice(todo, AHEAD_PER_THREAD * self._m_jobs - len(pending)):
                    pending.append(self._m_pool.submit(self._prepare, source, flags, level))
                yield pending.popleft().result()
        finally:
            for future in pending:
                future.cancel()

    def _taken_ahead(self) -> Prepared | None:
        return next(self._m_ahead) if self._m_ahead is not None else None

    def add_blocks(self, blocks: Iterable[tuple[Iterable[tuple[str, Member]], int, Level]]) -> None:
        """``add_block`` for each ``(members, flags, level)`` in turn, the members prepared in threads (a resident
        block is written as ``add_block`` does)."""
        plan: list[tuple[list[tuple[str, Member]], int, Level]] = [
            (list(members), flags, level) for members, flags, level in blocks
        ]
        if self._m_jobs <= 1 or any(flags & FLAG_CONTIGUOUS for _members, flags, _level in plan):
            for members, flags, level in plan:
                self.add_block(members, flags, level)
            return
        chunks: list[tuple[list[tuple[str, Member]], int, Level]] = []
        for members, flags, level in plan:
            check_flags(flags)
            chunks += [
                (members[start : start + BLOCK_MEMBERS], flags, level)
                for start in range(0, len(members), BLOCK_MEMBERS)
            ]
        self._m_ahead = self._ordered(
            [
                (source, flags, level(path) if callable(level) else level)
                for chunk, flags, level in chunks
                for path, source in chunk
            ]
        )
        try:
            for chunk, flags, level in chunks:
                self._write_block(chunk, flags, level)
        finally:
            self._m_ahead = None

    def _stop_pool(self) -> None:
        if self._m_pool is not None:
            self._m_pool.shutdown(wait=True, cancel_futures=True)
            self._m_pool = None

    def abort(self) -> None:
        self._stop_pool()
        super().abort()

    def close(self) -> Path:
        self._stop_pool()
        return super().close()
