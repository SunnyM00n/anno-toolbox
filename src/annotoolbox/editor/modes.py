"""What the island editor's tools and modes are, and which a game's island offers (plain rules, no Qt).

``TOOLS`` and ``BRUSHES`` are the view's tools; ``modes_of`` says which of them an opened island offers and how it is
saved and built; ``game_tools`` the union over games; ``available`` whether a command is enabled in the editor's
state; ``palette_action``, ``tool_action`` and ``mode_of`` map a tool to its palette button, its variant's button and
its editing mode.
"""

from __future__ import annotations

from ..infra.i18n import N_

TOOLS = ("select", "height", "paint", "water", "forest", "place", "blocker", "spray", "active", "surf")
BRUSHES = ("height", "paint", "forest", "blocker", "spray", "active", "surf")
TOOL_LETTERS = {
    "select": "S", "height": "H", "paint": "P", "water": "L", "forest": "T",
    "blocker": "B", "place": "A", "spray": "O", "active": "G", "surf": "U",
}  # fmt: skip  # the key that picks each tool while the view has the focus (the palette's tool tips show it)

MODES = {
    "none": N_("islands.no_island"),
    "view": N_("islands.view_only"),
    "object": N_("islands.object_mode"),
    "terrain": N_("islands.terrain_mode"),
    "path": N_("islands.path_mode"),
}


NO_TOOLS = {
    "anno117": {"blocker"},
    "anno2070": {"active", "surf"},
    "anno1404": {"forest", "active", "surf"},  # trees are objects: the spray places them
    "anno1701": {"forest", "blocker", "active", "surf"},
    "anno1800": {"forest", "blocker"},
    "anno2205": {"forest", "blocker", "active", "surf"},  # trees are props; no active map or surf in a session map
    "built": {"blocker", "active", "surf"},
    "file": {"blocker", "active", "surf"},
}
OTHER_NO_TOOLS = {"water", "forest", "place", "blocker", "spray", "active", "surf"}  # an island of another game


def game_tools(games: tuple[str, ...] | None) -> set[str]:
    """The tools any island of these games (None: all) offers."""
    kinds = games or tuple(NO_TOOLS)
    return set().union(*(set(TOOLS) - NO_TOOLS.get(k, OTHER_NO_TOOLS) for k in kinds))


def modes_of(island_info: dict, island: dict) -> dict:
    """What an opened island (``editorapp.CApp.island``) may do: its tools and how it is saved and built."""
    kind = str(island_info.get("kind") or "")
    tools = set(TOOLS) - NO_TOOLS.get(kind, OTHER_NO_TOOLS)
    if not island_info.get("editable", True):
        tools = {"select"}
    game = island.get("game_name") or ("Anno 2070" if island.get("mode") == "2070" else "Anno 117")
    return {
        "tools": tools,
        "game": game,
        "buildable": island_info.get("buildable", kind in ("built", "anno117", "anno2070")),
    }


def available(requirement: str, state: dict) -> bool:
    """Whether an item with that ``need`` is enabled in the editor's ``state`` (``CIslandDoc.state``)."""
    if not requirement:
        return True
    if not state.get("island"):
        return False
    if requirement == "island":
        return True
    if requirement in TOOLS:
        return requirement in state.get("tools", ())
    return bool(state.get(requirement))


def palette_action(tool: str) -> str:
    """The palette button of a view tool."""
    return f"pick_{tool}"


def tool_action(tool: str, brush: dict) -> str | None:
    """The tool-options button of the view's tool variant (the height brush by its mode, the forest by plant or clear);
    None for a tool that has none (Select, Place, Paint, Spray, Rivers and lakes)."""
    if tool == "height":
        return f"tool_{brush['mode']}"
    if tool == "forest":
        return "tool_plant" if brush["plant"] else "tool_clear"
    if tool == "blocker":
        return "tool_block" if brush["plant"] else "tool_free"
    if tool == "active":
        if brush.get("grid") in ("environment", "areakind", "tint"):
            return {"environment": "tool_zone", "areakind": "tool_areakind", "tint": "tool_tint"}[brush["grid"]]
        kind = brush.get("grid") if brush.get("grid") in ("ford", "area", "herd") else "cell"
        return f"tool_{kind}_{'on' if brush['plant'] else 'off'}"
    if tool == "surf":
        return "tool_surf_on" if brush["plant"] else "tool_surf_off"
    return None


def mode_of(tool: str | None, is_read_only: bool = False) -> str:
    """The editing mode a tool belongs to (a key of ``MODES`` and ``suite.look.theme.MODE_COLORS``)."""
    if tool is None:
        return "none"
    if is_read_only:
        return "view"
    return {
        "height": "terrain",
        "paint": "terrain",
        "water": "path",
        "blocker": "path",
        "active": "path",
        "surf": "terrain",
    }.get(tool, "object")
