from pathlib import Path
from types import SimpleNamespace

from annotoolbox.sources import icons2070, loca2070


class _Tree:
    """A text pack as the overlay shows it: the files of one language."""

    def __init__(self, files=None, language="eng"):
        self.files = files or {}
        self.m_language = language
        self.reads = 0

    def iter_paths(self, prefix="", suffix=None):
        return [rel for rel in self.files if rel.startswith(prefix)]

    def exists(self, rel):
        return rel in self.files

    def read_bytes(self, rel):
        self.reads += 1
        return self.files[rel]


def test_a_languages_texts_are_read_once_per_tree_and_every_call_gets_its_own_copy():
    tree = _Tree({"data/loca/eng/txt/a.txt": b"1=One\n2=Two\n"})
    first = loca2070.load_texts(tree)
    first[1] = "changed"
    again = loca2070.load_texts(tree)
    assert again[1] == "One" and tree.reads == 1
    assert loca2070.load_texts(_Tree({"data/loca/eng/txt/a.txt": b"1=Other\n"}))[1] == "Other"  # another tree


def _install(monkeypatch, packs, failing=()):
    made = []

    class Pack(_Tree):
        def __init__(self, root, language, cache_dir=None, skip=()):
            super().__init__({"data/loca/%s/txt/a.txt" % language: b"1=%s\n" % language.encode()}, language)
            made.append(language)
            self.m_archives = [SimpleNamespace(language=language, path=Path("x")) for _ in range(1)]
            if language not in packs:
                self.m_language = "eng"  # the overlay falls back to the language it has
            if language in failing:
                self.read_bytes = lambda rel: (_ for _ in ()).throw(OSError("no pack"))

    monkeypatch.setattr(loca2070, "CSourceTree", Pack)
    monkeypatch.setattr(loca2070, "archive_files", lambda root: [])
    loca2070._LANGUAGES.clear()
    tree = SimpleNamespace(
        m_root="root",
        m_cache_dir=None,
        m_skip=(),
        m_archives=[SimpleNamespace(language=lang, path=Path("nofile")) for lang in packs],
        cache_stamps=lambda: [],
    )
    return tree, made


def test_the_languages_of_an_install_are_made_once_a_missing_pack_is_left_out_and_a_failing_one_skipped(monkeypatch):
    tree, made = _install(monkeypatch, packs=("eng", "ger", "fra"), failing=("fra",))
    got = loca2070.load_languages(tree)
    assert list(got) == ["english", "german"]  # french fails, the rest have no pack: no German text out of English
    got["german"][1] = "changed"
    assert loca2070.load_languages(tree)["german"][1] == "ger"  # a copy, and not made again
    assert len(made) == len(loca2070.LANGUAGES_2070)


def test_the_icon_tables_of_one_tree_parse_the_atlases_once(monkeypatch):
    calls = []
    monkeypatch.setattr(icons2070, "load_icon_data", lambda read, exists: calls.append(1) or ({}, {}))
    tree = _Tree()
    icons2070.CIconTable(tree, Path("a"))
    icons2070.CIconTable(tree, Path("b"))
    assert len(calls) == 1


def test_a_change_in_the_archive_of_another_language_makes_the_languages_again(monkeypatch, tmp_path):
    """The tree's own pack is not the only one read: every language pack and the shared archives count."""
    tree, made = _install(monkeypatch, packs=("eng", "ger"))
    archives = [tmp_path / "language_eng.rda", tmp_path / "language_ger.rda", tmp_path / "data0.rda"]
    for archive in archives:
        archive.write_bytes(b"x")
    monkeypatch.setattr(loca2070, "archive_files", lambda root: archives)
    loca2070.load_languages(tree)
    loca2070.load_languages(tree)
    assert len(made) == len(loca2070.LANGUAGES_2070)  # a second call is served
    archives[1].write_bytes(b"a longer german pack")  # not the tree's own language
    loca2070.load_languages(tree)
    assert len(made) == 2 * len(loca2070.LANGUAGES_2070)  # made again
    archives[2].write_bytes(b"a changed shared archive")
    loca2070.load_languages(tree)
    assert len(made) == 3 * len(loca2070.LANGUAGES_2070)


def test_the_files_of_an_archive_extracted_into_a_folder_are_what_the_stamp_counts(tmp_path):
    """A folder's own time does not change when a file inside it does."""
    from annotoolbox.sources.overlay import archive_files

    folder = tmp_path / "data0"
    (folder / "data").mkdir(parents=True)
    inner = folder / "data" / "a.txt"
    inner.write_bytes(b"1")
    (tmp_path / "data1.rda").write_bytes(b"x")
    assert archive_files(tmp_path) == [inner, tmp_path / "data1.rda"]
