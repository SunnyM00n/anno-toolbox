"""The measured values of placing: the FixedToParent root, editor-hidden layers and resets (docs/ui/117/layout.md,
"Measured, open"). Stacks, backgrounds, sizes, loaders and bindings follow the
game's rules since 2026-12-08 and have no record. ``ENTRIES`` is read through ``measured.value``.
"""

from __future__ import annotations

from .record import SMeasured

ENTRIES: tuple[SMeasured, ...] = (
    SMeasured("layout.fixed_to_parent_ignores_window", True, False,
              "one running scene: optionsscene's Close button", "2026-12-01",
              "what FixedToParent divides by at the root of a placed file (open)"),
    SMeasured("layout.editor_hidden_starts_hidden", True, False,
              "the running game: 425 visibilities differing against 530", "2026-12-04",
              "whether a file's IsHidden starts a layer hidden at all (open; chosen by score)"),
    SMeasured("layout.reset_before_its_animation_skipped", True, False,
              "one scene: the province setup", "2026-12-05",
              "what applies a reset whose animation nothing starts (open)"),
)  # fmt: skip
