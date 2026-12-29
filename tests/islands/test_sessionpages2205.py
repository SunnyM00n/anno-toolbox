"""Which normal-map pages a 2205 island holds (``islands.sessionpages2205``)."""

import pytest

from annotoolbox.islands import sessionpages2205


class FakeSession:
    gamedata_dir = "data/sessions/s/_a6mdata/s"

    def __init__(self, names: list[str]) -> None:
        self.files = self
        self.names = names

    def list(self, prefix: str) -> list[str]:
        return [name for name in self.names if name.startswith(prefix)]


def test_the_pages_of_every_level_are_listed_in_order_and_other_files_are_not():
    base = FakeSession.gamedata_dir
    session = FakeSession(
        [
            f"{base}/normalmaps/1/2x3.dds",
            f"{base}/normalmaps/0/0_1.dds",
            f"{base}/normalmaps/0/0_0.dds",
            f"{base}/heights/0/0_0.dds",
            "data/elsewhere/normalmaps/0/9_9.dds",
        ]
    )
    assert sessionpages2205.page_files(session) == [
        (f"{base}/normalmaps/0/0_0.dds", 0, 0, 0),
        (f"{base}/normalmaps/0/0_1.dds", 0, 0, 1),
        (f"{base}/normalmaps/1/2x3.dds", 1, 2, 3),
    ]


def test_a_file_source_that_cannot_list_is_said():
    session = FakeSession([])
    session.files = object()
    with pytest.raises(TypeError, match="cannot list"):
        sessionpages2205.page_files(session)
