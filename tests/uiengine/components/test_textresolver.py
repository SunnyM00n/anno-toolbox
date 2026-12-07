"""The ``TextResolver`` component: the game's line for the id it is given."""

from __future__ import annotations

from types import SimpleNamespace

from tests.uiengine.components.componentfakes import view_of

from annotoolbox.uiengine.components import lookup, textresolver

LINES = {"A01E C964 93B9 7CF4": "{Key} Pin infotip", "A03F F1BD F676 31BF": "{Key} Unpin infotip"}
FILES = SimpleNamespace(text_of=lambda loca, _language: LINES.get(loca))


def test_the_result_is_the_text_of_the_line_the_id_names():
    view = view_of("b5dc670a", writes={textresolver.TEXT_GUID: "A03F F1BD F676 31BF"}, files=FILES)
    assert textresolver.result(view) == "{Key} Unpin infotip"


def test_the_stored_id_gives_the_text_until_a_binding_writes_another():
    stored = view_of("b5dc670a", stored={textresolver.TEXT_GUID: "A01E C964 93B9 7CF4"}, files=FILES)
    assert textresolver.result(stored) == "{Key} Pin infotip"


def test_an_empty_or_unknown_id_keeps_the_declared_empty_text():
    assert textresolver.result(view_of("b5dc670a", files=FILES)) is None
    unknown = view_of("b5dc670a", writes={textresolver.TEXT_GUID: "A000 0000 0000 0001"}, files=FILES)
    assert textresolver.result(unknown) is None


def test_the_engine_reads_the_component_through_its_registration():
    assert textresolver.KIND is lookup.KINDS[textresolver.TEXT_RESOLVER_GUID]
    assert textresolver.RESULT in lookup.KINDS["b5dc670a"].outputs
