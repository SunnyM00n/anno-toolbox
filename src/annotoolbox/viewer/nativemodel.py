"""The viewer's rigid opaque groups drawn by the native module, as the island view draws its objects: each group is one
instance of a ``CNativePart`` (the game's shipped shaders, the stored mesh, the material in the module's tables), its
place a row of the instance store, recorded after QRhi's draws of the G-buffer and the shadow map (``SFrameDraws``).

``claim`` is what ``ownpass`` asks before it compiles a group the earlier way (the group is the module's, not yet, or
not at all); ``frame`` takes the claimed groups out of a frame's list and gives the frame's draws. A group the module
cannot draw (skinned, cloth, transparent, a shader it lacks, a failed draw) stays on the earlier path.
docs/viewer.md "The renderer", docs/rendering/native-backend.md.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np

from ..infra.i18n import tr
from ..render import gamedraw, gamemaps, nativegpu, nativeparts, shaderview
from ..render.camera import MIRROR
from ..render.gameinstances import CFrameInstances
from ..render.instancestore import SPlaces
from ..render.nativepartshaders import SNativeStages, SPartShaders
from ..render.objectsnative import CNativeObjects, CNativePart, SFrameDraws
from ..sources.assetdb import number

JOB = "native-group:{}"  # the loader job that finds a group's shipped shaders and reads its mesh
PENDING = object()  # ``claim``: the module's, but not ready to draw yet (the frame waits, as for a compile)
LEVEL = 0  # the one level of detail the viewer shows


@dataclass
class SGroupDraws:
    """What ``CNativePart`` reads of a compiled part (``desktopgameparts.SPartDraws``): its meshes per level and its
    material; a group has one level of one mesh."""

    levels: list
    material: object


@dataclass(frozen=True)
class SGroupLoad:
    """A group found in the background: its draws and its shipped shaders."""

    draws: SGroupDraws
    shaders: SPartShaders


@dataclass(frozen=True)
class SGroupRefusal:
    """A group the module does not draw, and ``why`` (``is_quiet``: a kind a later step takes, not said)."""

    why: str
    is_quiet: bool = False


@dataclass
class SModelDraws(SFrameDraws):
    """A frame's native draws and the groups' places for ``gamepass``' scene key: ((key, casts), group) each."""

    scene: list = field(default_factory=list)


class CModelGroup:
    """One group of the model the module draws (a stand-in for the earlier path's ``gamedraw.CGameModel`` in the
    frame's lists): its view part and item, what loaded for it, its part on the device and its place as the instance
    store keeps it (the same record while the place stands, the rows that differ sent when it moves)."""

    m_palette = None  # rigid: no pose (``gamepass._drawn_key``)

    def __init__(self, feeder: CNativeModel, key: tuple, view_part, item: dict) -> None:
        self.m_feeder, self.m_key, self.m_view_part, self.m_item = feeder, key, view_part, item
        self.m_world = np.identity(4)
        self.m_loaded: SGroupLoad | SGroupRefusal | None = None
        self.m_part: CNativePart | None = None
        self._m_placed = b""
        self._m_places: SPlaces | None = None

    def places(self, world: np.ndarray) -> SPlaces:
        """The store's places of this group at ``world`` (the view's axes): kept while the place stands."""
        placed = np.ascontiguousarray(world, float).tobytes()
        if self._m_places is None or placed != self._m_placed:
            self._m_placed = placed
            matrix = np.array(world, float)[None]
            # the owner stays this group, the version changes: the store rewrites the one record in place
            self._m_places = SPlaces(self, object(), None, False, lambda: matrix)
        return self._m_places

    def release(self) -> None:
        self.m_feeder.forget(self)


def _load(natives, source, view_part, item: dict) -> SGroupLoad | SGroupRefusal:
    """In the background: the group's shipped shaders (``nativeparts.found_part``), its mesh as stored and its
    material, or why the module does not draw it."""
    values = shaderview.first_values(view_part.material(item["key"]).values)
    stem = shaderview.effect_of(number(values.get("ShaderID"), -1))
    stored = getattr(item.get("data"), "stored", None)
    if stem is None or stored is None or not values:
        return SGroupRefusal("not a model of the game's shaders", is_quiet=True)
    shaders = nativeparts.found_part(natives, stem, values)
    if not isinstance(shaders, SPartShaders) or not isinstance(shaders.flags, SNativeStages):
        return SGroupRefusal(f"{type(shaders).__name__}: {shaders}")
    if shaders.is_transparent:  # transparent parts stay on the QRhi path
        return SGroupRefusal("a transparent part", is_quiet=True)
    mesh = gamedraw.CMesh.of_rdm(stored, item["idx"])
    return SGroupLoad(SGroupDraws([[mesh]], source.material(shaders.flags.refs, values)), shaders)


def is_rigid_opaque(view_part, item: dict) -> bool:
    """Whether a group is of the kind the module draws now: not skinned, not a cloth, not a banner (transparent ones
    are found out by their shaders)."""
    return item.get("skinned") is None and getattr(view_part, "cloth", None) is None and view_part.banner is None


class CNativeModel:
    """The viewer's native groups (module docstring): one per ``nativeholder.CNativeHolder``, kept as its
    ``m_objects``. Owns the module's ``CNativeObjects`` and the frame's instances; its groups by key."""

    def __init__(self, owner, holder) -> None:
        self.m_owner, self.m_holder = owner, holder
        self.m_groups: dict[tuple, CModelGroup] = {}
        self.m_off: set[tuple] = set()  # the groups the earlier path draws (declined, failed)
        self.m_objects: CNativeObjects | None = None
        self.m_instances: CFrameInstances | None = None
        self.m_error = ""  # why the module draws no group of this viewer ("" while it may)
        self._m_is_open = False  # a frame began: its end is due
        self._m_frames = 0
        self._m_kept: tuple | None = None  # (``_frame_key``, the SModelDraws) of the last frame made

    # what ``ownpass`` asks

    def claim(self, key: tuple, view_part, item: dict):
        """None: the earlier path draws this group; ``PENDING`` while the module makes it ready; else its group."""
        if self.m_error or key in self.m_off:
            return None
        group = self.m_groups.get(key)
        if group is None:
            group = self.m_groups[key] = CModelGroup(self, key, view_part, item)
        return self._advance(group)

    def _advance(self, group: CModelGroup):
        owner = self.m_owner
        loaded = group.m_loaded
        if loaded is None:
            source, natives = owner._ready(), self.m_holder.m_natives
            job = JOB.format(":".join(map(str, group.m_key)))
            got = owner.m_renderer.m_game_loader.get(
                job, lambda: _load(natives, source, group.m_view_part, group.m_item)
            )
            if got is None:
                return PENDING
            if isinstance(got, Exception):
                return self._decline(group, f"{type(got).__name__}: {got}")
            loaded = group.m_loaded = got
        if isinstance(loaded, SGroupRefusal):
            return self._decline(group, loaded.why, loaded.is_quiet)
        if group.m_part is None:
            try:
                group.m_part = self._make(loaded)
            except Exception as exc:  # pattern: ok (a boundary: the earlier path draws the group, said once)
                return self._decline(group, f"{type(exc).__name__}: {exc}")
        part = group.m_part
        return group if part.is_ready() and part.fill_maps() else PENDING

    def _make(self, loaded: SGroupLoad) -> CNativePart:
        objects = self._objects()
        part = objects.part(
            loaded.draws, loaded.shaders, self.m_instances, nativeparts.part_states(loaded.shaders.flags)
        )
        try:
            part.prepare(True)  # its pipelines on the module's workers: drawn once they are in
        except Exception:  # pattern: ok (its device side let go; said by the caller like any part that failed)
            part.release()
            raise
        return part

    def _objects(self) -> CNativeObjects:
        if self.m_objects is None:
            holder, owner = self.m_holder, self.m_owner
            # no stencil in the view's depth; the maps drop the preset's levels as the earlier path's do; ``m_objects``
            # is what the culling and the frame parts read
            dropped = gamemaps.levels_dropped(getattr(owner, "m_quality", None))
            self.m_objects = holder.m_objects = CNativeObjects(holder.m_device, holder.m_natives, False, dropped)
            self.m_instances = CFrameInstances(owner.m_renderer.m_ctx.m_rhi)
        return self.m_objects

    def _decline(self, group: CModelGroup, why: str, is_quiet: bool = False) -> None:
        """The group goes to the earlier path: its native side let go, its sorting made again, said once."""
        owner, key = self.m_owner, group.m_key
        self.forget(group)
        self.m_off.add(key)
        owner.m_models.pop(key, None)
        owner.m_sorted = None
        if not is_quiet:
            owner.m_renderer.say(tr("viewer.native_group_off", node=group.m_view_part.node, error=why[:300]))

    def forget(self, group: CModelGroup) -> None:
        """The group's part let go and the group no longer kept."""
        self._m_kept = None
        if self.m_groups.get(group.m_key) is group:
            del self.m_groups[group.m_key]
        if group.m_part is not None:
            group.m_part.release()
            group.m_part = None

    def take_failures(self) -> None:
        """What the module's last frame could not do: the objects that raised go off (every group the earlier path's),
        a part whose draw raised goes to the earlier path, each said once."""
        objects = self.m_objects
        if objects is None:
            return
        if objects.m_error:
            self._switch_off(objects.m_error)
            return
        for part, error in objects.m_failed:
            group = next((g for g in self.m_groups.values() if g.m_part is part), None)
            if group is not None:
                self._decline(group, f"native: {error}")
        objects.m_failed.clear()

    def _switch_off(self, why: str) -> None:
        owner = self.m_owner
        self.m_error = why
        for group in list(self.m_groups.values()):
            owner.m_models.pop(group.m_key, None)
            self.forget(group)
        owner.m_sorted = None
        self._release_device_side()
        owner.m_renderer.say(tr("viewer.native_objects_off", reason=why[:300]))

    # a frame

    def begin_frame(self) -> None:
        """The previous frame's end for the objects (their wrapped resources counted, the maps' budget made anew), and
        for the device where the frame parts do not end it (``nativeshading.CNativeLook.end_frame`` does, once the
        post ran): once a frame, from ``gamepass.draw``."""
        if self._m_is_open:
            if self.m_objects is not None:
                self.m_objects.end_frame()
            holder = self.m_holder
            if holder.m_shading is None:
                holder.m_device.end_frame()
                nativegpu.keep_pipelines(holder.m_device, time.monotonic())
        self._m_is_open = True

    def frame(self, ready: list, has_shadows: bool) -> tuple[list, SModelDraws | None]:
        """The groups of ``ready`` (key, part, item, place, model) that are the module's taken out: (the rest, the
        frame's native draws or None when none)."""
        mine = [entry for entry in ready if isinstance(entry[4], CModelGroup)]
        rest = [entry for entry in ready if not isinstance(entry[4], CModelGroup)]
        if not mine or self.m_objects is None or self.m_instances is None:
            self._m_kept = None
            return rest, None
        instances = self.m_instances
        kept_key = self._frame_key(mine, has_shadows)
        if self._m_kept is not None and self._m_kept[0] == kept_key:
            # the same places, parts and passes as the last frame: its words, slots and runs stand (the instance
            # frame is not begun again, so its serial is the one the device already holds and nothing is sent)
            self.m_objects.upload(instances)  # the materials added since
            return rest, self._m_kept[1]
        instances.begin()
        runs, casters, scene = [], [], []
        for key, _view_part, _item, place, group in mine:
            group.m_world = MIRROR @ np.asarray(place, float)
            drawn = instances.drawn_set(group.places(group.m_world))
            part = group.m_part
            if part is None:  # a group claimed has its part: this one was let go since
                continue
            draws, cast = part.models(LEVEL, drawn, has_shadows)
            runs += draws
            casters += cast
            scene.append(((key, bool(cast)), group))  # a caster stands where its group stands
        self.m_objects.upload(instances)
        self._m_frames += 1
        if self._m_frames % 120 == 0:  # records of groups let go (a scene left) go after a while
            instances.m_store.drop_unused()
        draws = SModelDraws(self.m_objects, runs, casters if has_shadows else [], {}, None, scene=scene)
        self._m_kept = (kept_key, draws)
        return rest, draws

    def _frame_key(self, mine: list, has_shadows: bool) -> tuple:
        """What a frame's words, slots and runs are made of: the device side, the shadow switch and the GPU culling,
        and per group its part (and whether its maps are in) and its place by content."""
        objects = self.m_objects
        groups = tuple(
            (
                id(group),
                id(group.m_part),
                bool(group.m_part is not None and group.m_part.m_is_filled),
                np.asarray(place, float).tobytes(),
            )
            for _key, _view_part, _item, place, group in mine
        )
        # pattern: ok (the kept frame holds its groups, parts and the device side: their ids stay theirs)
        return id(objects), id(self.m_instances), id(getattr(objects, "m_cull", None)), has_shadows, groups

    def release_scene(self) -> None:
        """A new model: every group let go, the earlier path's groups forgotten (their keys name another scene's)."""
        self._m_kept = None
        for group in list(self.m_groups.values()):
            self.forget(group)
        self.m_off = set()
        if self.m_instances is not None:
            self.m_instances.release()

    def release(self) -> None:
        self.release_scene()
        self._release_device_side()

    def _release_device_side(self) -> None:
        self._m_kept = None
        if self.m_instances is not None:
            self.m_instances.release()
            self.m_instances = None
        if self.m_objects is not None:
            self.m_objects.release()
            self.m_objects = self.m_holder.m_objects = None


def feeder_of(owner) -> CNativeModel | None:
    """The pass's native groups (``nativeholder.CNativeHolder.m_model``), None while there are none."""
    holder = getattr(owner, "m_native", None)
    return holder.m_model if holder is not None else None


def made_feeder(owner) -> CNativeModel:
    """``feeder_of``, made first where the pass has its holder."""
    holder = owner.m_native
    if holder.m_model is None:
        holder.m_model = CNativeModel(owner, holder)
    return holder.m_model


def claim(owner, k: int, view_part, item: dict):
    """``COwnPass._claim``: None for a pass that draws no group natively (or a group it does not); ``PENDING``; or the
    group. Asked only for a pass with the switch on (``m_is_native_wanted``)."""
    if not getattr(owner, "m_is_native_wanted", False) or not is_rigid_opaque(view_part, item):
        return None
    if owner._native() is None:  # not ready yet, or off for good
        holder = owner.m_native
        return PENDING if holder is not None and not holder.m_failed else None
    return made_feeder(owner).claim(owner._key(k, item), view_part, item)


def take_failures(owner) -> None:
    feeder = feeder_of(owner)
    if feeder is not None:
        feeder.take_failures()


def release_scene(owner) -> None:
    feeder = feeder_of(owner)
    if feeder is not None:
        feeder.release_scene()


def frame(owner, native, ready: list) -> tuple[list, SModelDraws | None]:
    """``CGamePass._native_objects``: the module's groups taken out of ``ready``. Without a ready native path the
    groups it still holds are let go (the earlier path draws them from the next frame)."""
    feeder = feeder_of(owner)
    if native is None:
        if feeder is not None:
            for key, _view_part, _item, _place, model in ready:
                if isinstance(model, CModelGroup):
                    owner.m_models.pop(key, None)
                    feeder.forget(model)
                    owner.m_sorted = None
            ready = [entry for entry in ready if not isinstance(entry[4], CModelGroup)]
        return ready, None
    model = made_feeder(owner)
    model.begin_frame()
    rest, draws = model.frame(ready, owner.m_switches.get("shadows", True))
    if model.m_objects is not None and owner.m_waiting:  # the frame is not drawn: its uploads go now, not piled up
        model.m_objects.submit()
    return rest, draws
