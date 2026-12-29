"""A preview build of the island editor numbers its new islands in memory: only a build that is asked to keep the numbers
(a project's, a port's) writes the GUID registry."""

from __future__ import annotations

from tests.fakes import FakeFiles

from annotoolbox.islandkit.formats.a7m import edit117 as a7m_edit117

ASSETS = "data/base/config/export/assets.xml"


class _CRegistry:
    """What an extension at ``features.GUIDS`` hands out: a number for each island, saved on request."""

    saved = 0

    def get(self, source: str) -> int:
        return 520_280_001

    def name_assets(self, xml: str) -> str:
        return xml

    def save(self) -> None:
        type(self).saved += 1


def _with_registry(monkeypatch) -> None:
    _CRegistry.saved = 0
    real = a7m_edit117.features.extensions
    monkeypatch.setattr(
        a7m_edit117.features,
        "extensions",
        lambda point: {"registry": _CRegistry} if point == a7m_edit117.features.GUIDS else real(point),
    )


def test_numbers_are_written_to_the_registry_only_when_the_numbering_keeps_them(monkeypatch):
    _with_registry(monkeypatch)
    kept = a7m_edit117.CIslandGuids()
    assert kept.get("data/i.a7m") == 520_280_001
    kept.save()
    assert _CRegistry.saved == 1
    preview = a7m_edit117.CIslandGuids(keep=False)
    assert preview.get("data/i.a7m") == 520_280_001  # the same number, taken from the registry's state
    preview.save()
    assert _CRegistry.saved == 1


def test_the_editors_own_build_never_saves_the_registry_but_a_numbering_it_is_given_may(monkeypatch, tmp_path):
    _with_registry(monkeypatch)
    files = FakeFiles({ASSETS: b"<Assets/>"})
    edits = tmp_path / "edits"
    edits.mkdir()
    a7m_edit117.build(files, edits, tmp_path / "mods" / "isl", "isl", "Islands", log=lambda _: None)
    assert _CRegistry.saved == 0
    a7m_edit117.build(
        files, edits, tmp_path / "mods" / "isl", "isl", "Islands", log=lambda _: None, guids=a7m_edit117.CIslandGuids()
    )
    assert _CRegistry.saved == 1
