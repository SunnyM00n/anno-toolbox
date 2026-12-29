"""The island lists and openers the files check and the template donors share (``islandkit/islandfiles``) follow each game's
record in ``othergames.installs``, and the viewer table resolves its classes."""

from tests.fakes import FakeListedTree

from annotoolbox.islandkit import islandfiles, islandopen


def test_the_island_lists_follow_the_games_records():
    paths = {
        "data/base/provinces/roman/islands/pool/a/a.a7m": b"",
        "data/base/ui/something.a7m": b"",  # an .a7m that is no island: 117 keeps others in data/
        "data/levels/islands/normal/n_a.isd": b"",
        "data/levels/islands/normal/n_a.isc": b"",
        "data/levels/other/x.isd": b"",
    }
    tree = FakeListedTree(paths)
    assert islandfiles.island_paths("anno117", tree) == ["data/base/provinces/roman/islands/pool/a/a.a7m"]
    assert islandfiles.island_paths("anno2070", tree) == ["data/levels/islands/normal/n_a.isd"]
    assert islandfiles.island_paths("anno1701", tree) == ["data/levels/islands/normal/n_a.isd"]


def test_the_viewer_table_names_a_class_for_every_editor_kind_of_the_other_games():
    from annotoolbox.othergames import installs

    kinds = {g.editor for g in installs.GAMES.values()} - {"117", "2070"}
    assert kinds == set(islandopen.VIEWER_CLASSES)
    assert {islandopen.viewer_class(k).__name__ for k in kinds} == {
        "CA7mViewer",
        "CA6mViewer",
        "CIsdViewer",
        "CIsd1701Viewer",
    }
