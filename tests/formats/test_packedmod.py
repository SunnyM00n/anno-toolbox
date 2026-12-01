import pytest
from tests.formats.formatfakes import write_packed_mod

from annotoolbox.formats.packedmod import DESCRIPTOR, CPackedMod, CPackError, packed_folders, read_descriptor
from annotoolbox.formats.rda import CRdaError

FOLDER = "data/own/archives"  # write_packed_mod's


@pytest.fixture
def mod(tmp_path):
    loose = {"data/own/ui/scenes/c.json": b"{}"}
    return write_packed_mod(
        tmp_path / "mod", loose, {"data/own/ui/scenes/a": b"scene a", "data/own/ui/scenes/b": b"scene b"}
    )


def test_the_view_finds_loose_and_archived_files(mod):
    view = CPackedMod(mod, FOLDER)
    assert view.is_packed and len(view.archive_docs) == 1
    assert view.archived("data/own/ui/scenes/a") and not view.archived("data/own/ui/scenes/c.json")
    assert view.read("data/own/ui/scenes/a") == b"scene a" and view.size("data/own/ui/scenes/b") == 7
    assert view.exists("data/own/ui/scenes/c.json") and not view.exists("data/own/ui/scenes/d")
    assert view.paths("data/own/ui/scenes/") == [
        "data/own/ui/scenes/a",
        "data/own/ui/scenes/b",
        "data/own/ui/scenes/c.json",
    ]
    assert view.paths("data/own/") == []  # the files of that folder itself
    assert view.size("data/own/ui/scenes/d") is None
    with pytest.raises(FileNotFoundError):
        view.read("data/own/ui/scenes/d")


def test_a_loose_file_wins_and_a_loose_mod_is_its_files(mod):
    (mod / "data/own/ui/scenes/a").write_bytes(b"loose a")
    assert CPackedMod(mod, FOLDER).read("data/own/ui/scenes/a") == b"loose a"
    loose = CPackedMod(mod, None)
    assert not loose.is_packed and loose.archive_docs == [] and not loose.exists("data/own/ui/scenes/b")


def test_the_folders_with_a_descriptor_are_found_without_a_mod_name(tmp_path):
    write_packed_mod(tmp_path, {"data/other/x.cfg": b"x"}, {"data/own/m/a.rdm": b"a"})
    assert packed_folders(tmp_path) == [FOLDER]
    assert packed_folders(tmp_path / "missing") == []
    view = CPackedMod(tmp_path, packed_folders(tmp_path)[0])
    assert [key for key, _archive, _size in view.members()] == ["data/own/m/a.rdm"]


@pytest.mark.parametrize(
    ("text", "message"),
    [("{not json", "unreadable"), ("[1, 2]", "not a descriptor"), ('{"format": 99, "archives": []}', "format 99")],
)
def test_a_damaged_descriptor_raises(tmp_path, text, message):
    (tmp_path / FOLDER).mkdir(parents=True)
    (tmp_path / FOLDER / DESCRIPTOR).write_text(text, encoding="utf-8")
    with pytest.raises(CPackError, match=message):
        read_descriptor(tmp_path, FOLDER)


def test_no_descriptor_is_a_loose_mod_and_a_damaged_archive_raises(mod, tmp_path):
    assert read_descriptor(tmp_path, FOLDER) is None
    (mod / FOLDER / "models-00.rda").write_bytes(b"not an archive")
    with pytest.raises(CRdaError):
        CPackedMod(mod, FOLDER)
    (mod / FOLDER / "models-00.rda").unlink()  # a listed archive that is gone: the pack check names it
    assert not CPackedMod(mod, FOLDER).archived("data/own/ui/scenes/a")
