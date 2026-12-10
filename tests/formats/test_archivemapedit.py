import struct

import pytest
from tests.formats.formatfakes import archive_map

from annotoolbox.formats import archivemapedit as M
from annotoolbox.formats import filedb, rda
from annotoolbox.sources.anno117 import read_archive_map

VANILLA = archive_map(
    ["maindata/data0.rda", "maindata/data1.rda"],
    {"data/a.xml": (0, 0), "data/b.dds": (1, 0), "shared/c.cfg": (1, 0), "data/gone.dds": (1, 8)},
)


def own_archive(path, members, flags=rda.FLAG_COMPRESSED, deleted=()):
    with rda.CRdaWriter(path) as writer:
        if members:
            writer.add_block(sorted(members.items()), flags)
        writer.add_deleted(deleted)
    return M.SAddedArchive(f"maindata/{path.name}", rda.CRdaArchive(path))


def entries(data):
    files = filedb.read(data).path("ArchiveMap/FileMap").children
    return {
        tag.find("FileName").data.decode("utf-16-le"): (key.data, tag)
        for key, tag in zip(files[::2], files[1::2], strict=True)
    }


def number(tag, name):
    return int.from_bytes(tag.find(name).data, "little")


def test_added_archives_are_listed_and_their_members_take_the_paths_over(tmp_path):
    first = own_archive(tmp_path / "models-00.rda", {"data/own/m.rdm": b"model" * 20, "data/b.dds": b"ours" * 20})
    second = own_archive(tmp_path / "sound-00.rda", {"data/own/s.bnk": b"bank"}, flags=0)
    hide = own_archive(tmp_path / "hide-00.rda", {}, deleted=["shared/c.cfg"])
    out = M.edit_map(VANILLA, [first, second, hide])
    read = read_archive_map(out)
    assert read["data/a.xml"].archive == "data0.rda" and read["data/gone.dds"].deleted
    assert read["data/b.dds"].archive == "models-00.rda" and read["data/own/m.rdm"].archive == "models-00.rda"
    assert read["data/own/s.bnk"].archive == "sound-00.rda" and "shared/c.cfg" not in read
    assert M.archive_names(out) == [
        "maindata/data0.rda",
        "maindata/data1.rda",
        "maindata/models-00.rda",
        "maindata/sound-00.rda",
        "maindata/hide-00.rda",
    ]
    found = entries(out)
    key, packed = found["data/own/m.rdm"]
    member = first.archive.entries["data/own/m.rdm"]
    assert key == M.path_key("data/own/m.rdm") and number(packed, "Flags") == rda.FLAG_COMPRESSED
    assert (number(packed, "Position"), number(packed, "CompressedSize"), number(packed, "UncompressedSize")) == (
        member.offset,
        member.compressed_size,
        100,
    )
    assert found["data/own/s.bnk"][1].find("Flags") is None  # a stored member has no flags
    assert filedb.read(out).path("ArchiveMap/LastArchiveFile").data.decode("utf-16-le").endswith("patterns.rda")


def test_the_games_entries_stay_as_they_are(tmp_path):
    out = M.edit_map(VANILLA, [own_archive(tmp_path / "ui-00.rda", {"data/own/u.dds": b"u"})])
    before, after = entries(VANILLA), entries(out)
    assert all(filedb.dump(before[path][1]) == filedb.dump(after[path][1]) for path in before)
    assert M.edit_map(VANILLA, []) == VANILLA


def test_the_paths_a_map_lists_are_found_by_their_hash():
    assert M.listed_paths(VANILLA, ["data/b.dds", "Data/A.xml", "data/never.dds"]) == ["Data/A.xml", "data/b.dds"]


def test_hidden_paths_leave_the_map():
    out = M.edit_map(VANILLA, [], hidden=["data/b.dds", "data/never.dds"])
    assert sorted(read_archive_map(out)) == ["data/a.xml", "data/gone.dds", "shared/c.cfg"]


def test_the_key_is_the_hash_of_the_lower_case_path():
    assert M.path_key("Data\\A.xml") == M.path_key("data/a.xml")
    # FNV-1a 64 of nothing is its offset basis, of "a" the published value (its UTF-16 unit is the byte)
    assert struct.unpack("<Q", M.path_key(""))[0] == 0xCBF29CE484222325
    assert struct.unpack("<Q", M.path_key("a"))[0] == 0xAF63DC4C8601EC8C


@pytest.mark.parametrize(
    "data", [b"", b"nothing here at all, no map", filedb.write(filedb.STag("", [filedb.STag("x")]))]
)
def test_what_is_no_map_is_refused(data):
    with pytest.raises(M.CArchiveMapEditError):
        M.edit_map(data, [])


def test_an_archive_the_map_cannot_name_is_refused(tmp_path):
    taken = own_archive(tmp_path / "data1.rda", {"data/own/x": b"x"})
    with pytest.raises(M.CArchiveMapEditError, match="already"):
        M.edit_map(VANILLA, [taken])
    encrypted = own_archive(tmp_path / "e-00.rda", {"data/own/x": b"x"}, flags=rda.FLAG_ENCRYPTED)
    with pytest.raises(M.CArchiveMapEditError, match="block flags"):
        M.edit_map(VANILLA, [encrypted])
