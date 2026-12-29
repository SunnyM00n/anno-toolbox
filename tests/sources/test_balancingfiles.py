"""One 2070 file a reader can do without (sources/balancingfiles.read_text_or_empty): its text, else "" and, where
the reader says what it leaves out, a warning."""

from __future__ import annotations

import pytest
from tests.fakes import FakeTree

from annotoolbox.sources.balancingfiles import read_files, read_text_or_empty

PATH = "data/config/game/x.xml"


class FakeRaisingTree:
    def __init__(self, error: Exception) -> None:
        self.error = error

    def read_text(self, path: str) -> str:
        raise self.error


def test_a_file_the_install_has_is_its_text():
    assert read_text_or_empty(FakeTree({PATH: "<X/>"}), PATH) == "<X/>"


@pytest.mark.parametrize(
    "error", [FileNotFoundError(PATH), KeyError(PATH), OSError("access denied"), ValueError("bad")]
)
def test_a_missing_or_unreadable_file_is_empty_and_said_only_when_asked(error):
    said: list[str] = []
    assert read_text_or_empty(FakeRaisingTree(error), PATH, said.append) == ""
    assert said == []
    assert read_text_or_empty(FakeRaisingTree(error), PATH, said.append, "its rules are left out") == ""
    assert said == [f"{PATH} is not in the install: its rules are left out"]


def test_without_a_callback_the_message_is_a_python_warning():
    with pytest.warns(UserWarning, match="is not in the install: its rules are left out"):
        read_text_or_empty(FakeTree({}), PATH, left_out="its rules are left out")


def test_read_files_gives_each_key_its_text_and_says_each_missing_file():
    said: list[str] = []
    texts = read_files(FakeTree({PATH: "<X/>"}), {"a": PATH, "b": "data/none.xml"}, said.append, "it is left out")
    assert texts == {"a": "<X/>", "b": ""}
    assert said == ["data/none.xml is not in the install: it is left out"]
