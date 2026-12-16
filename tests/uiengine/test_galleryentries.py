"""The Gallery's entries (``uiengine.galleryentries``): what a game's files offer, the scenes that show a widget file
through the files that place it, the groups by name and use, the search, and the name a new container takes."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.uiengine import galleryentries as gallery
from annotoolbox.uiengine import library, uidoc
from annotoolbox.uiengine.uifiles import SEntry as SFile

BUTTON, PANEL, LOOSE, SELF = "b-0001", "p-0002", "l-0003", "s-0004"
TYPE = "t-button"


def _files(extra: tuple[str, ...] = ()):
    """Two scenes; a panel both place, a button the panel places twice and one scene once, a file nothing places,
    and one that places itself."""
    keys = {"menu": "SC", "options": "SC", BUTTON: "WI", PANEL: "WI", LOOSE: "WI", SELF: "WI", "pic": "IM"}
    entries = {key: SFile(f"gen/{key}", key, kind, 10) for key, kind in keys.items()}
    users = {
        BUTTON: [(PANEL, "Ok"), (PANEL, "Cancel"), ("options", "Ok")],
        PANEL: [("menu", "Dialog"), ("options", "Dialog")],
        SELF: [(SELF, "Inner"), (BUTTON, "Odd")],
        TYPE: [(BUTTON, "")],
    }
    titles = {BUTTON: "Cancel, Ok", PANEL: "Dialog", LOOSE: LOOSE, SELF: "Inner, Odd"}
    return SimpleNamespace(
        m_entries=entries, m_users=users, m_extra=dict.fromkeys(extra, b""),
        of_kind=lambda *kinds: sorted((e for e in entries.values() if e.kind in kinds), key=lambda e: e.key),
        title=lambda key: titles.get(key, key),
    )  # fmt: skip


def _library() -> library.CLibrary:
    return library.CLibrary([
        library.SItem("Widget type", TYPE, "Button", "A button.", "Controls"),
        library.SItem("Component", "c-1", "MouseHandler", "Reacts to the pointer.", "Input",
                      properties=[library.SPropertyDoc(1, "IsEnabled", 0, "Whether it reacts.\nMore.")]),
        library.SItem("Effect", "e-1", "Blur", "", "Looks"),
    ])  # fmt: skip


def test_the_scenes_that_show_a_file_come_through_the_files_that_place_it():
    scenes = gallery.scenes_using(_files())
    assert scenes[PANEL] == ("menu", "options") and scenes[BUTTON] == ("menu", "options")  # through the panel too
    assert scenes[LOOSE] == () and scenes["menu"] == ()
    assert scenes[SELF] == ("menu", "options")  # a file that places itself does not walk for ever
    assert gallery.scenes_using(SimpleNamespace(m_entries={BUTTON: SFile("x", BUTTON, "WI", 1)}, m_users={})) == {
        BUTTON: ()
    }  # the index not read yet: no use is known


def test_a_file_cannot_be_placed_in_itself_or_in_a_file_it_is_placed_by_at_any_depth():
    files = _files()
    assert gallery.would_cycle(files, PANEL, PANEL)  # itself
    assert gallery.would_cycle(files, PANEL, "menu")  # a scene that places the panel
    assert gallery.would_cycle(files, BUTTON, "menu")  # through the panel
    assert gallery.would_cycle(files, BUTTON, PANEL.upper())  # a key in another case is the same file
    assert not gallery.would_cycle(files, PANEL, BUTTON)  # the panel places the button, not the reverse
    assert not gallery.would_cycle(files, LOOSE, PANEL)
    assert gallery.would_cycle(files, SELF, BUTTON)  # a file that places itself does not walk for ever
    assert not gallery.would_cycle(SimpleNamespace(m_users={}), BUTTON, PANEL)  # the index not read: only itself


def test_the_entries_are_the_basic_kinds_the_widget_files_and_the_librarys_items():
    found = gallery.entries(_files(extra=(LOOSE,)), _library())
    assert [entry.which for entry in found if entry.what == gallery.INSTANCE] == [
        "image",
        "label",
        "container",
        "video",
    ]
    files = [entry for entry in found if entry.is_file]
    assert [entry.title for entry in files] == [
        "Cancel, Ok",
        "Dialog",
        "Inner, Odd",
        LOOSE,
    ]  # by title; no scene, no image
    button = next(entry for entry in files if entry.which == BUTTON)
    assert button.note == "Button" and button.scenes == ("menu", "options") and not button.is_project
    assert next(entry for entry in files if entry.which == LOOSE).is_project
    component = next(entry for entry in found if entry.what == "Component")
    assert component.title == "MouseHandler" and "IsEnabled: Whether it reacts." in component.note
    assert "More." not in component.note and component.note.startswith("Input")
    assert gallery.entries(_files(), None)[-1].is_file  # a game without a library: no library entries


def test_the_groups_are_made_from_the_data_and_an_empty_one_is_left_out():
    found = gallery.entries(_files(extra=(LOOSE,)), _library())
    groups = {group.key: group for group in gallery.groups(found, [PANEL, "gone", BUTTON])}
    assert list(groups) == [gallery.FILES, gallery.BY_USE, gallery.PROJECT, gallery.RECENT, gallery.BASIC,
                            "Component", "Widget type", "Effect"]  # fmt: skip  # no enum, no game object here
    assert [entry.which for entry in groups[gallery.BY_USE].entries] == [
        BUTTON,
        PANEL,
        SELF,
        LOOSE,
    ]  # most scenes first
    assert [entry.which for entry in groups[gallery.PROJECT].entries] == [LOOSE]
    assert [entry.which for entry in groups[gallery.RECENT].entries] == [PANEL, BUTTON]  # as used, the gone one out
    assert set(groups) <= set(gallery.GROUP_TITLES)
    bare = gallery.groups(gallery.basic_entries(), [])
    assert [group.key for group in bare] == [gallery.FILES, gallery.BASIC] and bare[0].entries == ()


def test_the_search_reads_name_guid_widget_type_and_using_scenes():
    found = gallery.entries(_files(), _library())

    def keys(text: str) -> list[str]:
        return [entry.which for entry in gallery.search(found, text) if entry.is_file]

    assert keys("dialog") == [PANEL] and keys("B-0001") == [BUTTON]  # a name, a GUID, any case
    assert keys("button") == [BUTTON]  # the widget type it declares
    assert keys("options") == [BUTTON, PANEL, SELF] and keys("options ok") == [BUTTON]  # a scene; every word
    assert keys("") == [BUTTON, PANEL, SELF, LOOSE] and keys("nothing such") == []
    assert [entry.which for entry in gallery.search(found, "mouse")] == ["c-1"]


def test_a_new_container_takes_the_name_most_instances_give_the_file():
    files = _files()
    assert gallery.instance_name(files, PANEL) == "Dialog" and gallery.instance_name(files, BUTTON) == "Ok"
    assert gallery.instance_name(files, LOOSE) == "" and gallery.instance_name(files, TYPE) == ""


def test_the_recently_used_list_keeps_the_newest_first_and_its_length():
    assert gallery.used_last(["a", "b", "c"], "b", 3) == ["b", "a", "c"]
    assert gallery.used_last(["a", "b", "c"], "d", 3) == ["d", "a", "b"] and gallery.used_last([], "x", 5) == ["x"]


def test_the_file_a_basic_kind_is_copied_from_is_looked_for_once(ui_tree):
    from tests.uiedit.uieditfakes import WIDGET

    from annotoolbox.uiengine import uifiles

    files = uifiles.CUiFiles(ui_tree)
    assert uidoc.prototype_key(files, "label") == WIDGET and uidoc.prototype_key(files, "image") == WIDGET
    assert uidoc.prototype_key(files, "video") == "" and files.m_prototypes["video"] == ""  # none: remembered too
    files.root = None  # a second look would fail: it is answered from what was found
    assert uidoc.prototype_key(files, "video") == "" and uidoc.prototype_key(files, "label") == WIDGET
