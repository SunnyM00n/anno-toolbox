"""Which of a placing's bindings fire as the scene opens, and so which Animators of its instances have run.

``COpeningEvents(scope)`` is the entry (``scope.CScope.m_opening``): ``fires`` for one binding, ``is_started`` and
``has_run`` for an instance's Animator. The rules: docs/ui/117/layout.md "Values the game gives at run time".
"""

from __future__ import annotations

from . import animationrun, bindings, operators
from .scopevalues import ADDED, ANIM_GO, FIRES_DEPTH, truthy


class COpeningEvents:
    """The scene's opening followed through one scope's bindings (``m_scope``, a ``scope.CScope``)."""

    def __init__(self, scope) -> None:
        self.m_scope = scope
        self._m_starts: dict | None = None  # (child, animator) -> the bindings that start it
        self._m_writers: dict[int, list[bindings.SBinding]] | None = None  # own property -> the bindings writing it

    def is_started(self, target: str, path: tuple[int, ...]) -> bool:
        """In the design view, whether the ``Animator`` of an instance (``path``: its component, then the property
        read) has run: one a binding starts at the scene's opening has where that binding fires then (``fires``: a
        tab's text shows on the selected tab only, the icon-text gap opens there only), one whose start is not known
        has (layout.md "Values the game gives at run time")."""
        is_seen = False
        for binding in self.m_scope.m_graph.bindings:
            for target_end in binding.targets:
                if (
                    target_end.kind == "path"
                    and self.m_scope.target_of(target_end) == target
                    and target_end.ids == [path[0], ANIM_GO]
                ):
                    fired = self.fires(binding, FIRES_DEPTH)
                    if fired:
                        return True
                    is_seen = is_seen or fired is not None
        return not is_seen

    def has_run(self, target: str, comp: int) -> bool:
        """Whether the scene's opening starts the animation ``comp`` of the child ``target`` (``fires``)."""
        if self._m_starts is None:  # the bindings that start each child's animation, found once
            self._m_starts = {}
            for binding in self.m_scope.m_graph.bindings:
                for end in binding.targets:
                    if len(end.ids) == 2 and end.ids[1] == ANIM_GO:
                        self._m_starts.setdefault((self.m_scope.target_of(end), end.ids[0]), []).append(binding)
        return any(self.fires(binding, FIRES_DEPTH) is True for binding in self._m_starts.get((target, comp), ()))

    def fires(self, binding: bindings.SBinding, depth: int) -> bool | None:
        """Whether a binding's event fires as the scene opens: from ``AddedToScene``, or from a change of a flag to
        true (``FalseToTrueChange``: where the flag is on), passed on by ``Assign`` and gated by ``IfTrueAssign`` /
        ``IfFalseAssign``. None where the preview cannot tell (a hover, a click)."""
        name = getattr(operators.OPERATORS.get(binding.operator), "name", "")
        if not binding.sources or depth <= 0:
            return None
        if name == "FalseToTrueChange":
            return truthy(self.m_scope.read(binding.sources[0]))
        if name not in ("Assign", "IfTrueAssign", "IfFalseAssign"):
            return None
        fired = self._source_fires(binding.sources[0], depth - 1)
        if fired and name != "Assign":
            if len(binding.sources) <= 1:
                return None
            return truthy(self.m_scope.read(binding.sources[1])) == (name == "IfTrueAssign")
        return fired

    def _source_fires(self, end: bindings.SEnd, depth: int) -> bool | None:
        """``fires`` of what a source end reads: the scene's opening, or an own property the file's bindings write."""
        if end.kind == "path" and end.ids == [ADDED]:
            return True
        uid = self.m_scope.own_end(end)
        if uid is None:
            return None
        if animationrun.is_event_input(self.m_scope, uid):  # fired into this file by the one that places it
            return True
        found = [self.fires(binding, depth) for binding in self._writers().get(uid, ())]
        return True if any(found) else (False if found and all(outcome is False for outcome in found) else None)

    def _writers(self) -> dict[int, list[bindings.SBinding]]:
        if self._m_writers is None:
            self._m_writers = {}
            for binding in self.m_scope.m_graph.bindings:
                for uid in dict.fromkeys(self.m_scope.own_end(end) for end in binding.targets):
                    if uid is not None:
                        self._m_writers.setdefault(uid, []).append(binding)
        return self._m_writers
