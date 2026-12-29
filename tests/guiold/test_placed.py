"""What the painter draws (``placed``): a scroll box shows what it holds inside it, and a click on its border picks
the box, not what the drawing cuts away there."""

from __future__ import annotations

from tests.guiold.guioldfakes import pick_at, placed_nodes

from annotoolbox.guiold import files, scene


def test_a_scroll_box_shows_what_it_holds_inside_it_only(tmp_path):
    nodes = placed_nodes(
        tmp_path,
        """<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>
<SCROLLBOX><PATHID>LIST</PATHID><EXTENT><WIDTH>100</WIDTH><HEIGHT>50</HEIGHT></EXTENT>
<PANEL><PATHID>LONG</PATHID><EXTENT><WIDTH>100</WIDTH><HEIGHT>200</HEIGHT></EXTENT></PANEL></SCROLLBOX></FRAME>""",
    )
    root = nodes["F"]
    assert pick_at(root, 50, 20) is nodes["LONG"] and pick_at(root, 50, 120) is root  # below the box: not what it holds


def test_a_click_on_a_scroll_boxs_border_picks_the_box_not_what_is_cut_away_there():
    """The drawing cuts what a scroll box holds to its client area; a click there must not select it either."""
    kid = scene.SNode(scene.SWidget("PANEL", "", None, []), {}, (0.0, 0.0, 100.0, 200.0))
    look = files.SLook("frame", 1, 1, (), offsets=(0, 10, 0, 10))
    box = scene.SNode(scene.SWidget("SCROLLBOX", "", None, []), {}, (0.0, 0.0, 100.0, 50.0), look=look, children=[kid])
    assert pick_at(box, 50, 5) is box and pick_at(box, 50, 45) is box and pick_at(box, 50, 25) is kid
