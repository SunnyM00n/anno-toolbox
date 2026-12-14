"""A batch's native parts at a level kept as one block (``render.nativeblocks``): the words, cull objects, slots,
counts and arguments a frame's blocks make at once are each part's own draws' (``CNativePart.models``, the reference),
a block stays while its batch, parts and the store's places do, and its module draws stay while the pass's sets do."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from annotoolbox.render import gamedraw, gameinstances, nativeblocks, objectsnative
from annotoolbox.render.gameinstances import CULL_ARGS_WORDS, CULL_WORDS, SLOT, CFrameInstances, SDrawnSet
from annotoolbox.render.instancestore import SPlaces
from annotoolbox.render.objectsnative import CNativePart, SPartLevel


def _mesh(points) -> gamedraw.CMesh:
    vertices = np.asarray(points, np.float32)
    return gamedraw.CMesh(vertices.tobytes(), 12, ((0, 2, 3, 0),), np.arange(6, dtype=np.uint32), len(vertices))


def _part(levels: list, roles=("prepass", "main", "shadow")) -> CNativePart:
    """A native part without a device: its levels' meshes and joints, a technique per role, its maps up."""
    part = object.__new__(CNativePart)
    part.m_is_filled, part.m_is_transparent, part.m_group = True, False, 0
    part.m_objects = SimpleNamespace(m_cull=object())  # the casters culled on the GPU
    part.m_techniques = {role: SimpleNamespace(role=role) for role in roles}
    part.m_levels = [SPartLevel(meshes, joints) for meshes, joints in levels]
    part._m_levels_drawn = {}
    part.m_items = {}
    return part


def _scene():
    """Two batches: one of a rigid part of two meshes and a skinned part, one of a part without a prepass."""
    worlds = np.repeat(np.identity(4, np.float32)[None], 9, axis=0)
    worlds[:, 0, 3] = np.arange(9)
    meshes = [_mesh([[0, 0, 0], [1, 2, 1], [k, 1, 3]]) for k in range(5)]
    rigid = _part([([meshes[0], meshes[1]], [0, 0]), ([meshes[2]], [0])])
    skinned = _part([([meshes[3]], [3])])
    plain = _part([([meshes[4]], [0])], roles=("main", "shadow"))
    batches = [SimpleNamespace(m_cells=object(), name="a"), SimpleNamespace(m_cells=object(), name="b")]
    built = {"a": [({"part": 0}, rigid), ({"part": 1}, skinned)], "b": [({"part": 2}, plain)]}
    places = {id(view_part): SPlaces.of(worlds[: 9 if batch.name == "a" else 5]) for batch in batches
              for view_part, _part in built[batch.name]}  # fmt: skip
    # the frame's drawn instances, each among its batch's, and per batch its runs (level, start, end)
    local = np.array([0, 2, 5, 7, 1, 3, 8, 0, 4, 2])
    runs = {"a": [(0, 0, 4), (1, 4, 7)], "b": [(0, 7, 10)]}
    return batches, built, places, local, runs


def _resolved(frame: CFrameInstances, draws: list) -> list:
    """Per draw (part, role, mesh, count, slot): its words as the frame gathered them."""
    got = frame.gathered()
    words = np.frombuffer(got["words"], np.uint32).reshape(-1, 4)
    slots = np.frombuffer(got["slots"], np.uint32).reshape(-1, SLOT // 4)[:, 0]
    return [(id(part), role, id(mesh), count, words[slots[slot // SLOT] :][:count].tolist())
            for part, role, mesh, count, slot in draws]  # fmt: skip


def _culled(frame: CFrameInstances, casts: list) -> list:
    """Per shadow draw (part, mesh, slot, argument): its cull objects (their draw and start left out, both checked)
    and index count."""
    got = frame.gathered()
    rows = np.frombuffer(got["cull"], np.uint32).reshape(-1, CULL_WORDS)
    arguments = np.frombuffer(got["cull_args"], np.uint32).reshape(-1, CULL_ARGS_WORDS)
    slots = np.frombuffer(got["slots"], np.uint32).reshape(-1, SLOT // 4)[:, 0]
    out = []
    for part, mesh, slot, argument in casts:
        own = rows[rows[:, 7] == argument]
        assert (own[:, 11] == slots[slot // SLOT]).all()  # its words start where its slot says
        out.append((id(part), id(mesh), np.delete(own, [7, 11], axis=1).tolist(), int(arguments[argument, 0])))
    return out


def _by_parts(batches, built, places, local, runs):
    """The reference: each part's own draws (``CNativePart.models``), level by level."""
    frame = CFrameInstances(None)
    draws, casts = [], []
    for batch in batches:
        for level, start, stop in runs[batch.name]:
            for view_part, part in built[batch.name]:
                part.m_frame = frame
                drawn = SDrawnSet(frame, places[id(view_part)], local[start:stop], stop - start)
                groups, casters = part.models(level, drawn, True)
                for group in groups:
                    draws += [(part, role, mesh, group.m_count, slot)
                              for (role, mesh), slot in zip(group.m_draws.m_pairs, group.m_slots, strict=True)]  # fmt: skip
                for group in casters:
                    casts += [(part, mesh, slot, argument) for (_role, mesh), slot, argument
                              in zip(group.m_draws.m_pairs, group.m_slots, group.m_args, strict=True)]  # fmt: skip
    return _resolved(frame, draws), _culled(frame, casts)


def _by_blocks(batches, built, places, local, runs, blocks=None, frame=None):
    """The same frame by blocks (``frame``: the last frame's instances, begun anew): its runs, and the frame's
    instances."""
    if frame is None:
        frame = CFrameInstances(None)
    else:
        frame.begin()
    blocks = blocks if blocks is not None else nativeblocks.CLevelBlocks()
    block_frame = blocks.frame(frame, True)
    out = SimpleNamespace(native=[], native_casters=[])
    for batch in batches:
        for level, start, stop in runs[batch.name]:
            block = block_frame.block(batch, built[batch.name], level, lambda view_part: places[id(view_part)])
            assert block is not None and not block.m_rest
            block_frame.add(out, block, start, stop - start)
    block_frame.finish(local)
    return frame, out


def _block_draws(frame, out) -> tuple[list, list]:
    (main,), (casters,) = out.native, out.native_casters  # consecutive blocks: one run each
    draws = [draw for block in main.m_blocks for draw in block.m_draws]
    casts = [cast for block in casters.m_blocks for cast in block.m_casts]
    assert len(draws) == len(main.m_slots) == len(main.m_counts) and len(casts) == len(casters.m_args)
    resolved = _resolved(frame, [(part, role, mesh, count, slot) for (part, role, mesh, _key), count, slot
                                 in zip(draws, main.m_counts, main.m_slots, strict=True)])  # fmt: skip
    culled = _culled(frame, [(part, mesh, slot, argument) for (part, _role, mesh, _key), slot, argument
                             in zip(casts, casters.m_slots, casters.m_args, strict=True)])  # fmt: skip
    return resolved, culled


def test_a_frames_blocks_make_the_words_and_cull_objects_each_parts_own_draws_make():
    scene = _scene()
    reference_draws, reference_casts = _by_parts(*scene)
    frame, out = _by_blocks(*scene)
    draws, casts = _block_draws(frame, out)
    assert sorted(draws) == sorted(reference_draws) and len(draws) == (4 + 2) + (2 + 2) + 1  # prepass and main
    assert sorted(casts) == sorted(reference_casts) and len(casts) == (2 + 1) + (1 + 1) + 1
    # every shadow draw's instances, a word a cascade
    assert frame.m_cull_outputs == (3 * 4 + 2 * 3 + 3) * gameinstances.CULL_CASCADES


def test_a_block_is_kept_while_its_batch_parts_and_the_stores_places_stay():
    batches, built, places, local, runs = _scene()
    blocks, frame = nativeblocks.CLevelBlocks(), CFrameInstances(None)
    _frame, first = _by_blocks(batches, built, places, local, runs, blocks, frame)
    _frame, again = _by_blocks(batches, built, places, local, runs, blocks, frame)
    kept = first.native[0].m_blocks
    assert kept == again.native[0].m_blocks and len(kept) == 3
    batches[0].m_cells = object()  # its instances changed
    _frame, changed = _by_blocks(batches, built, places, local, runs, blocks, frame)
    assert changed.native[0].m_blocks[0] is not kept[0] and changed.native[0].m_blocks[2] is kept[2]
    frame.m_store.adapt(not frame.m_store.m_is_terrain_adapted)  # every record made again: the places are stale
    assert not kept[2].is_current(batches[1], built["b"], frame.m_store)
    for _k in range(nativeblocks.TOUCH_FRAMES):
        frame.begin()
    block = blocks.get(batches[1], built["b"], 0, lambda view_part: places[id(view_part)], frame.m_store)
    assert block.is_current(batches[1], built["b"], frame.m_store) and block.m_touched == frame.m_store.m_frame
    blocks.drop_unused(frame.m_store.m_frame + nativeblocks.STALE_FRAMES + 1)
    assert not len(blocks)


def test_a_part_of_the_current_path_or_still_uploading_its_maps_draws_on_its_own():
    batches, built, places, local, runs = _scene()
    own = SimpleNamespace(m_native=False)
    store = CFrameInstances(None).m_store
    block = nativeblocks.CLevelBlock.make(batches[0], [*built["a"], ({}, own)], 0, lambda v: places[id(v)], store)
    assert block.m_rest == [({}, own)] and len(block.m_draws) == 4 + 2
    built["a"][1][1].m_is_filled = False
    assert nativeblocks.CLevelBlock.make(batches[0], built["a"], 0, lambda v: places[id(v)], store) is None


def test_premade_words_and_cull_objects_lie_between_single_draws_in_order():
    frame = CFrameInstances(None)
    places = SPlaces.of(np.repeat(np.identity(4, np.float32)[None], 3, axis=0))
    first = frame.place(places)
    premade = np.arange(5 * 4, dtype=np.uint32).reshape(5, 4)
    block_slots = frame.place_words(premade, np.array([2, 3]))
    last = frame.place(places, np.array([1]))
    box = (np.zeros(3), np.ones(3))
    single_slot, single = frame.place_culled(places, None, 0, "mesh", box, 6)
    rows = np.zeros((2, CULL_WORDS), np.uint32)
    rows[:, 7], rows[:, 11] = [0, 1], [0, 4]
    cull_slots, cull_args = frame.place_culled_rows(rows, np.array([1, 1]), np.array([9, 12]))
    got = frame.gathered()
    words = np.frombuffer(got["words"], np.uint32).reshape(-1, 4)
    slots = np.frombuffer(got["slots"], np.uint32).reshape(-1, SLOT // 4)[:, 0]
    assert slots[[first // SLOT, *(block_slots // SLOT), last // SLOT]].tolist() == [0, 3, 5, 8]
    assert (words[3:8] == premade).all() and len(words) == 9
    culled = np.frombuffer(got["cull"], np.uint32).reshape(-1, CULL_WORDS)
    arguments = np.frombuffer(got["cull_args"], np.uint32).reshape(-1, CULL_ARGS_WORDS)
    assert single == 0 and cull_args.tolist() == [1, 2] and arguments[:, 0].tolist() == [6, 9, 12]
    assert culled[3:, 7].tolist() == [1, 2] and culled[3:, 11].tolist() == [12, 16]
    assert slots[cull_slots // SLOT].tolist() == [12, 16] and slots[single_slot // SLOT] == 0


def test_a_blocks_module_draws_stay_while_the_passes_sets_do_and_a_failed_part_is_said():
    batches, built, places, local, runs = _scene()
    made = []
    for _view_part, part in (*built["a"], *built["b"]):
        part.item = lambda role, mesh, sets, part=part: made.append(role) or (role, id(mesh), id(sets))
    _frame, out = _by_blocks(batches, built, places, local, runs)
    objects = SimpleNamespace(m_failed=[], m_epoch=0, set_epoch=lambda name: objects.m_epoch)
    sets_of = SimpleNamespace(get=lambda technique, group: [technique.role])
    items = out.native[0].items("gbuffer", sets_of, objects)
    assert len(items) == len(out.native[0]) and len(made) == len(items)
    assert out.native[0].items("gbuffer", sets_of, objects) == items and len(made) == len(items)  # kept
    objects.m_epoch += 1  # a set changed: every block's draws made again
    out.native[0].items("gbuffer", sets_of, objects)
    assert len(made) == 2 * len(items)

    def refuse(role, mesh, sets):
        raise RuntimeError("no pipeline")

    built["b"][0][1].item = refuse
    objects.m_epoch += 1
    items = out.native[0].items("gbuffer", sets_of, objects)
    assert items[-1] is None and objects.m_failed == [(built["b"][0][1], "RuntimeError: no pipeline")]
    assert out.native[0].parts()[-1] is built["b"][0][1]


def test_a_pass_whose_kept_sets_are_made_again_counts_its_epoch_up_and_a_first_set_does_not():
    objects = object.__new__(objectsnative.CNativeObjects)
    objects._m_passes, objects._m_set_epochs = {}, {}
    objects.m_tables = SimpleNamespace(group=lambda group: SimpleNamespace(buffers={"cbMaterial": "material"}))
    objects.m_maps, objects._m_sets = SimpleNamespace(m_table="maps"), SimpleNamespace(touch=lambda keys: True)
    objects._set = lambda technique, k, own, bridged, keys: ("set", k, own["cbFrame"])
    technique, named = SimpleNamespace(layouts=[0], named={}), {"cTexture": "texture"}
    kept = objects._pass_sets("gbuffer", named)
    start = objects.set_epoch("gbuffer")
    first = objects._sets("gbuffer", kept, technique, 0, {"cbFrame": "frame"}, named)
    again = objects._sets("gbuffer", objects._pass_sets("gbuffer", named), technique, 1, {"cbFrame": "frame"}, named)
    assert objects._sets("gbuffer", kept, technique, 0, {"cbFrame": "frame"}, named) is first and again is not first
    assert objects.set_epoch("gbuffer") == start  # kept, or made for the first time
    objects._sets("gbuffer", kept, technique, 0, {"cbFrame": "another frame"}, named)
    assert objects.set_epoch("gbuffer") == start + 1 and objects.set_epoch("culled") == 0
    objects._pass_sets("gbuffer", {"cTexture": "another texture"})  # every set of the pass made again
    assert objects.set_epoch("gbuffer") == start + 2
