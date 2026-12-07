"""Stand-ins for the computed components' tests: a widget carrying components, and as much of a scope as a component
view reads."""

from __future__ import annotations

from types import SimpleNamespace

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import image_node

from annotoolbox.formats import phoenixedit
from annotoolbox.uiengine.components.core import SComponentView

UID = 0x71000010


def template(guid8: str) -> str:
    return f"{guid8}-0000-4000-8000-000000000000"


def with_components(node: dict, *components: tuple[str, int]) -> dict:
    """``node`` with a component of each (template GUID's first part, component id)."""
    found = [phoenixedit.component(SCHEMA, template(guid8), guid8, uid, VERSIONS) for guid8, uid in components]
    phoenixedit.set_objects(node, "Components", found)
    return node


def fake_scope(stored: dict | None = None, writes: dict | None = None, files=None) -> SimpleNamespace:
    """A scope whose instances store ``stored`` (component paths) and were written ``writes`` (target -> paths)."""
    ctx = SimpleNamespace(
        values=lambda _node: stored or {}, root=lambda _key: None, m_files=files, m_language="english"
    )
    return SimpleNamespace(m_ctx=ctx, m_writes=writes or {}, m_given={}, m_by_node={}, m_root={})


def view_of(guid8: str, stored: dict | None = None, writes: dict | None = None, node: dict | None = None, files=None):
    """One component view of kind ``guid8`` on a picture (instance "target"): ``stored`` and ``writes`` by property
    id."""
    node = with_components(node or image_node("Picture"), (guid8, UID))
    by_path = {(UID, uid): value for uid, value in (stored or {}).items()}
    written = {"target": {(UID, uid) if uid < 0x80000000 else (uid,): v for uid, v in (writes or {}).items()}}
    return SComponentView(fake_scope(by_path, written, files), "target", node, UID)
