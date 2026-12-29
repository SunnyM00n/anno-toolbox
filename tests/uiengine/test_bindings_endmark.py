"""The "no end" marker of a binding's sources (``fileinfo.NO_END``, 17 of 117's files hold it): taking an end out or
putting one in moves every real index and leaves the marker alone, and the build rules do not take it for an end."""

from tests.ui.uifakes import SCHEMA, UI_VERSIONS
from tests.uiengine.buildfakes import A, file_of

from annotoolbox.formats import phoenixedit, phoenixfields, phoenixread
from annotoolbox.uiengine import bindings, buildrules, operators
from annotoolbox.uiengine.fileinfo import NO_END

EVENT_ASSIGN = "a3de9f56"
VISIBLE = phoenixedit.BUILTIN["Visible"]


def marked() -> tuple[dict, bindings.CEditor]:
    """A file of two bindings; the second runs EventAssign over a real end and the marker."""
    data = file_of(
        A, lambda wf, node: (wf.bind(wf.own("Width"), wf.own("Out")), wf.bind(wf.own("Count"), wf.own("Count")))
    )
    root = phoenixread.load(data, SCHEMA).m_root
    editor = bindings.CEditor(root, lambda kind: phoenixedit.new_object(SCHEMA, kind, versions=UI_VERSIONS))
    second = bindings.objects(root, bindings.BINDINGS)[1]
    sources = [*phoenixfields.get(second, bindings.SOURCES), NO_END]
    phoenixfields.set_value(second, bindings.SOURCES, sources)
    editor.set_operator(second, EVENT_ASSIGN)
    return root, editor


def sources_of(root: dict) -> list[list[int]]:
    return [phoenixfields.get(b, bindings.SOURCES) for b in bindings.objects(root, bindings.BINDINGS)]


def refusals(root: dict) -> list:
    return [row for row in buildrules.check_root("page", root) if row.is_refusal]


def test_the_file_with_the_marker_passes_the_strict_rules():
    root, _ = marked()
    assert refusals(root) == []


def test_removing_a_binding_moves_the_ends_and_leaves_the_marker():
    root, editor = marked()
    editor.remove(bindings.objects(root, bindings.BINDINGS)[0])
    (sources,) = sources_of(root)
    assert sources[-1] == NO_END and max(sources[:-1]) < 0xFFFF
    assert refusals(root) == []


def test_adding_a_binding_that_makes_a_new_end_leaves_the_marker_and_does_not_fail():
    root, editor = marked()
    editor.add(
        [bindings.SEndSpec("own", name="Count")], [bindings.SEndSpec("path", None, (VISIBLE,))], operators.ASSIGN
    )
    assert sources_of(root)[1][-1] == NO_END
    assert refusals(root) == []


def test_a_finding_is_kept_by_rule_and_object_not_by_the_counts_in_its_message():
    first = buildrules.SBuildFinding(4, "page", "binding end 9 outside the file's 8 ends", subject="end outside")
    again = buildrules.SBuildFinding(4, "page", "binding end 9 outside the file's 7 ends", subject="end outside")
    assert first.key == again.key and first.line() != again.line()


def test_an_operator_whose_range_the_files_do_not_hold_is_a_note_and_a_measured_one_is_fatal():
    def row_for(op: str):
        root, editor = marked()
        second = bindings.objects(root, bindings.BINDINGS)[1]
        editor.set_operator(second, op)  # two sources and a marker: three inputs
        return [r for r in buildrules.check_root("page", root) if r.tag == "B3"]

    (note,) = row_for("13ffffc1")  # Delta: no shipped file uses it, its range is a guess
    assert not operators.OPERATORS["13ffffc1"].is_range_known and not note.is_refusal and not note.is_fatal
    assert row_for("c346a1bd")[0].is_fatal  # Assign: its range is known, one input
