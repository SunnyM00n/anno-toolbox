"""What the island editor's properties panel decides, without a window: what it says for a selected water point, lake or
coast, which fields it then shows, and how an edited field becomes a change of the island.

The panel (``desktop.desktoppanels.CPropertiesPanel``) shows ``water_panel`` and calls ``edit_water`` and
``edit_entry`` with what a person typed; ``session`` is the editing session (``editsession.CEditSession``).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from ..infra.i18n import tr
from .desktop.desktopgizmo import euler_of, quat_of

POSE_KEYS = ("x", "y", "z", "yaw", "tx", "tz")  # the fields of an object's place and turn
WATER_KEYS = ("width", "level")  # the fields of a selected river point and lake


@dataclass(frozen=True)
class SWaterPanel:
    """The panel for a selection of the water net: its title, the fields it shows, and what they hold."""

    title: str
    visible: tuple[str, ...] = ()
    values: dict[str, float] = field(default_factory=dict)


def water_panel(session, water) -> SWaterPanel:
    """What the panel shows for ``water`` (the selected thing of the water tool, None: nothing selected)."""
    if water is None:
        return SWaterPanel(
            tr("islands.click_river_coast_point_lake")
            if session.m_water_net
            else tr("islands.island_no_river_network_water")
        )
    if "lake" in water:
        return SWaterPanel(
            tr("islands.lake_name", name=water["lake"]), ("level",), {"level": session.lake_level(water["lake"])}
        )
    if "outline" in water:
        return SWaterPanel(
            tr(
                "islands.lake_outline_point_drag_over",
                name=water["outline"],
                point=water["point"] + 1,
                n=len(session.lake_outline(water["outline"])),
            )
        )
    if "coast" in water:
        return SWaterPanel(
            tr(
                "islands.coast_line_point_drag_over",
                name=water["coast"],
                point=water["point"] + 1,
                n=len(session.m_path.coast(water["coast"])["points"]),
            )
        )
    if "shape" in water:
        shape = {
            "name": water["k"],
            "point": water["point"] + 1,
            "n": len(session.m_path.shapes(water["shape"])[water["k"]]["points"]),
        }
        return SWaterPanel(
            tr("islands.camera_blocker_point_drag_over", **shape)
            if water["shape"] == "camera"
            else tr("islands.build_blocker_point_drag_over", **shape)
        )
    if water["river"] >= len(session.m_water_net["rivers"]) or water["point"] >= len(
        session.river(water["river"])["points"]
    ):
        return water_panel(session, None)  # an undo took the selected point away
    river = session.river(water["river"])
    title = tr(
        "islands.river_point_water_del_remove",
        name=water["river"],
        point=water["point"] + 1,
        n=len(river["points"]),
        level=f"{river['points'][water['point']][1]:.2f}",
    )
    return SWaterPanel(title, ("width",), {"width": river["widths"][water["point"]]})


def edit_water(session, key: str, value: float, water, is_unchanged: Callable[[float], bool]) -> bool:
    """The field ``key`` ("level" of a lake, "width" of a river point) taken as one change of the water net.
    ``is_unchanged(now)``: whether the field still shows ``now`` (a field only left is no edit). True when it changed."""
    if water is None:
        return False
    if key == "level" and "lake" in water:
        if is_unchanged(session.lake_level(water["lake"])):
            return False
        before = session.water_snapshot()
        session.set_lake_level(water["lake"], value)
        session.end_water(before, tr("islands.lake_level"))
        return True
    if key == "width" and "river" in water:
        if is_unchanged(session.river(water["river"])["widths"][water["point"]]):
            return False
        before = session.water_snapshot()
        session.set_river_width(water["river"], water["point"], value)
        session.end_water(before, tr("islands.river_width"))
        return True
    return False


def entry_values(entry) -> dict[str, float]:
    """An object's place, turn and size as the fields show them (a scale per axis: three fields)."""
    yaw, tx, tz = euler_of(entry.rotation)
    values = dict(zip("xyz", entry.position, strict=True)) | {"yaw": yaw, "tx": tx, "tz": tz}
    if isinstance(entry.scale, list):
        return values | dict(zip(("sx", "sy", "sz"), entry.scale, strict=True))
    return values | {"s": entry.scale}


def edit_entry(session, entry, key: str, value: float, is_unchanged: Callable[[float], bool]) -> bool:
    """The field ``key`` of the selected object taken as one change; the object's other values stay its own, not the
    fields' rounded ones. True when the object changed."""
    if entry is None or not entry.is_alive or entry.kind == "tree":
        return False
    values = entry_values(entry)
    if key not in values or is_unchanged(values[key]):
        return False
    values[key] = value
    if key in ("x", "y", "z"):
        session.transform(entry, tr("islands.move_lower"), position=[values["x"], values["y"], values["z"]])
    elif key in ("yaw", "tx", "tz"):
        session.transform(entry, tr("islands.rotation"), rotation=quat_of(values["yaw"], values["tx"], values["tz"]))
    elif key == "s":
        session.transform(entry, tr("common.scale"), scale=values["s"])
    else:
        session.transform(entry, tr("common.scale"), scale=[values["sx"], values["sy"], values["sz"]])
    return True
