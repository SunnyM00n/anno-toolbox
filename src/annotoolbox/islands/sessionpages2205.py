"""The normal-map pages of an Anno 2205 island: which ones its files hold. A page is
``_a6mdata/<name>/normalmaps/<level>/<x>_<z>.dds`` at level 0 and ``<x>x<z>`` above; ``page_files`` lists them as
(path, level, page x, page z). Read by the editor's page rewrite after a height edit and by the island view. No Qt."""

from __future__ import annotations

import re
from typing import Any

PAGE = re.compile(r"normalmaps/(\d+)/(\d+)[_x](\d+)\.dds$")


def _listing(files, prefix: str) -> list[str]:
    """The paths below ``prefix`` of any of the file sources the editor and the build hand over."""
    for name in ("list", "under", "iter_paths"):
        method = getattr(files, name, None)
        if method is not None:
            return list(method(prefix))
    raise TypeError(f"{type(files).__name__} cannot list its files")


def page_files(session: Any) -> list[tuple[str, int, int, int]]:
    """The normal-map pages of ``session`` (anything with ``files`` and ``gamedata_dir``) as (path, level, page x,
    page z)."""
    out = []
    for path in _listing(session.files, session.gamedata_dir):
        match = PAGE.search(path)
        if match:
            out.append((path, int(match[1]), int(match[2]), int(match[3])))
    return sorted(out)
