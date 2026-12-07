from tests.guiold.guioldfakes import node_of, played_dialog, window

from annotoolbox.guiold import sliders2070


def slider(tmp_path, props=""):
    body = window("SLIDER", "S", 100, 10, 200, 20, props)
    return node_of(played_dialog(tmp_path, body)[1], "S")


def test_a_value_runs_from_zero_to_the_resolution_and_starts_at_its_current_value(tmp_path):
    node = slider(tmp_path, "<RESOLUTION>50</RESOLUTION><CURRENTVALUE>20</CURRENTVALUE>")
    assert (sliders2070.maximum(node), sliders2070.initial(node)) == (50, 20)
    assert sliders2070.clamped(node, 80) == 50 and sliders2070.clamped(node, -3) == 0
    assert sliders2070.maximum(slider(tmp_path / "b")) == sliders2070.DEFAULT_RESOLUTION


def test_the_pointer_sets_the_value_along_the_slider_to_a_step(tmp_path):
    node = slider(tmp_path, "<RESOLUTION>100</RESOLUTION><STEPSIZE>5</STEPSIZE>")
    assert sliders2070.value_at(node, 100, 20) == 0
    assert sliders2070.value_at(node, 200, 20) == 50
    assert sliders2070.value_at(node, 203, 20) == 50  # the nearest multiple of the step
    assert sliders2070.value_at(node, 900, 20) == 100 and sliders2070.value_at(node, -50, 20) == 0


def test_a_vertical_slider_follows_the_pointer_up_and_down(tmp_path):
    node = slider(tmp_path, "<SLIDER_VERTICAL>1</SLIDER_VERTICAL><RESOLUTION>10</RESOLUTION>")
    assert sliders2070.is_vertical(node)
    assert sliders2070.value_at(node, 0, 20) == 5  # the middle of its height


def test_keys_step_by_the_step_and_the_page(tmp_path):
    node = slider(tmp_path, "<STEPSIZE>2</STEPSIZE><PAGESIZE>10</PAGESIZE>")
    assert sliders2070.stepped(node, 50, 1) == 52 and sliders2070.stepped(node, 50, -1, True) == 40
    assert sliders2070.stepped(node, 99, 1, True) == 100
    plain = slider(tmp_path / "b")
    assert sliders2070.stepped(plain, 5, 1, True) == 6  # no page size: one step


def test_the_wheel_is_for_sliders_that_enable_it(tmp_path):
    assert sliders2070.has_wheel(slider(tmp_path, "<SLIDER_ENABLE_WHEEL>1</SLIDER_ENABLE_WHEEL>"))
    assert not sliders2070.has_wheel(slider(tmp_path / "b"))
