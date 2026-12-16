"""The account file comparison on synthetic FileDB documents (never real account files): protected parts unchanged or
changed, shared parts free to differ, a new branch GUID, an old one, a missing node, a file that does not read, and the
command's exit codes."""

from __future__ import annotations

import argparse
import struct
from pathlib import Path

import pytest

from annotoolbox.formats import filedb
from annotoolbox.formats.filedb import SAttrib, STag
from annotoolbox.saveedit import accountdiff, commands

RANGE = (520_000_000, 520_999_999)


def u32s(*values: int) -> bytes:
    return struct.pack(f"<{len(values)}I", *values)


def account(
    unlock: int = 100,
    achievements: bytes = b"\1\0\0\0",
    volume: int = 5,
    extra: tuple = (),
    counters: int = 7,
    watched: tuple = (),
) -> bytes:
    """A small account file: the five protected parts and the shared ones, as the real file lays them out."""
    manager = STag("AccountManager", [
        STag("AccountSettings", [SAttrib("DLCPopupShown", bytes([volume]) * 4)]),
        STag("AssetWatcher", [SAttrib("ALV_D1", u32s(0, *watched))]),
        STag("AccountScenarioData", [SAttrib("CompleteSavegames", u32s(1))]),
        STag("AccountStats", [SAttrib("Counter", u32s(counters))]),
    ])  # fmt: skip
    game = STag("GameManager", [
        STag("FirstPartyUnlockManager", [STag("LockState", [SAttrib("#32768", u32s(unlock, *extra))])]),
        manager,
        STag("HallOfFameManager", [SAttrib("AllGuids", u32s(9))]),
        STag("PlaytimeManager", [SAttrib("LoginCount", u32s(3))]),
        STag("Achievements", [SAttrib("OfflineEarnedGuids", achievements)]),
    ])  # fmt: skip
    return filedb.write(STag("", [game]))


def states(report):
    return {node.part.name: node.is_changed for node in report.nodes}


def test_identical_files_are_unchanged():
    result = accountdiff.compare(account(), account())
    assert not any(states(result).values())
    assert accountdiff.exit_code(result) == 0
    assert accountdiff.format_report(result)[-1] == "RESULT: protected parts unchanged"


def test_a_changed_unlock_is_reported_with_its_values():
    result = accountdiff.compare(account(), account(unlock=101))
    assert states(result)["unlocks"] and not states(result)["achievements"]
    (path, was, now) = result.nodes[0].changed[0]
    assert (was, now) == (u32s(100), u32s(101))
    assert accountdiff.exit_code(result) == 1
    assert any(line.startswith("CHANGED    unlocks") for line in accountdiff.format_report(result))


def test_every_protected_part_is_checked():
    assert states(accountdiff.compare(account(), account(achievements=b"\2\0\0\0")))["achievements"]
    assert states(accountdiff.compare(account(), account(counters=8)))["counters"]


def test_an_added_entry_in_a_protected_part_is_changed():
    result = accountdiff.compare(account(), account(extra=(5,)))
    assert states(result)["unlocks"]


def test_shared_parts_may_differ():
    result = accountdiff.compare(account(), account(volume=9))
    assert not any(states(result).values())
    assert accountdiff.exit_code(result) == 0


def test_a_new_branch_guid_fails_and_an_old_one_does_not():
    guid = 520_000_123
    with_guid = account(extra=(guid,))
    new = accountdiff.compare(account(), with_guid, RANGE)
    assert [hit.guid for hit in new.new_guids] == [guid]
    assert accountdiff.exit_code(new) == 1
    old = accountdiff.compare(with_guid, with_guid, RANGE)
    assert [hit.guid for hit in old.old_guids] == [guid] and not old.new_guids
    assert accountdiff.exit_code(old) == 0


def test_range_guids_in_the_asset_watcher_are_counted_on_their_own_line_and_never_fail():
    result = accountdiff.compare(account(), account(watched=(520_000_001, 520_000_002, 5)), RANGE)
    assert result.watcher_guids == 2 and not result.new_guids and not result.old_guids
    assert accountdiff.exit_code(result) == 0
    line = next(line for line in accountdiff.format_report(result) if line.startswith("asset watcher GUIDs: 2"))
    assert "cleared when the save of the next plain start writes it" in line  # the module's comment says the same


def test_the_watcher_exception_does_not_cover_the_unlock_states():
    result = accountdiff.compare(account(), account(extra=(520_000_001,), watched=(520_000_002,)), RANGE)
    assert result.watcher_guids == 1 and len(result.new_guids) == 1
    assert accountdiff.exit_code(result) == 1


def test_the_block_bounds():
    inside = [*RANGE]
    outside = [RANGE[0] - 1, RANGE[1] + 1]
    root = filedb.read(account(extra=tuple(inside + outside)))
    assert sorted(hit.guid for hit in accountdiff.guids_in_range(root, *RANGE)) == sorted(inside)


def test_a_node_missing_from_the_file_after_is_a_change():
    gone = filedb.write(STag("", [STag("GameManager", [STag("PlaytimeManager", [])])]))
    result = accountdiff.compare(account(), gone)
    assert all(states(result).values())
    assert any("only in the file before" in line for line in accountdiff.format_report(result))


def test_a_node_missing_from_both_is_unchanged():
    bare = filedb.write(STag("", [STag("GameManager", [])]))
    result = accountdiff.compare(bare, bare)
    assert not any(states(result).values())
    assert any("absent in both" in line for line in accountdiff.format_report(result))


def test_a_file_that_is_no_filedb_raises():
    with pytest.raises(filedb.CFileDBError):
        accountdiff.compare(b"not a document", account())


def _args(before: Path, after: Path, guid_range: str | None = None) -> argparse.Namespace:
    return argparse.Namespace(before=before, after=after, limit=10, guid_range=guid_range)


def test_the_command_exit_codes(tmp_path, capsys):
    before, same, changed = (tmp_path / name for name in ("before.a8s", "same.a8s", "changed.a8s"))
    before.write_bytes(account())
    same.write_bytes(account(volume=2))
    changed.write_bytes(account(unlock=1))
    assert commands.cmd_account_diff(_args(before, same)) == 0
    assert commands.cmd_account_diff(_args(before, changed)) == 1
    assert "CHANGED    unlocks" in capsys.readouterr().out
    with_guid = tmp_path / "guid.a8s"
    with_guid.write_bytes(account(extra=(520_000_005,)))
    assert commands.cmd_account_diff(_args(before, with_guid, "520,000,000-520,999,999")) == 1
    assert commands.cmd_account_diff(_args(before, with_guid, "x-y")) == 2
    assert commands.cmd_account_diff(_args(before, tmp_path / "missing.a8s")) == 2
    (tmp_path / "bad.a8s").write_bytes(b"xx")
    assert commands.cmd_account_diff(_args(before, tmp_path / "bad.a8s")) == 2
