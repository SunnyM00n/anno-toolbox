"""The particle editor's logic below its window: what adding and removing an emitter plans, which item the tree
selects again, the effects a model names, and the texts and flags a window shows."""

from __future__ import annotations

from tests.particleedit.particleeditfakes import (  # noqa: F401
    EFC,
    PARTICLE_HOUSE_PATH,
    RDP_PATH,
    tree117,
)
from tests.particleedit.particleeditfakes import particle_game as game  # noqa: F401

from annotoolbox.modelkit.modelscene import CScene, SPlacedEffect
from annotoolbox.particleedit import effectdoc, emitters, outline
from annotoolbox.particleedit.effectdoc import CEffectDoc


def test_an_emitter_added_like_the_current_one_selects_the_new_one(tree2070):
    effect = CEffectDoc.open(tree2070, "anno2070", EFC)
    change = emitters.planned_add(effect, "emitter/0/PEP")
    assert change.edit is not None and change.refusal == "" and change.wanted_key == "emitter/1"
    assert emitters.planned_add(effect, None).edit is not None  # nothing selected: the first is copied
    assert emitters.planned_add(effect, "header", like=0).wanted_key == "emitter/1"


def test_an_emitter_that_cannot_be_added_gives_the_reason_and_no_edit(tree117):  # noqa: F811
    effect = CEffectDoc.open(tree117, "anno117", RDP_PATH)  # baked: no emitters
    change = emitters.planned_add(effect, None)
    assert change.edit is None and change.refusal and change.wanted_key == ""


def test_the_last_emitter_is_never_removed_and_a_removal_selects_the_one_before(tree2070):
    effect = CEffectDoc.open(tree2070, "anno2070", EFC)
    only = emitters.planned_remove(effect, "emitter/0")
    assert only.edit is None and only.refusal  # an effect keeps one emitter at least
    effect.apply(emitters.planned_add(effect, "emitter/0").edit)
    effect.apply(emitters.planned_add(effect, "emitter/0").edit)
    change = emitters.planned_remove(effect, "emitter/2")
    assert change.edit is not None and change.wanted_key == "emitter/1"
    assert emitters.planned_remove(effect, "emitter/0").wanted_key == "emitter/0"  # never before the first
    assert emitters.planned_remove(effect, "header").edit is None  # no emitter is current: nothing to remove
    assert emitters.planned_remove(effect, None, 9).refusal


def test_a_donor_kind_is_planned_with_the_new_emitter_selected(tree2070):
    effect = CEffectDoc.open(tree2070, "anno2070", EFC)
    donor = emitters.SDonor("nothing", "data/graphics/effects/missing.efc", 0, effect.m_syntax)
    change = emitters.planned_donor(effect, donor)
    assert change.edit is None and change.refusal  # the donor file is not in the game


def test_the_tree_selects_the_kept_item_while_it_exists_else_the_first(tree2070):
    effect = CEffectDoc.open(tree2070, "anno2070", EFC)
    items = outline.outline(effect)
    assert outline.selection_key(items, None) == items[0].key
    assert outline.selection_key(items, "emitter/0") == "emitter/0"
    assert outline.selection_key(items, "emitter/7") == items[0].key
    assert outline.selection_key([], "emitter/0") is None


def test_the_effects_a_model_names_are_the_ones_the_game_has(tree117):  # noqa: F811
    assert effectdoc.effects_of_model(tree117, "anno117", PARTICLE_HOUSE_PATH) == [RDP_PATH]
    assert effectdoc.effects_of_model(tree117, "anno117", "data/base/none/none.cfg") == []


def test_an_effect_says_how_it_opened_and_what_its_history_allows(tree2070):
    effect = CEffectDoc.open(tree2070, "anno2070", EFC)
    assert effectdoc.opening_text(effect).endswith(EFC) or "fire" in effectdoc.opening_text(effect)
    assert effectdoc.can_undo_redo(effect) == (False, False) and effectdoc.model_bytes(effect) is None
    effect.apply(emitters.planned_add(effect, None).edit)
    assert effectdoc.can_undo_redo(effect) == (True, False)
    effect.m_undo.undo()
    assert effectdoc.can_undo_redo(effect) == (False, True)


def test_the_preview_is_the_effect_alone_or_its_model_with_the_effect_under_the_preview_name(tree117):  # noqa: F811
    effect = CEffectDoc.open(tree117, "anno117", RDP_PATH, PARTICLE_HOUSE_PATH)
    assert effectdoc.model_bytes(effect) == effect.m_model.doc.to_bytes()
    alone = effectdoc.preview_scene(effect, None, True)
    assert alone.m_effects[0].file == effect.preview_path()
    model = CScene("m", "anno117", m_effects=[SPlacedEffect("", RDP_PATH, alone.m_effects[0].matrix)])
    shown = effectdoc.preview_scene(effect, model, True)
    assert shown.m_effects[0].file == effect.preview_path() and shown.m_game == "anno117"
    assert effectdoc.preview_scene(effect, model, False).m_effects[0].file == effect.preview_path()  # alone again
    assert model.m_effects[0].file == RDP_PATH  # the model's own scene is not changed
