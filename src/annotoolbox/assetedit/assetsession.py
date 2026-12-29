"""The asset editor's session, without a window: the assets cut or copied, the asset a link asked for before its game
was open, which actions the open document allows, the GUID range a person picked, and what the tabs list for an
asset (its template, who names it, its texts' words, the undo history).

``CAssetSession`` is the state; the functions below it take the document and return plain values. The window
(``assetwindow``, ``assettabs``) shows them and asks the person; nothing here imports a widget.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..gamedata.assets.assetdoc import CAssetDocument
from ..gamedata.assets.assetgame import CGame
from ..gamedata.assets.xmltree import leaves
from ..infra.i18n import number, tr, trn
from . import balancing, compare, report

USERS_SHOWN = 2000  # the assets listed that name the shown one
GROUP_ACTIONS = (
    "child",
    "copy",
    "rename",
    "delete",
    "cut",
    "copy_sel",
    "paste",
)  # the actions that need a picked asset


@dataclass(frozen=True)
class SPasted:
    """The result of Paste: the new GUIDs and what to say (empty when nothing is to be said)."""

    made: list[int] = field(default_factory=list)
    message: str = ""


@dataclass(frozen=True)
class SRequest:
    """What a request for an asset needs next: its ``result`` ("shown", "pending", "missing"), the asset to show and
    the game to open, if any."""

    result: str = ""
    go_to: int | None = None
    open_key: str | None = None


@dataclass(frozen=True)
class SActionState:
    """The actions the open document switches on or off (by their key) and the window's title."""

    enabled: dict[str, bool]
    title: str


class CAssetSession:
    """The assets of the clipboard and the asset a link asked for."""

    def __init__(self) -> None:
        self.m_pending: tuple[str, int] | None = None  # the asset a link asked for before its game was open
        self.m_clipboard: tuple[list[int], bool] | None = None  # assets cut or copied: (GUIDs, cut)

    def clip(self, guids: list[int], is_cut: bool) -> str:
        """Remember ``guids`` for Paste; a cut asset of the change set moves with its GUID, a cut game asset is copied
        and removed (its GUID changes). The message to show."""
        self.m_clipboard = (guids, is_cut)
        if is_cut:
            return trn("assets.assets_cut_pick_asset_paste", len(guids))
        return trn("assets.assets_copied_pick_asset_paste", len(guids))

    def forget_clipboard(self) -> None:
        """A new document: the clipboard's GUIDs were those of the one that was open."""
        self.m_clipboard = None

    def paste(self, doc: CAssetDocument | None, guid: int | None) -> SPasted:
        """Paste the clipboard under the picked asset. A ``ValueError`` (the GUID range is used up) is the caller's."""
        if not self.m_clipboard or doc is None or guid is None:
            return SPasted(message=tr("assets.nothing_paste_no_asset_picked"))
        guids, cut = self.m_clipboard
        made = doc.paste([each for each in guids if doc.exists(each)], guid, cut)
        if not made:
            return SPasted()
        if cut:
            self.m_clipboard = (list(made), False)
        group = doc.group_range(guid)
        if group:
            return SPasted(
                list(made), tr("assets.assets_pasted_guids_groups_range", n=len(made), lo=group[0], hi=group[1])
            )
        return SPasted(list(made), trn("assets.n_assets_pasted", len(made)))

    def ask(self, key: str, guid: int, game: CGame | None, doc: CAssetDocument | None, is_opening: bool) -> SRequest:
        """A request to show the asset ``guid`` of the game ``key`` (a link from another app, the game's edit request):
        "shown" when that game is open and has it, "missing" when the open game has no such asset, "pending" when the
        game is not open yet (it opens, the asset is shown when it is in; a later request replaces the pending one)."""
        if game is not None and game.m_layout.key == key:
            if doc is None or not doc.exists(int(guid)):
                return SRequest("missing")
            return SRequest("shown", go_to=int(guid))
        self.m_pending = (key, int(guid))
        return SRequest("pending", open_key=None if is_opening else key)

    def take_link_ask(self) -> bool:
        """Whether a link asked for the game being opened; the request is dropped (a link never opens a dialog over
        the person's work, so it only says why it failed)."""
        asked, self.m_pending = self.m_pending is not None, None
        return asked

    def served(self, opened: str, doc: CAssetDocument | None) -> SRequest:
        """The step after the game ``opened`` opened: show the asset a link asked for when it is of that game, else
        (a request for another game came in meanwhile) that game opens next. Once, never through the link again."""
        wanted, self.m_pending = self.m_pending, None
        if wanted is None:
            return SRequest()
        if wanted[0] == opened:
            if doc is not None and doc.exists(wanted[1]):
                return SRequest(go_to=wanted[1])
            return SRequest()
        self.m_pending = wanted
        return SRequest(open_key=wanted[0])


def action_state(game: CGame | None, doc: CAssetDocument | None, guid: int | None, title: str) -> SActionState:
    """Which actions the open document allows (the ones that need a document are switched by the window) and the
    title: the game's name, a star when the change set has unsaved edits, then ``title``."""
    if doc is None or game is None:
        return SActionState({}, title)
    outputs = game.m_layout.outputs
    enabled = {
        "undo": doc.m_undo.m_index > 0,
        "redo": doc.m_undo.m_index < len(doc.m_undo.m_commands),
        "mod": "modops" in outputs,
        "import": "modops" in outputs,
        "import_profile": game.m_layout.key == "anno117",
        "import_archive": "native" in outputs and "modops" not in outputs,
    }
    picked = guid is not None and doc.exists(guid)
    enabled.update(dict.fromkeys(GROUP_ACTIONS, picked))
    return SActionState(enabled, f"{game.m_layout.name}{' *' if doc.dirty else ''} · {title}")


def apply_range(doc: CAssetDocument, span: tuple[int, int], choice: str, source: str) -> list[str]:
    """Take the GUID range a person picked for the new assets (assets made before keep theirs); what to say."""
    doc.set_guid_range(span, choice, source)
    notes = [tr("assets.guid_range_new_assets", lo=number(span[0]), hi=number(span[1]), choice=choice)]
    outside = doc.m_changes.outside_range()
    if outside:
        notes.append(tr("assets.new_assets_made_earlier_lie", n=len(outside)))
    return notes


def column_paths(text: str) -> list[str]:
    """The value paths a balancing view's column box names (comma separated)."""
    return [column.strip() for column in text.split(",") if column.strip()]


def balancing_rows(doc: CAssetDocument | None, guids: list[int], columns: list[str]) -> list:
    """The balancing table's rows: (GUID, name, cells) per asset, none without a document or columns."""
    return balancing.grid(doc, guids, columns) if doc and columns else []


def cell_tip(cell: balancing.SCell) -> str:
    """A balancing cell's tooltip: where its value comes from and the game's own value where it differs."""
    if cell.was is None:
        return cell.origin
    return cell.origin + " · " + tr("assets.the_games_value", value=cell.was or tr("common.none_in_brackets"))


def words_line(doc: CAssetDocument, rows, group: list[int], game: dict[str, str], edited: dict[str, str]) -> str:
    """The words of an asset's texts, and of the picked group's assets when it is more than this one."""
    text = trn("assets.words_assets_texts", report.words_of(rows))
    if len(group) > 1:
        text += " · " + trn("assets.words_assets_group", report.group_words(doc, group, game, edited), count=len(group))
    return text


@dataclass(frozen=True)
class STemplateLines:
    """The template tab: a title and the properties with the values they default."""

    title: str
    properties: list[tuple[str, list[tuple[str, str]]]]


def template_lines(doc: CAssetDocument, guid: int | None) -> STemplateLines | None:
    """The asset's template as lines; None when it has none."""
    spec = doc.m_schema.templates.get(doc.template(guid)) if guid is not None else None
    if spec is None:
        return None
    properties = [(each.tag, [("/".join(path), text) for path, text in leaves(each)]) for each in spec.properties]
    return STemplateLines(f"{spec.name}  ({' / '.join(spec.group)})", properties)


@dataclass(frozen=True)
class SUsageLines:
    """The usage tab: who names the asset, and what the change set changed in it."""

    users_title: str
    users: list[tuple[int, str]]
    diff_title: str
    diff: list[tuple[str, str, str]]


def usage_lines(doc: CAssetDocument, guid: int | None) -> SUsageLines | None:
    """The usage tab's lines; None when no asset of the document is shown."""
    if guid is None or not doc.exists(guid):
        return None
    users = compare.usage(doc, guid)
    rows = compare.diff_asset(doc, guid)
    return SUsageLines(
        trn("assets.n_assets_name_guid", len(users), guid=guid),
        [(user, f"{doc.name(user)} ({user}) · {doc.template(user)}") for user in users[:USERS_SHOWN]],
        tr("assets.values_differ_games", n=len(rows)) if guid in doc.m_index.m_by_guid else tr("assets.new"),
        [(d.path, "" if d.before is None else d.before, "" if d.after is None else d.after) for d in rows],
    )


def history_labels(doc: CAssetDocument) -> list[str]:
    """The undo stack as list lines: the opened state, then each change, the saved one marked."""
    stack = doc.m_undo
    return [tr("common.as_opened")] + [
        label + ("  · " + tr("common.saved") if k + 1 == stack.m_clean else "")
        for k, label in enumerate(stack.labels())
    ]
