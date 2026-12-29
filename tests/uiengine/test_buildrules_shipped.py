"""The strict build rules over every Phoenix file the installed Anno 117 ships and loads: none may be refused or fatal."""

import os
from pathlib import Path

import pytest

from annotoolbox.formats import phoenixedit
from annotoolbox.sources import gametree
from annotoolbox.uiengine import buildrules, operators, uifiles

pytestmark = [
    pytest.mark.skipif(not os.environ.get("ANNO117_DIR"), reason="needs the installed Anno 117 (ANNO117_DIR)"),
    pytest.mark.slow,
]


def test_no_shipped_file_is_refused_or_fatal_and_no_operator_range_measured_is_broken(tmp_path):
    files = uifiles.CUiFiles(gametree.open_game("anno117", Path(os.environ["ANNO117_DIR"]), tmp_path), tmp_path)
    bad = []
    for entry in files.m_entries.values():
        root = files.root(entry.key)
        if root is not None:  # the editor keeps a file's own ValueChange bindings, as the game's file has them
            kept = phoenixedit.count_converter(root, phoenixedit.VALUE_CHANGE)
            rows = buildrules.check_root(entry.key, root, kept_value_changes=kept)
            bad += [row.line() for row in rows if row.is_refusal or row.is_fatal]
    assert bad == []
    assert operators.OPERATORS["a3de9f56"].is_measured  # EventAssign takes 2 to 8 in the shipped files
