"""The status of a text in a translation (untranslated, translated, changed, outdated, new), their display names and the
marker an imported "needs review" translation carries: the text editor and the translation file formats share them."""

from __future__ import annotations

from ...infra.i18n import N_

REVIEW = "\x00needs review"  # the source an imported "needs review" translation claims to have been written against

UNTRANSLATED, TRANSLATED, CHANGED, OUTDATED, NEW = "untranslated", "translated", "changed", "outdated", "new"
STATUSES = (UNTRANSLATED, OUTDATED, CHANGED, NEW, TRANSLATED)
STATUS_NAMES = {
    UNTRANSLATED: N_("texts.untranslated"),
    TRANSLATED: N_("texts.translated"),
    CHANGED: N_("common.changed"),
    OUTDATED: N_("texts.outdated"),
    NEW: N_("assets.new"),
}
