"""Notifications and progress (suite/widgets/notify): the notes' rules, the InfoBars they make and the task slot's
thresholds."""

import pytest

from annotoolbox.suite.widgets import notify

pytestmark = pytest.mark.usefixtures("qt")  # the one QApplication (tests/conftest.py)


def test_a_note_of_the_same_key_replaces_the_earlier_one_and_the_most_severe_is_first():
    notices = notify.CNotices()
    notices.post(notify.SNote("a", "info", "first"))
    notices.post(notify.SNote("b", "error", "broken"))
    notices.post(notify.SNote("a", "warning", "second"))
    assert [(note.key, note.text) for note in notices.bars()] == [("b", "broken"), ("a", "second")]
    assert [note.text for note in notices.history()] == ["first", "broken", "second"]  # the history keeps all


def test_an_unknown_severity_is_refused():
    with pytest.raises(ValueError, match="severity"):
        notify.SNote("a", "loud", "text")


def test_a_transient_line_is_said_once_and_kept_only_in_the_history():
    notices = notify.CNotices()
    said: list[str] = []
    notices.said.connect(said.append)
    notices.say("Saved")
    assert said == ["Saved"] and notices.bars() == [] and notices.history()[0].text == "Saved"


def test_the_history_is_capped():
    notices = notify.CNotices()
    for number in range(notify.HISTORY_MAX + 10):
        notices.say(str(number))
    assert len(notices.history()) == notify.HISTORY_MAX and notices.history()[-1].text == str(notify.HISTORY_MAX + 9)


def test_the_region_shows_the_notes_and_goes_when_they_are_dismissed():
    notices = notify.CNotices()
    region = notify.CInfoBarRegion(notices)
    assert region.isHidden()
    called: list[int] = []
    notices.post(
        notify.SNote("restart", "warning", "Restart to apply", "the theme", "Restart", lambda: called.append(1))
    )
    assert not region.isHidden() and len(region.m_shown) == 1
    bar = region.m_shown[0]
    bar.m_action.click()
    assert called == [1]
    bar.m_details.click()
    assert not bar.m_detail.isHidden() and bar.m_detail.text() == "the theme"
    bar.m_details.click()
    assert bar.m_detail.isHidden()
    bar.m_close.click()
    assert region.isHidden() and notices.bars() == []


def test_a_note_without_an_action_or_detail_has_only_the_dismiss_button():
    bar = notify.CInfoBar(notify.SNote("k", "info", "Hello"))
    assert not hasattr(bar, "m_action") and not hasattr(bar, "m_details") and bar.accessibleName() == "Hello"


def test_a_job_shows_after_a_second_and_offers_stop_after_five_and_stop_calls_it():
    now = [100.0]
    tasks = notify.CTasks(clock=lambda: now[0])
    slot = notify.CTaskSlot(tasks)
    stopped: list[int] = []
    task = tasks.begin("Building", stop=lambda: stopped.append(1))
    assert slot.isHidden()  # too short to show
    now[0] += notify.IN_PLACE_S
    slot.refresh()
    assert not slot.isHidden() and slot.m_label.text() == "Building" and slot.m_stop.isHidden()
    now[0] += notify.STOP_S
    slot.refresh()
    assert not slot.m_stop.isHidden()
    slot.m_stop.click()
    assert stopped == [1]
    tasks.update(task, fraction=2.0)  # clamped
    assert tasks.active()[0].fraction == 1.0
    tasks.end(task)
    assert slot.isHidden() and not slot.m_timer.isActive()


def test_a_job_that_cannot_be_stopped_never_offers_stop_and_an_unknown_id_is_ignored():
    now = [0.0]
    tasks = notify.CTasks(clock=lambda: now[0])
    slot = notify.CTaskSlot(tasks)
    tasks.begin("Reading")
    now[0] = 60.0
    slot.refresh()
    assert not slot.isHidden() and slot.m_stop.isHidden()
    tasks.update(999, fraction=0.5)
    tasks.end(999)
    assert len(tasks.active()) == 1


def test_a_job_can_show_at_once_carry_a_second_button_and_drop_its_measure():
    now = [0.0]
    tasks = notify.CTasks(clock=lambda: now[0])
    slot = notify.CTaskSlot(tasks)
    done: list[int] = []
    task = tasks.begin("Compiling", in_place_s=0.0, extra=("Pause", lambda: done.append(1)), tip="shader x")
    assert not slot.isHidden() and slot.m_extra.text() == "Pause" and slot.m_bar.toolTip() == "shader x"
    slot.m_extra.click()
    assert done == [1]
    tasks.update(task, 0.5)
    assert tasks.active()[0].fraction == 0.5
    tasks.update(task, text="Still")  # left out: the measure stays
    assert tasks.active()[0].fraction == 0.5 and slot.m_label.text() == "Still"
    tasks.update(task, None)  # None: no measure
    assert tasks.active()[0].fraction is None and slot.m_bar.maximum() == 0


def test_the_output_panel_lists_the_history_and_follows_new_notes():
    notices = notify.CNotices()
    panel = notify.COutputPanel(notices)
    notices.say("Saved")
    notices.post(notify.SNote("k", "error", "Build failed", "no space"))
    assert panel.toPlainText().splitlines() == ["[info] Saved", "[error] Build failed - no space"]
