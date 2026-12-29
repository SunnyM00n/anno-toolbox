"""Props in an island's render data: appending to the ``PropGrid`` (model files and one instance per prop), and the
layer the game files a prop under.

``append_props`` is the entry; the island editor adds props with it, and so does the island build. ``prop_layer``
says which of the game's prop layers a model file lands in.
"""

from __future__ import annotations

import math
import re
import struct
from pathlib import Path

from ..formats import filedb

# The game names a prop's category by the first of these words its model path holds (lower case, "/"); the empty
# slot is never matched. Clearing under roads and buildings works by layer (island-build "Prop layers").
PATH_CATEGORIES = (
    "default",
    "marshveg",
    "grass",
    "bushes",
    "trees",
    "",
    "rocks",
    "quay",
    "water",
    "detail",
    "units",
    "portrait",
    "world_map",
    "mud_decal",
)
NO_LAYER_FLAG = 1 << 28  # RenderPropertyFlags bit: no clearing ever reaches the prop (rocks and cliffs carry it)


def path_category(path: str) -> str:
    """The category word of a model path (``"grass"``, ``"trees"``, ...), ``""`` when it holds none of them."""
    key = path.lower().replace("\\", "/")
    return next((word for word in PATH_CATEGORIES if word and word in key), "")


def prop_layer(path: str, render_flags: int = 0) -> str:
    """The layer a prop of this model is cleared in: ``"grass"``, ``"trees"``, ``"other"`` (every other category,
    bushes and rocks included), or ``"none"`` when its flags keep every clearing away."""
    if render_flags & NO_LAYER_FLAG:
        return "none"
    word = path_category(path)
    return word if word in ("grass", "trees") else "other"


def _quaternion(turn) -> tuple[float, float, float, float]:
    if isinstance(turn, tuple):
        return turn
    return (0.0, math.sin(turn / 2), 0.0, math.cos(turn / 2))


def box_centre(position, turn, scale, centre=(0.0, 0.0, 0.0)) -> tuple[float, float, float]:
    """The world centre of a model's box: the cfg's ``centre`` scaled by the prop's ``scale``, turned by its ``turn``
    (as ``append_props`` takes it) and set at ``position``. The game files a prop by the grid cell of this point. The
    order (scale, then turn) is [I]."""
    scale_x, scale_y, scale_z = scale if isinstance(scale, tuple) else (scale, scale, scale)
    x, y, z, w = _quaternion(turn)
    length = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    x, y, z, w = x / length, y / length, z / length, w / length
    local = (centre[0] * scale_x, centre[1] * scale_y, centre[2] * scale_z)
    rows = (
        (1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
        (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
        (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)),
    )
    return tuple(position[axis] + sum(row[k] * local[k] for k in range(3)) for axis, row in enumerate(rows))  # type: ignore[return-value]


def cfg_centre(path) -> tuple[float, float, float] | None:
    """The ``Center`` of a model config (a file path), None when the file or the tags are missing."""
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    found = [re.search(rf"<Center\.{axis}>([^<]*)</Center\.{axis}>", text) for axis in "xyz"]
    if not all(found):
        return None
    try:
        return tuple(float(match.group(1)) for match in found if match)  # type: ignore[return-value]
    except ValueError:
        return None


def off_grid_props(size: float, items, centres=None) -> list[str]:
    """The props of ``items`` (as ``append_props`` takes them) whose box centre lies outside the island grid
    [0, ``size``) on x or z, one line each: the cfg, the box centre and the position. The game files a prop by that
    point's grid cell and a negative cell stalls the load for minutes; a prop is only reported, never left out.
    ``centres``: cfg -> the box's centre in the model, else the origin."""
    found = []
    for cfg, position, turn, scale, *_ in items:
        centre = (centres(cfg) if centres else None) or (0.0, 0.0, 0.0)
        at = box_centre(position, turn, scale, centre)
        if not all(math.isfinite(value) and 0 <= value < size for value in (at[0], at[2])):
            found.append(
                f"{cfg}: box centre ({at[0]:.1f}, {at[2]:.1f}) of a prop at ({position[0]:.1f}, {position[2]:.1f})"
            )
    return found


def turn_in_square(x: float, z: float, size: float, quarter_turns: int) -> tuple[float, float]:
    """A point of an island's square [0, ``size``) turned by ``quarter_turns`` quarter turns within the same square."""
    for _ in range(quarter_turns % 4):
        x, z = size - z, x
    return x, z


def session_cell(at, size, origin, quarter_turns, cell_size, turn=turn_in_square, row_axis=1) -> tuple[int, int]:
    """The grid cell (column, row) the game files a prop under in the session: the box centre ``at`` (x, y, z, island
    tiles) turned by the island's placement (``turn(x, z, size, quarter_turns)``) and moved to ``origin`` (x, z), then
    divided by ``cell_size`` and cut towards zero. ``row_axis``: 1 takes the row from the turned z, 0 from x (the
    columns from the other). The turn convention, the axis and the cell size are the caller's to pass in."""
    turned = turn(at[0], at[2], size, quarter_turns)
    session = (origin[0] + turned[0], origin[1] + turned[1])
    return int(session[1 - row_axis] / cell_size), int(session[row_axis] / cell_size)


def append_props(builder, items, centres=None) -> int:
    """Add props to the island's ``PropGrid``, keeping what is already in it; returns how many were added.

    ``items``: the prop's cfg (a game path), its position in world units, its turn in radians and
    its scale - one number, or (x, y, z) where a prop is stretched along one axis only, as a
    waterfall is to reach from its lip to the pool - and, optionally, its tint (r, g, b, a; white by default).
    A waterfall, a rainbow, a fire or a light is a prop like any other. No prop is left out: one whose box centre
    lies off the island's grid (``off_grid_props``; ``centres`` gives the boxes) is listed in the builder's report
    under ``props off the grid``."""
    prop_grid = builder.rd3d.path("PropGrid")
    names = prop_grid.find("FileNames") if prop_grid is not None else None
    instances = prop_grid.find("Instances") if prop_grid is not None else None
    items = list(items)
    size = getattr(builder, "size", None)
    report = getattr(builder, "report", None)
    if size is not None and report is not None and names is not None and instances is not None:
        if lines := off_grid_props(size, items, centres):
            report.setdefault("props off the grid", []).extend(lines)
    if names is None or instances is None or not items:
        return 0
    known: dict[str, int] = {}  # path -> its first position in the names list
    for position, child in enumerate(names.children):
        known.setdefault(child.data.decode("utf-16-le"), position)
    for cfg, (x, y, z), yaw, scale, *tint in items:
        scale_x, scale_y, scale_z = scale if isinstance(scale, tuple) else (scale, scale, scale)
        path = cfg.replace("/", "\\")
        if path not in known:
            known[path] = len(names.children)
            names.children.append(filedb.SAttrib("#32768", path.encode("utf-16-le")))
        instances.children.append(
            filedb.STag(
                "#1",
                [
                    filedb.SAttrib("Index", struct.pack("<I", known[path])),
                    filedb.SAttrib("Position", struct.pack("<3f", float(x), float(y), float(z))),
                    # ``yaw`` is the quaternion's own angle (objects2070.prop_turn for a 2070 object), or
                    # a whole quaternion (x, y, z, w) where a prop also leans (a waterfall)
                    filedb.SAttrib("Rotation", struct.pack("<4f", *_quaternion(yaw))),
                    filedb.SAttrib("Scale", struct.pack("<3f", float(scale_x), float(scale_y), float(scale_z))),
                    filedb.SAttrib(
                        "Color", struct.pack("<4f", *(tint[0] if tint and tint[0] else (1.0, 1.0, 1.0, 1.0)))
                    ),
                ],
            )
        )
    return len(items)
