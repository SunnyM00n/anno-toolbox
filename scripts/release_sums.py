"""The checksum files of a release, written once over the files of every system (the release workflow's publish job).

``SHA256SUMS`` lists every file the release carries, then the packages of the earlier releases. The two other names are
for installed versions that still ask for them; ``docs/start/installer.md`` "What SHA256SUMS lists" says until when.

    python scripts/release_sums.py FOLDER [--earlier-from REPO_URL]
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

import installer_bundle as bundle

SUMS = "SHA256SUMS"
LINUX_SUMS = "SHA256SUMS-linux"  # Toolbox 0.2.2 to 0.4.1 on Linux refuses a release without it: a copy of SUMS
HELPER_SUMS = "live-link-SHA256SUMS"  # Toolbox 0.2.0 to 0.4.1 on Windows reads the helper's hash from it
HELPER = "version.dll"
NAMES = (SUMS, LINUX_SUMS, HELPER_SUMS)


def earlier_texts(repo_url: str, token: str = "", get=bundle.http_get) -> list[str]:
    """The earlier releases' checksum files, of both names (releases up to 0.4.1 list the Linux packages apart), with
    only the package lines whose file is still an asset of a release."""
    texts = []
    for name in (SUMS, LINUX_SUMS):
        found = bundle.earlier_sums(repo_url, name, token, get)
        print(f"earlier releases' {name}: {len(found)} read")
        texts += found
    existing = bundle.release_assets(repo_url, token, get)
    kept = [bundle.keep_existing(text, existing) for text in texts]
    print(f"package lines of files no release carries any more: {_lines(texts) - _lines(kept)} left out")
    return kept


def _lines(texts: list[str]) -> int:
    return sum(1 for text in texts for line in text.splitlines() if line.strip())


def write(folder: Path, earlier: list[str] | None = None) -> list[Path]:
    """The checksum files into ``folder``, which holds exactly the release's files. ``SystemExit`` when it has no link
    helper (a release always carries it) or a hash does not read back."""
    names = sorted(path.name for path in folder.iterdir() if path.is_file() and path.name not in NAMES)
    if HELPER not in names:
        raise SystemExit(f"{folder}: no {HELPER} among the release's files")
    sums = bundle.write_sums_file(folder, SUMS, names, earlier)
    linux = folder / LINUX_SUMS
    shutil.copyfile(sums, linux)
    helper = folder / HELPER_SUMS
    helper.write_text(bundle.sums_text(folder, [HELPER]), encoding="utf-8", newline="\n")
    return [sums, linux, helper]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("folder", type=Path, help="the files the release carries")
    parser.add_argument("--earlier-from", metavar="REPO_URL", help="carry the earlier releases' packages over")
    arguments = parser.parse_args(argv)
    earlier = None
    if arguments.earlier_from:
        earlier = earlier_texts(arguments.earlier_from, os.environ.get("GITHUB_TOKEN", ""))
    for path in write(arguments.folder, earlier):
        print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
