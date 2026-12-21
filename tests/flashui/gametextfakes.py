"""An install whose movie names game texts: the movie ``SCREEN`` (and the menu controller's, the same code), two
languages' text files and the data set file with the text tags."""

from __future__ import annotations

from tests.flashui.abcfakes import abc_file
from tests.flashui.flashuifakes import texts_movie
from tests.othergames.othergamesfakes import ui_files

from annotoolbox.flashui import gametexts
from annotoolbox.othergames import texts2205

SCREEN = "data/ui/screen.feu"  # the file the fake controller's table names
OTHER = "data/ui/other.feu"  # a second movie of the same code: it names the same texts
CONTROLLER = "MenuController"
ENGLISH = {
    "999": "Never named",
    "1001": "Play [GUIDNAME 2000] &amp; win [AMOUNT] credits",
    "1002": "Default",
    "1003": "A &lt;b&gt;bold&lt;/b&gt; tip",
    "2000": "Arctic",
    "3000": "Go to [GUIDNAME 1001]",
}
GERMAN = {"1001": "Spiele [GUIDNAME 2000] &amp; gewinne [AMOUNT] Credits", "1002": "Vorgabe", "2000": "Arktis"}
DATASETS = (
    "<DataSets><Group><Name>TextTags</Name><DataSet><Name>Tags</Name><Items>"
    "<Item><Name>GUIDNAME</Name><Description>The name of an &quot;asset&quot;</Description></Item>"
    "<Item><Name>AMOUNT</Name></Item><Item><Name>GUI_COLOR</Name></Item>"
    "</Items></DataSet></Group>"
    "<Group><Name>Colors</Name><DataSet><Name>GUIColors</Name><Items><Item><Name>Red</Name></Item></Items></DataSet>"
    "</Group></DataSets>"
)


def text_file(entries: dict[str, str]) -> bytes:
    """A text file as the game ships it: UTF-8, CRLF, the texts escaped."""
    rows = "".join(
        f"<Text>\r\n<GUID>{key}</GUID>\r\n<Text>{text}</Text>\r\n</Text>\r\n" for key, text in entries.items()
    )
    return f"<TextExport>\r\n<Texts>\r\n{rows}</Texts>\r\n</TextExport>\r\n".encode()


def game_files(has_german: bool = True) -> dict[str, bytes]:
    files = ui_files()
    movie = texts_movie(abc_file(has_lines=True))
    files |= {SCREEN: movie, OTHER: movie, gametexts.RELEASE: movie}
    files[texts2205.TEXTS.format(language="english")] = text_file(ENGLISH)
    if has_german:
        files[texts2205.TEXTS.format(language="german")] = text_file(GERMAN)
    files[texts2205.DATASETS] = DATASETS.encode()
    return files
