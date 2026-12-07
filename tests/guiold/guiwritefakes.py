"""A synthetic 2070 install for the dialog writer: CRLF dialogs and templates in the game's own style, a pool list and
a text file, and edits that touch them."""

from __future__ import annotations

from pathlib import Path

from annotoolbox.guiold import files
from annotoolbox.guiold import guiedit2070 as edits
from annotoolbox.sources import gametree

MENU = "data/config/gui/menudefinitions/"
DIALOG_FILE = MENU + "test.dlg"
PLAIN_FILE = MENU + "plain.dlg"
TEMPLATE_FILE = MENU + "button.tpl"
FRAME_UID, BOX_UID, OK_UID, TITLE_UID, COMPONENT_UID = 100, 101, 102, 103, 900
TEXT_ID = 5

_EOL = "\r\n"

DIALOG = _EOL.join(
    [
        "<FRAME>",
        "  <PATHID>TEST</PATHID>",
        f"  <UNIQUEID>{FRAME_UID}</UNIQUEID>",
        "  <TEMPLATE_REF_ID>FRAME_TEMPLATE</TEMPLATE_REF_ID>",
        "  <PANEL>",
        "    <PATHID>BOX</PATHID>",
        f"    <UNIQUEID>{BOX_UID}</UNIQUEID>",
        "    <EXTENT>",
        "      <WIDTH>200</WIDTH>",
        "      <LEFT>10</LEFT>",
        "    </EXTENT>",
        "    <BACKGROUND>",
        "    </BACKGROUND>",
        "    <TOOLTIP/>",
        "    <BUTTON>",
        "      <PATHID>OK</PATHID>",
        f"      <UNIQUEID>{OK_UID}</UNIQUEID>",
        "      <TEMPLATE_REF_ID>BUTTON</TEMPLATE_REF_ID>",
        "      <EVENTLIST>",
        "        <EVENT>",
        "          <TYPE>Click</TYPE>",
        "          <SLOT>Ok_Click</SLOT>",
        "          <SCRIPTABLE/>",
        "          <SCRIPT><![CDATA[if a < b and c then",
        "\tgo();",
        "end]]></SCRIPT>",
        "        </EVENT>",
        "      </EVENTLIST>",
        "    </BUTTON>",
        "    <LABEL>",
        "      <PATHID>TITLE</PATHID>",
        f"      <UNIQUEID>{TITLE_UID}</UNIQUEID>",
        "      <TEXTSETTING>",
        f"        <TEXTGUID>{TEXT_ID}</TEXTGUID>",
        "      </TEXTSETTING>",
        "    </LABEL>",
        "  </PANEL>",
        "</FRAME>",
    ]
)

# a dialog of another hand: LF line ends, a byte order mark, a tab indent, a trailing line end
PLAIN = (
    b"\xef\xbb\xbf<FRAME>\n\t<PATHID>PLAIN</PATHID>\n\t<UNIQUEID>200</UNIQUEID>\n\t<PANEL/>\n"
    b"\t<LABEL>\n\t\t<PATHID>L</PATHID>\n\t\t<UNIQUEID>201</UNIQUEID>\n\t</LABEL>\n</FRAME>\n"
)

TEMPLATE = _EOL.join(
    [
        "<TEMPLATE>",
        "  <PATHID>BUTTON</PATHID>",
        "  <UNIQUEID>300</UNIQUEID>",
        "  <TEMPLATE_REF_ID>DEFAULT_TEMPLATE</TEMPLATE_REF_ID>",
        "  <LAYOUTMODEH>1</LAYOUTMODEH>",
        "</TEMPLATE>",
    ]
)
DEFAULT_TEMPLATE = "<TEMPLATE><PATHID>DEFAULT_TEMPLATE</PATHID><UNIQUEID>301</UNIQUEID></TEMPLATE>"
FRAME_TEMPLATE = "<TEMPLATE><PATHID>FRAME_TEMPLATE</PATHID><UNIQUEID>302</UNIQUEID></TEMPLATE>"
COMPONENTS = (
    f"<FRAME><PATHID>C</PATHID><UNIQUEID>899</UNIQUEID><CUSTOM><PATHID>PART</PATHID><UNIQUEID>{COMPONENT_UID}</UNIQUEID>"
    "</CUSTOM></FRAME>"
)
POOLS = _EOL.join(
    [
        "<PoolGroupList>",
        "  <PoolGroup>",
        "    <Name>Default</Name>",
        "    <Frame>",
        "      <Name>TEST</Name>",
        "    </Frame>",
        "  </PoolGroup>",
        "  <PoolGroup>",
        "    <Name>Game</Name>",
        "  </PoolGroup>",
        "</PoolGroupList>",
    ]
)


def install(root: Path) -> files.COldGui:
    """The synthetic install below ``root`` (loose files, as the game's archives give them) read by ``guiold``."""
    write_install(root)
    return files.COldGui(gametree.loose_tree(root))


def write_install(root: Path) -> None:
    """The synthetic install's files below ``root``; a folder named like an archive (``data0``) is one for the game."""
    sources = {
        DIALOG_FILE: DIALOG.encode("utf-8"),
        PLAIN_FILE: PLAIN,
        TEMPLATE_FILE: TEMPLATE.encode("utf-8"),
        MENU + "default_template.tpl": DEFAULT_TEMPLATE.encode("utf-8"),
        MENU + "frame_template.tpl": FRAME_TEMPLATE.encode("utf-8"),
        MENU + "__custom_windows.dlg": COMPONENTS.encode("utf-8"),
        MENU + "poolgroups.xml": POOLS.encode("utf-8"),
        "data/loca/eng/txt/gui.txt": f"# texts\n{TEXT_ID}=Start\n".encode("utf-16"),
    }
    for name, data in sources.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(data)


def label(path_id: str, uid: int, **props: object) -> edits.SWidgetSpec:
    """A label to add, with a click script."""
    return edits.SWidgetSpec(
        "LABEL",
        path_id,
        uid,
        ("FRAME_TEMPLATE",),
        {"EXTENT": {"LEFT": "4", "TOP": "6"}, **props},
        (edits.SEventSpec("Click", 'print("a < b")\nend', f"{path_id.capitalize()}_Click"),),
    )


def new_dialog(name: str, uid: int, pool: str | None = "Game") -> edits.SNewFile:
    frame = edits.SWidgetSpec(
        "FRAME", name.upper(), uid, ("FRAME_TEMPLATE",), {"ZORDER": "3"}, (), (label("INNER", uid + 1),)
    )
    return edits.SNewFile(f"{MENU}{name}.dlg", frame, pool)
