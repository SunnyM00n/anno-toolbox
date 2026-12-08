"""The preview's baseline of the values the game showed in many sessions (uiengine/baseline): it fills what the
preview would make up and never replaces a computed value, which it reports instead; live values win over it, and
a value the install cannot resolve is skipped. On synthetic files."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.formats import phoenixedit
from annotoolbox.uiengine import baseline, elements, layout, placeholders, viewmodels

LINE = "A010D06813984305"
OTHER = "A010D06813984306"
SCENE = "composed"


def _setup(composed, entry: dict):
    """The scene's label ``Title`` and a shipped file with ``entry`` for it (file GUID and name CRC read from the
    files); the install's English table holds one line."""
    top = elements.tree(composed.root(SCENE))
    title = next(e for e in top.walk() if e.name == "Title")
    composed._m_texts["english"] = {int(LINE, 16) - (1 << 64): "Hello"}
    return title, {"format": 1, "files": {top.guid: {elements.crc_key(title)[4:]: entry}}}


def _shown(composed, base, **ctx_values) -> list[str]:
    ctx = layout.CContext(composed, viewmodels.CSamples())
    ctx.m_baseline = base.for_install(composed) if base is not None else None
    for name, value in ctx_values.items():
        setattr(ctx, name, value)
    frame = layout.place(SCENE, composed.root(SCENE), ctx)
    return [i.text for i in frame.items if i.kind == "text"]


def test_a_baseline_text_takes_the_place_of_a_filler(composed):
    _, data = _setup(composed, {"t": [LINE, 100]})
    assert _shown(composed, None) == [placeholders.text_for("")]  # without it: the preview's filler
    assert _shown(composed, baseline.CBaseline(data)) == ["Hello"]


def test_a_live_value_wins_over_the_baseline(composed):
    title, data = _setup(composed, {"t": [LINE, 100]})
    live = {title.guid: "From the running game"}
    assert _shown(composed, baseline.CBaseline(data), m_live_text=live) == ["From the running game"]


def test_a_baseline_text_the_install_has_no_line_for_is_skipped(composed):
    _, data = _setup(composed, {"t": [OTHER, 100]})
    assert _shown(composed, baseline.CBaseline(data)) == [placeholders.text_for("")]


def test_a_recorded_number_gives_a_sample_of_its_shape_and_an_empty_text_stays(composed):
    _, data = _setup(composed, {"n": ["+40 %", 90]})
    (shown,) = _shown(composed, baseline.CBaseline(data))
    assert shown == "+12 %"  # never the recorded digits
    ctx = SimpleNamespace(m_language="english")
    base = baseline.CBaseline(data).for_install(composed)
    assert base.text(ctx, {"n": ["2.310/2.310", 90]}).kind == "recorded"
    assert base.text(ctx, {"n": ["  ", 90]}) == "  "  # no digit: a text, as recorded
    _, data = _setup(composed, {"n": ["", 100]})
    assert not [t for t in _shown(composed, baseline.CBaseline(data)) if t]  # the game showed nothing there


def test_the_baseline_fills_only_what_the_preview_made_up():
    base = baseline.CBaseline({"format": 1, "files": {"f": {"c": {"t": [LINE, 100], "v": [False, 100]}}}})
    base = base.for_install(SimpleNamespace(text_of=lambda ident, language: "Hello", m_tree=None))
    ctx = SimpleNamespace(m_language="english")
    text = baseline.TEXT
    given = base.apply(ctx, "f", "c", "", "label", {text: "Marcia"}, {})
    assert baseline.BASELINE_TEXT not in given  # a value the game's data gave stays
    assert (
        base.apply(ctx, "f", "c", "", "label", {text: placeholders.TEXTS["short"]}, {})[baseline.BASELINE_TEXT]
        == "Hello"
    )
    assert base.apply(ctx, "f", "c", "", "label", {}, {})[baseline.BASELINE_TEXT] == "Hello"
    visible = baseline.VISIBLE
    assert visible not in base.apply(ctx, "f", "c", "", "label", {visible: True}, {visible: True})  # computed stays
    assert visible not in base.apply(ctx, "f", "c", "", "label", {visible: True}, {})  # a stored flag stays
    assert base.apply(ctx, "f", "other", "", "label", {}, {}) == {}


def test_a_computed_visibility_the_game_held_otherwise_is_reported_not_replaced():
    base = baseline.CBaseline({"format": 1, "files": {"f": {"c": {"v": [False, 91]}}}})
    visible = baseline.VISIBLE
    found = base.disagreement("f", "c", "", {visible: True}, {visible: True})
    assert (found.field, found.computed, found.recorded, found.share) == ("visible", True, False, 91)
    assert "visible" in found.describe() and "91" in found.describe()
    assert base.disagreement("f", "c", "", {visible: False}, {visible: False}) is None  # they agree
    assert base.disagreement("f", "c", "", {visible: True}, {}) is None  # nothing computed: a stored flag
    assert base.disagreement("f", "other", "", {visible: True}, {visible: True}) is None


def test_a_stand_in_picture_gives_way_to_the_baseline_picture_the_install_has():
    path = "data/ui/fhd/base/icon.png"
    files = SimpleNamespace(m_tree=SimpleNamespace(exists=lambda p: p == "data/ui/fhd/base/icon.dds"))
    entry = {"i": [path, 100]}
    base = baseline.CBaseline({"format": 1, "files": {"f": {"c": entry, "d": {"i": ["data/ui/missing.png", 100]},
                                                           "e": {"i": ["", 100]}}}}).for_install(files)  # fmt: skip
    ctx = SimpleNamespace(m_language="english")
    stand_in = {baseline.IMAGE_ID: placeholders.PICTURE + "Icon"}
    assert base.apply(ctx, "f", "c", "", "image", stand_in, {})[baseline.IMAGE_ID] == path
    assert base.apply(ctx, "f", "d", "", "image", stand_in, {}) == {}  # no file on this install: skipped
    assert base.apply(ctx, "f", "e", "", "image", stand_in, {})[baseline.IMAGE_ID] == ""  # the game showed none
    assert base.apply(ctx, "f", "c", "", "image", {baseline.IMAGE_ID: path}, {}) == {}  # a real picture stays


def test_a_character_the_game_showed_comes_from_the_preview_settings_cast():
    from annotoolbox.uiengine import previewdefaults

    entry = {"r": [["rival", 1], 100], "p": [["player", 0, "portrait"], 100]}
    base = baseline.CBaseline({"format": 1, "files": {"f": {"c": entry}}}).for_install(SimpleNamespace(m_tree=None))
    ctx = SimpleNamespace(m_language="english", m_defaults=previewdefaults.CAMPAIGN_DEFAULTS)
    assert base.text(ctx, entry) == previewdefaults.RIVALS[1].name  # the second rival of the campaign: Athr
    assert base.picture(ctx, entry) == previewdefaults.PARTICIPANT.portrait_icon
    mine = previewdefaults.SDefaults(participant_name="Livia")
    ctx = SimpleNamespace(m_language="english", m_defaults=mine)
    assert base.text(ctx, {"r": [["player", 0], 100]}) == "Livia"  # the user's own settings win over the campaign's


def test_a_placing_context_changes_the_value_and_the_file_level_is_the_default():
    base = baseline.CBaseline({"format": 1, "files": {"f": {"c": {"n": ["a", 100]}}},
                              "contexts": {"f": {"parent/x": {"c": {"n": ["b", 100]}}}}})  # fmt: skip
    assert base.entry("f", "c")["n"][0] == "a" and base.entry("f", "c", "parent/x")["n"][0] == "b"
    assert base.entry("f", "c", "parent/y")["n"][0] == "a" and base.entry("g", "c") == {}


def test_the_shipped_baseline_reads_and_holds_references_only():
    shipped = baseline.shipped()
    assert shipped is not None and shipped.build > 0 and shipped.counts()["values"] > 0
    entries = [e for f in shipped.m_entries.values() for e in f.values()]
    assert all(set(e) <= {"t", "n", "r", "i", "p", "v", "c"} for e in entries)
    assert all(len(e["t"][0]) == 16 for e in entries if "t" in e)  # a line id, never a text


def test_a_text_a_tooltips_data_fills_gets_no_text_the_game_showed_once():
    def scope(property_name: str):
        binding = SimpleNamespace(
            sources=[SimpleNamespace(ids=[0x11, 0x22])],
            targets=[SimpleNamespace(kind="path", instance="label", ids=[0x80000008])],
        )
        return SimpleNamespace(m_graph=SimpleNamespace(bindings=[binding]), m_own_info={0x11: {"name": property_name}})

    assert baseline.per_hover(scope("TooltipData"), "label")
    assert not baseline.per_hover(scope("HeaderData"), "label")
    assert not baseline.per_hover(scope("TooltipData"), "other")


def _rows(composed, recorded: int | None, **ctx_values) -> tuple[int, dict]:
    """The images the composed scene's list ``Rows`` draws with a recording of ``recorded`` items, and the
    conflicts the placing noted."""
    top = elements.tree(composed.root(SCENE))
    rows = next(e for e in top.walk() if e.name == "Rows")
    entry = {} if recorded is None else {"c": [recorded, 90]}
    ctx = layout.CContext(composed, viewmodels.CSamples())
    data = {"format": 1, "files": {top.guid: {elements.crc_key(rows)[4:]: entry}}}
    ctx.m_baseline = baseline.CBaseline(data).for_install(composed)
    for name, value in ctx_values.items():
        setattr(ctx, name, value)
    frame = layout.place(SCENE, composed.root(SCENE), ctx)
    count = sum(1 for i in frame.items if i.kind == "image" and layout.apply(i.matrix, 0, 0)[1] >= 300.0)
    return count, ctx.m_conflicts


def test_a_list_nothing_is_known_of_shows_as_many_items_as_the_game_held(composed):
    rows = next(e for e in elements.tree(composed.root(SCENE)).walk() if e.name == "Rows")
    spacing = phoenixedit.objects(rows.node, "PropertyValues")[-1]
    phoenixedit.set_objects(rows.node, "PropertyValues", [spacing])  # the files store no row for it
    assert _rows(composed, None)[0] == 1  # no recording: the preview's one item
    assert _rows(composed, 2)[0] == 2 and _rows(composed, 0)[0] == 0
    assert _rows(composed, 2, m_play={})[0] == 2  # Play mode lists as many
    assert not _rows(composed, 2)[1]  # a fill is no disagreement


def test_a_list_the_files_give_rows_keeps_them_and_reports_the_recorded_count(composed):
    assert _rows(composed, None)[0] == 3  # no recording: the three rows the scene stores
    count, conflicts = _rows(composed, 1)
    assert count == 3  # the recording does not replace them
    (found,) = conflicts.values()
    assert (found.field, found.computed, found.recorded, found.share) == ("items", 3, 1, 90)
    assert not _rows(composed, 3)[1]


def test_the_layout_checks_list_a_recorded_value_computed_otherwise(composed):
    from annotoolbox.uiengine import framecheck

    top = elements.tree(composed.root(SCENE))
    rows = next(e for e in top.walk() if e.name == "Rows")
    ctx = layout.CContext(composed, viewmodels.CSamples())
    data = {"format": 1, "files": {top.guid: {elements.crc_key(rows)[4:]: {"c": [1, 90]}}}}
    ctx.m_baseline = baseline.CBaseline(data).for_install(composed)
    frame = layout.place(SCENE, composed.root(SCENE), ctx)
    (found,) = framecheck.recorded_findings(ctx, composed, SCENE, frame)
    assert found.check == "recorded" and found.message.startswith("Rows of ") and "computed 3" in found.message
    ctx.forget()
    assert framecheck.recorded_findings(ctx, composed, SCENE, frame) == []
