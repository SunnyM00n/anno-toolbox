"""Stand-ins for the info tip tests: a synthetic ``data/infotips/export.bin``, a game tree that holds it, the files and
context a card is built over."""

from __future__ import annotations

import struct
from types import SimpleNamespace

from annotoolbox.formats import filedb
from annotoolbox.uiengine import gamedata, infotipdefs

TEXTS = {
    1000000000111: "Granary",
    1000000000222: "Stores <font color='#FFFFFF'>grain</font>.",
    1000000000333: "Capacity",
}  # line ids are 12 to 20 digits in 117's tables


def element(kind: str, text: str = "", text_id: int = 0, value: str = "", template: int = 0,
            children: tuple = (), is_conditional: bool = False) -> filedb.STag:  # fmt: skip
    """An ``InfoElement`` as the game's file stores it (the kind by its place in ``ELEMENT_NAMES``); a conditional one
    has a ``VisibilityElement`` group with a member, else the empty group the game's files mostly hold."""
    parts = [filedb.SAttrib("ElementType", struct.pack("<I", infotipdefs.ELEMENT_NAMES.index(kind)))]
    group = [filedb.STag("ElementType", [filedb.SAttrib("ElementType", struct.pack("<I", 2))])]
    member = [filedb.STag("VisibilityElement", [filedb.SAttrib("Condition", b"{Input.IsGamepadModeActive}")])]
    parts.append(filedb.STag("VisibilityElement", [*group, *(member if is_conditional else [])]))
    if template:
        parts.append(filedb.SAttrib("TemplateGUID", struct.pack("<I", template)))
    if text or text_id:
        parts.append(filedb.STag("Text", [filedb.SAttrib("TextId", struct.pack("<q", text_id)),
                                          filedb.SAttrib("Text", text.encode())]))  # fmt: skip
    if value:
        parts.append(filedb.STag("Value", [filedb.SAttrib("TextId", struct.pack("<q", 0)),
                                           filedb.SAttrib("Text", value.encode())]))  # fmt: skip
    return filedb.STag("InfoElement", [*parts, *children])


def tip_file(tips: dict[int, list[filedb.STag]]) -> bytes:
    """An ``export.bin`` of tips (``Guid`` -> its elements)."""
    return filedb.write(filedb.STag("", [
        filedb.STag("InfoTipData", [filedb.SAttrib("Guid", struct.pack("<I", guid)), *elements])
        for guid, elements in tips.items()
    ]))  # fmt: skip


class FakeTipTree:
    """A game tree of the files given (path -> bytes); ``m_paths`` lists them."""

    def __init__(self, files: dict[str, bytes]) -> None:
        self.m_files = files
        self.m_paths = sorted(files)

    def exists(self, path: str) -> bool:
        return path in self.m_files

    def read(self, path: str) -> bytes:
        return self.m_files[path]


class FakeTipFiles:
    """What ``uifiles.CUiFiles`` gives a card: the tree and the game's texts by line id."""

    def __init__(self, tree: FakeTipTree, texts: dict[int, str] | None = None) -> None:
        self.m_tree, self._m_texts = tree, TEXTS if texts is None else texts

    def texts(self, language: str = "english") -> dict[int, str]:
        return self._m_texts


def context(tips: dict[int, list[filedb.STag]], assets: dict[int, str] | None = None) -> SimpleNamespace:
    """A layout context over a tree with ``tips`` and the asset elements ``assets`` (``<Asset>`` texts by GUID)."""
    infotipdefs.reset()
    files = FakeTipFiles(FakeTipTree({infotipdefs.PATH: tip_file(tips)}))
    game = SimpleNamespace(m_assets=gamedata.CAssets.from_xml(assets or {}, lambda _language: TEXTS))
    return SimpleNamespace(m_files=files, m_language="english", m_game_data=game)


def asset(guid: int, name: str, description_id: int = 0) -> str:
    """An asset's XML with a name and, optionally, a description line id."""
    info = f"<InfoDescription>{description_id}</InfoDescription>" if description_id else ""
    return f"<Asset><Template>Building</Template><Values><Standard><GUID>{guid}</GUID><Name>{name}</Name>{info}</Standard></Values></Asset>"
