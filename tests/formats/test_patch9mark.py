"""patch9mark: the editor's patch archive is told from the game's own, and a bad file is nobody's."""

import pytest

from annotoolbox.formats import patch9mark, toolid
from annotoolbox.formats.rda import CRdaArchive, write_v20


def test_only_an_archive_with_the_marker_is_the_editors(tmp_path):
    ours, games = tmp_path / "ours.rda", tmp_path / "games.rda"
    ours.write_bytes(write_v20({patch9mark.MARKER: b"island\r\n"}))
    games.write_bytes(write_v20({"data/loca/eng/txt/credits.txt": b"credits"}))
    assert patch9mark.is_ours(ours) and not patch9mark.is_ours(games)


def test_a_missing_or_broken_file_is_not_ours(tmp_path):
    broken = tmp_path / "broken.rda"
    broken.write_bytes(b"not an archive")
    assert not patch9mark.is_ours(tmp_path / "missing.rda") and not patch9mark.is_ours(broken)


@pytest.mark.skipif(toolid.EARLIER_ID == toolid.TOOL_ID, reason="the public edition's files never had an earlier name")
def test_an_archive_marked_before_the_rename_is_still_ours_and_a_build_replaces_the_old_marker(tmp_path):
    earlier = tmp_path / "earlier.rda"
    earlier.write_bytes(write_v20({patch9mark.EARLIER_MARKER: b"island\r\n", "data/other.txt": b"kept"}))
    assert patch9mark.is_ours(earlier) and patch9mark.EARLIER_MARKER != patch9mark.MARKER
    from annotoolbox.islandkit.formats.isd import build

    again = tmp_path / "again.rda"
    again.write_bytes(build.patch_bytes({}, ["data/levels/a.isd"], earlier))
    entries = CRdaArchive(again).entries
    assert patch9mark.MARKER in entries and patch9mark.EARLIER_MARKER not in entries and "data/other.txt" in entries


def test_the_names_written_into_files_come_from_the_one_tool_id():
    from annotoolbox.formats import rdmwrite

    assert toolid.TOOL_ID == "anno-toolbox"
    assert patch9mark.MARKER == f"data/{toolid.TOOL_ID}/islands.txt"
    assert rdmwrite.SRdmMeshData.__dataclass_fields__["export_name"].default == toolid.TOOL_ID
