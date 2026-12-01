"""``moddiff.archivediff.members_of``: a folder's members include those of a packed mod's archives."""

from __future__ import annotations

from tests.formats.formatfakes import write_packed_mod
from tests.sources.sourcesfakes import fake_mod

from annotoolbox.moddiff import archivediff, compare, filechanges
from annotoolbox.moddiff.base import CGameBase
from annotoolbox.modloader.mods import read_mod


def test_a_packed_mods_folder_lists_loose_and_archived_members(tmp_path):
    loose = {"data/own/a.cfg": b"a", "data/own/m/b.rdm": b"loose b"}
    root = write_packed_mod(tmp_path / "mod", loose, {"data/own/m/b.rdm": b"b", "data/own/m/c.rdm": b"c"})
    members = archivediff.members_of(root)
    assert members["data/own/m/c.rdm"].read() == b"c" and members["data/own/m/c.rdm"].size_bytes == 1
    assert members["data/own/m/b.rdm"].read() == b"loose b"  # a loose file wins


def test_a_damaged_descriptor_leaves_the_archived_members_out(tmp_path):
    root = write_packed_mod(tmp_path / "mod", {}, {"data/own/m/c.rdm": b"c"})
    (root / "data/own/archives/archives.json").write_text("[]", encoding="utf-8", newline="\n")
    assert "data/own/m/c.rdm" not in archivediff.members_of(root)


def test_two_packed_mods_differ_by_their_members_not_by_their_archives(tmp_path):
    class NoGame:
        def exists(self, _path):
            return False

    base = CGameBase.__new__(CGameBase)
    base.exists = NoGame().exists
    found = []
    for name, member in (("one", b"c1"), ("two", b"c2")):
        folder = fake_mod(tmp_path / name, "pk", {"data/own/a.cfg": b"a"})
        write_packed_mod(folder, {}, {"data/own/m/c.rdm": member})
        mod, why = read_mod(folder, 8)
        assert mod is not None, why
        found.append(filechanges.mod_files(base, mod, compare_bytes=10))
    assert sorted(change.path for change in found[0]) == ["data/own/a.cfg", "data/own/m/c.rdm"]
    member = next(change for change in found[0] if change.path.endswith("c.rdm"))
    assert member.archive == "models-00.rda" and filechanges.read_source(member.source) == b"c1"
    assert [(change.path, change.archive) for change in compare.diff_files(*found)] == [
        ("data/own/m/c.rdm", "models-00.rda")
    ]
