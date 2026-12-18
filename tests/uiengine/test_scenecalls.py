"""The scene's show and hide calls (``animationrun.read_call``): what each starts, how long it runs, and whether the file
answers it (``ShowCompleted``, ``HideCompleted``); a hide that never answers is the one to report."""

from __future__ import annotations

import uuid

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import root_node

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.uiengine import animationclock, animationrun

OBJECT = 0x1242AD46  # the scene's animation object
SHOW_ID, HIDE_ID, SHOWN, HIDDEN = 0x29D43DA4, 0x254FE1B9, 0x2B7D6C09, 0x20169AC5
COMPLETED = phoenixedit.BUILTIN_ANIMATION["Completed"]


def _clip(name: str, seconds: float) -> dict:
    anim = phoenixedit.new_object(
        SCHEMA, "b03e911f", guid=uuid.uuid5(uuid.NAMESPACE_URL, f"call-{name}").bytes_le, versions=VERSIONS
    )
    phoenixedit.set_name(anim, name)
    phoenixedit.set_field(anim, "FrameRate", 60)
    phoenixedit.set_field(anim, "Duration", int(seconds * 60))
    return anim


def _on(wf, anim: dict, uid: int) -> tuple:
    """An end on ``anim``'s action or event ``uid`` (its own data object)."""
    end = wf.end(2, [uid])
    item = phoenixedit.objects(wf.m_data_objects[-1], "15a30137")[0]
    phoenixedit.set_raw(item, "b25f63de", phoenix.ref_bytes(phoenixedit.INSTANCE_REF, anim["guid"]))
    wf._m_data_object_index.pop(2)
    return end


def _file(*, shows: bool, is_hidden_answered: bool) -> dict:
    root = root_node(str(uuid.uuid5(uuid.NAMESPACE_URL, "calls")))
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    entrance, exit_ = _clip("In", 1.0), _clip("Out", 0.5)
    if shows:
        wf.bind(wf.end(None, [OBJECT, SHOW_ID]), _on(wf, entrance, animationclock.START))
        wf.bind(_on(wf, entrance, COMPLETED), wf.end(None, [OBJECT, SHOWN]))
        wf.bind(wf.end(None, [OBJECT, HIDE_ID]), _on(wf, exit_, animationclock.START))
        if is_hidden_answered:
            wf.bind(_on(wf, exit_, COMPLETED), wf.end(None, [OBJECT, HIDDEN]))
    phoenixedit.set_objects(root, "AnimationInstances", [entrance, exit_])
    wf.finish("calls")
    return root


def test_a_show_that_starts_an_animation_and_answers_from_its_end_is_read_whole():
    call = animationrun.read_call(_file(shows=True, is_hidden_answered=True), animationrun.SHOW)
    assert call.is_bound and call.is_answered and call.animation[1] == 1.0


def test_a_hide_whose_animation_never_reaches_the_answer_is_not_answered():
    call = animationrun.read_call(_file(shows=True, is_hidden_answered=False), animationrun.HIDE)
    assert call.is_bound and not call.is_answered and call.animation[1] == 0.5
    assert animationrun.read_call(_file(shows=True, is_hidden_answered=True), animationrun.HIDE).is_answered


def test_a_file_that_reacts_to_neither_call_is_not_bound():
    call = animationrun.read_call(_file(shows=False, is_hidden_answered=False), animationrun.HIDE)
    assert not call.is_bound and not call.is_answered and call.animation is None
