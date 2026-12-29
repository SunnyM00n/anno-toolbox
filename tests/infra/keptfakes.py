"""A second window for the store's tests: ``python keptfakes.py <entry> <marker> <seconds>`` fetches one entry in a process
of its own, builds it slowly (a line is added to ``marker`` for each build) and prints what it got. A build holds until
another window waits for it (``<marker>.waiting``) or ``seconds`` pass, so the overlap does not hang on start-up times."""

from __future__ import annotations

import sys
import time
from pathlib import Path

from annotoolbox.infra import keptstore

KIND = keptstore.SKind("t-two-windows", 1, "install", False, "indexes")
KEY = keptstore.SKey("inputs-1", "anno117", "abc", "build-1")
VALUE = {"names": ["a", "b"]}


def main(entry: str, marker: str, seconds: str) -> None:
    waiting = Path(marker + ".waiting")

    def build() -> dict:
        with Path(marker).open("a", encoding="utf-8", newline="\n") as file:
            file.write("built\n")
        deadline = time.monotonic() + float(seconds)
        while not waiting.exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        return VALUE

    def on_wait() -> None:
        waits.append(1)
        waiting.touch()

    waits = []
    got = keptstore.fetch(
        Path(entry),
        KIND,
        KEY,
        build,
        wait=keptstore.SWait(timeout_s=60.0, stale_s=10.0, poll_s=0.05),
        on_wait=on_wait,
    )
    print("waited" if waits else "first", got == VALUE)


if __name__ == "__main__":
    main(*sys.argv[1:4])
