from tests.guiold.guioldfakes import node_of, played_dialog, window

from annotoolbox.guiold import input2070


def test_the_topmost_child_takes_the_mouse_before_its_parent(tmp_path):
    inner = window("BUTTON", "INNER", 0, 0, 50, 50)
    body = window("BUTTON", "LOW", 0, 0, 100, 100) + window("PANEL", "HIGH", 20, 20, 100, 100, inner)
    root = played_dialog(tmp_path, body)[1]
    assert input2070.hit(root, 25, 25).name == "INNER"  # a child of the panel drawn last
    assert input2070.hit(root, 90, 90).name == "HIGH"
    assert input2070.hit(root, 10, 10).name == "LOW"
    assert input2070.hit(root, 399, 299).name == "F"
    assert input2070.hit(root, 500, 500) is None


def test_a_transparent_widget_and_a_faded_one_let_the_mouse_pass(tmp_path):
    body = (
        window("BUTTON", "UNDER", 0, 0, 100, 100)
        + window("PANEL", "GLASS", 0, 0, 100, 100, "<TRANSPARENT>1</TRANSPARENT>")
        + window("PANEL", "GONE", 0, 0, 100, 100, "<ALPHA>0.0005</ALPHA>")
    )
    assert input2070.hit(played_dialog(tmp_path, body)[1], 50, 50).name == "UNDER"


def test_a_child_is_offered_only_inside_its_parent_and_a_transparent_parent_still_offers_its_children(tmp_path):
    child = window("BUTTON", "OUT", 60, 0, 40, 40, "<CLIPPINGDISABLED>1</CLIPPINGDISABLED>")
    body = window(
        "PANEL", "BOX", 0, 0, 50, 50, "<TRANSPARENT>1</TRANSPARENT>" + child + window("BUTTON", "IN", 0, 0, 20, 20)
    )
    root = played_dialog(tmp_path, body)[1]
    assert input2070.hit(root, 5, 5).name == "IN"
    assert input2070.hit(root, 70, 5).name == "F"  # outside the parent's rectangle
    assert input2070.hit(root, 30, 30).name == "F"  # on the transparent parent itself


def test_drag_sources_zones_and_the_threshold(tmp_path):
    body = (
        window("DRAG", "SOURCE", 0, 0, 20, 20, "<DNDSTARTTHRESHOLD>64</DNDSTARTTHRESHOLD>")
        + window("DRAG", "OFF", 0, 30, 20, 20, "<ENABLEDND>0</ENABLEDND>")
        + window("DROPZONE", "ZONE", 100, 0, 50, 50, "<ACCEPTDNDTYPES>Ware_Ship</ACCEPTDNDTYPES>")
        + window("BOXLAYOUT", "NUMBERED", 100, 60, 50, 50, "<ACCEPTDNDTYPE>2</ACCEPTDNDTYPE>")
        + window("PANEL", "PLAIN", 200, 0, 50, 50, "<ACCEPTDNDTYPE>0</ACCEPTDNDTYPE>")
    )
    root = played_dialog(tmp_path, body)[1]
    assert input2070.is_drag_source(node_of(root, "SOURCE")) and not input2070.is_drag_source(node_of(root, "OFF"))
    assert input2070.drag_threshold(node_of(root, "SOURCE")) == 64
    assert input2070.drag_threshold(node_of(root, "OFF")) == 15
    zones = input2070.drop_zones(root)
    assert [zone.name for zone in zones] == ["ZONE", "NUMBERED"]
    assert input2070.zone_at(zones, 110, 10).name == "ZONE" and input2070.zone_at(zones, 5, 5) is None
