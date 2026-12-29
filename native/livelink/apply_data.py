"""Lay the game build's data pack over this folder, so the helper can find what it patches.

    python apply_data.py livelink-data-<update>-<revision>.zip

The source here holds the names of the game's numbers and an empty target table: built as it is, the helper answers the
handshake and ping only. The pack (a release asset of the same version) holds the numbers of the supported game build;
it is checked against ``data.sha256`` before anything is written, and only the files it is allowed to carry replace the
stubs beside this script.
"""

import hashlib
import sys
import zipfile
from fnmatch import fnmatchcase
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALLOWED = "build117_*.h"  # the tables: the numbers, the rows and the parts of the numbers


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    pack = Path(argv[0])
    pinned = (HERE / "data.sha256").read_text(encoding="utf-8").split()
    got = hashlib.sha256(pack.read_bytes()).hexdigest()
    if got != pinned[0]:
        print(f"{pack.name}: sha256 {got} is not the one data.sha256 pins ({pinned[0]}); nothing written")
        return 1
    with zipfile.ZipFile(pack) as z:
        names = z.namelist()
        stray = [n for n in names if "/" in n or "\\" in n or not fnmatchcase(n, ALLOWED)]
        if stray:
            print(f"{pack.name}: carries files that are no tables: {', '.join(stray)}; nothing written")
            return 1
        for name in names:
            (HERE / name).write_bytes(z.read(name))
    print(f"{len(names)} table file(s) laid over {HERE}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
