"""A batch's native parts at one level of detail as one block kept between frames (``CLevelBlock``: its draws, where
its records lie in the store, its sets and per pass the module's draws), and a frame's blocks with their instances
made in a few array operations (``CBlockFrame``: every block's words, cull objects, slots, counts and offsets at once),
not a few Python calls per part and level. ``CLevelBlocks`` keeps a view's blocks; ``CBlockFrame.add`` puts a block
into the frame's lists, ``finish`` places them. docs/rendering/performance.md section 6.9.
"""

from __future__ import annotations

import numpy as np

from .gameinstances import CULL_CASCADES, CULL_WORDS, exclusive_sums
from .instancestore import ALPHA

TOUCH_FRAMES = 100  # a block used again after this many frames asks the store for its slabs anew [ours]
STALE_FRAMES = 1200  # a block not used for this many frames is let go (``CLevelBlocks.drop_unused``) [ours]


def _gathered(starts: np.ndarray, sizes: np.ndarray, local: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(each instance's draw, its index among its batch's instances) of draws of ``sizes`` instances each, a draw's
    from ``starts`` on in the frame's drawn ones (``local``)."""
    draw = np.repeat(np.arange(len(sizes)), sizes)
    index = np.arange(len(draw)) - np.repeat(exclusive_sums(sizes) - starts, sizes)
    return draw, local[index].astype(np.uint32)


def block_words(entries: np.ndarray, starts: np.ndarray, sizes: np.ndarray, local: np.ndarray) -> np.ndarray:
    """The words ([n, 4]) of draws (``entries``: per draw its first record, first bone and bones an instance) of
    ``sizes`` instances from ``starts`` on in ``local``, one draw's after the other's, as ``culled_rows`` makes them."""
    draw, instance = _gathered(starts, sizes, local)
    words = np.zeros((len(draw), 4), np.uint32)
    words[:, 0] = ALPHA | (entries[draw, 0] + instance)
    words[:, 2] = entries[draw, 1] + instance * entries[draw, 2]
    return words


def block_cull_objects(casts: np.ndarray, starts: np.ndarray, sizes: np.ndarray, local: np.ndarray) -> np.ndarray:
    """The cull objects ([n, 16]) of shadow draws (``casts``: per draw its first record, first bone, bones an instance
    and its box as six float32 words) of ``sizes`` instances from ``starts`` on in ``local``, as ``cull_objects``
    makes them; each draw and where its words start counted from 0 (``CFrameInstances.place_culled_rows``)."""
    draw, instance = _gathered(starts, sizes, local)
    each = np.zeros((len(casts), CULL_WORDS), np.uint32)  # what a draw's instances share, gathered in one go
    each[:, 4:7], each[:, 8:11] = casts[:, 3:6], casts[:, 6:9]
    each[:, 7] = np.arange(len(casts))
    each[:, 11] = exclusive_sums(sizes) * CULL_CASCADES
    each[:, 12] = 1
    rows = each[draw]
    rows[:, 0] = ALPHA | (casts[draw, 0] + instance)
    rows[:, 2] = casts[draw, 1] + instance * casts[draw, 2]
    return rows


def _spans(runs: list, counts: list[int]) -> list[list]:
    """[run, first, end] of consecutive entries of one run (``counts``: each entry's draws): a run's draws in one
    slice."""
    out: list[list] = []
    position = 0
    for run, count in zip(runs, counts, strict=True):
        if out and out[-1][0] is run:
            out[-1][2] += count
        else:
            out.append([run, position, position + count])
        position += count
    return out


class CLevelBlock:
    """The native parts of a batch at one level, kept while the batch, its parts, its instances and the store's places
    stay (``is_current``): per draw into the G-buffer its part, role, mesh, sets' key and words' entry (a part's skin:
    its first record and bone in the store), per shadow draw the same and its box and index count; ``m_rest`` the
    parts it leaves to each part's own draws (the current path's, transparent ones and cut-out volumes)."""

    def __init__(self, batch, built: list, level: int, store) -> None:
        self.m_batch, self.m_built, self.m_cells, self.m_level = batch, built, batch.m_cells, level
        self.m_generation, self.m_touched, self.m_used = store.m_generation, store.m_frame, store.m_frame
        self.m_rest: list = []
        self.m_slabs: list = []  # (places, joints, the store's slab): asked again every ``TOUCH_FRAMES``
        self.m_draws: list = []  # (part, role, mesh, sets' key)
        self.m_casts: list = []
        self.m_keys: dict[str, dict] = {"main": {}, "cast": {}}  # sets' key -> (technique, material group)
        self.m_items: dict[str, tuple] = {}  # pass -> (the sets' epoch, the module's draws)
        self.m_can_cast = True  # every shadow draw's box known: the GPU culls its casters
        self.m_entries = np.zeros((0, 3), np.uint32)
        self.m_draw_entries = np.zeros(0, np.int64)
        self.m_cast_rows = np.zeros((0, 10), np.uint32)  # entry's three words, box's six, index count
        self._m_store = store
        self._m_slab_of: dict[tuple, tuple] = {}
        self._m_entry_of: dict[tuple, int] = {}

    @staticmethod
    def make(batch, built: list, level: int, places_of, store) -> CLevelBlock | None:
        """The block of ``built`` (the batch's (view part, part) on the device) at ``level``; None while a native
        part's maps still go up (each part's own draws upload them). ``places_of(view part)``: its ``SPlaces``."""
        block = CLevelBlock(batch, built, level, store)
        entries, draw_entries, cast_rows = [], [], []
        for view_part, part in built:
            if not getattr(part, "m_native", False) or part.m_is_transparent or part.m_cutout:
                block.m_rest.append((view_part, part))
                continue
            if not part.m_filled:
                return None
            places = places_of(view_part)
            main, shadow = part.level_draws(level)
            for (role, mesh), joints in zip(main.m_pairs, main.m_joints, strict=True):
                draw_entries.append(block._entry(places, joints, entries))
                block.m_draws.append((part, role, mesh, block._key("main", part, role)))
            culled = shadow.culled() if shadow.m_pairs else ()
            if culled is None:
                block.m_can_cast = False
                continue
            for mesh, joints, corners, index_count in culled:
                cast_rows.append((*block._slab(places, joints), *corners.view(np.uint32).tolist(), index_count))
                block.m_casts.append((part, "shadow", mesh, block._key("cast", part, "shadow")))
        block.m_entries = np.array(entries, np.uint32).reshape(-1, 3)
        block.m_draw_entries = np.array(draw_entries, np.int64)
        block.m_cast_rows = np.array(cast_rows, np.uint32).reshape(-1, 10)
        block._m_store, block._m_slab_of, block._m_entry_of = None, {}, {}  # only for the making
        block.m_generation = store.m_generation  # its own slabs may have moved others while it was made
        return block

    def _slab(self, places, joints: int) -> tuple[int, int, int]:
        """(first record, first bone, bones an instance) of ``places`` with ``joints``, asked of the store once."""
        key = (id(places), joints)  # pattern: ok (``m_slabs`` holds the places: their ids stay theirs)
        found = self._m_slab_of.get(key)
        if found is None:
            slab = self._m_store.slab(places, joints)
            self.m_slabs.append((places, joints, slab))
            found = self._m_slab_of[key] = (slab[0], slab[1], max(1, joints))
        return found

    def _entry(self, places, joints: int, entries: list) -> int:
        """The words' entry of ``places`` with ``joints`` (one slot for every draw of that skin), added once."""
        key = (id(places), joints)  # pattern: ok (as in ``_slab``)
        if key not in self._m_entry_of:
            self._m_entry_of[key] = len(entries)
            entries.append(self._slab(places, joints))
        return self._m_entry_of[key]

    def _key(self, kind: str, part, role: str) -> tuple:
        technique = part.m_techniques[role]
        key = (id(technique), part.m_group)  # the technique is the device's for good: its id stays its own
        self.m_keys[kind][key] = (technique, part.m_group)
        return key

    def is_current(self, batch, built: list, store) -> bool:
        """Whether it still stands for ``batch`` and its parts ``built``: its instances and the store's places stay
        (its slabs asked again every ``TOUCH_FRAMES`` frames, which keeps them from being let go)."""
        if self.m_batch is not batch or self.m_built is not built or self.m_cells is not batch.m_cells:
            return False
        if self.m_generation != store.m_generation:
            return False
        if store.m_frame - self.m_touched >= TOUCH_FRAMES:
            if any(store.slab(places, joints) != slab for places, joints, slab in self.m_slabs):
                return False
            if self.m_generation != store.m_generation:
                return False
            self.m_touched = store.m_frame
        self.m_used = store.m_frame
        return True

    def items(self, name: str, kind: str, sets_of: dict, epoch: int, objects) -> list:
        """Its module draws of ``kind`` ("main" or "cast") in pass ``name``, kept while the pass's sets stay
        (``epoch``); a part whose draw raises goes to ``objects.m_failed`` and its draws are None."""
        kept = self.m_items.get(name)
        if kept is not None and kept[0] == epoch:
            return kept[1]
        made, failed = [], False
        for part, role, mesh, key in self.m_draws if kind == "main" else self.m_casts:
            try:
                sets = sets_of[key]
                if isinstance(sets, Exception):  # its sets could not be made (``CBlockRun.items``)
                    raise sets
                made.append(part.item(role, mesh, sets))
            except Exception as exc:  # pattern: ok (a boundary: its part goes to the current path, said once)
                if all(part is not other for other, _why in objects.m_failed):
                    objects.m_failed.append((part, f"{type(exc).__name__}: {exc}"))
                made.append(None)
                failed = True
        if not failed:
            self.m_items[name] = (epoch, made)
        return made


class CBlockRun:
    """A frame's draws of consecutive blocks in one pass's list: into the G-buffer (``kind`` "main") or their casters
    culled on the GPU ("cast"); each draw's slot, instance count and (casters) arguments' index, set by
    ``CBlockFrame.finish``; recorded in one go (``CNativeObjects.record``)."""

    m_native = True
    m_grouped = True
    m_is_block = True
    m_viewport = None

    def __init__(self, kind: str) -> None:
        self.m_kind = kind
        self.m_is_culled = kind == "cast"  # recorded by indirect draws after the culling (``SFrameDraws.shadow``)
        self.m_blocks: list[CLevelBlock] = []
        self.m_slots: list[int] = []
        self.m_counts: list[int] = []
        self.m_args: list[int] = []

    def __len__(self) -> int:
        return len(self.m_slots)

    def items(self, name: str, sets_of, objects) -> list:
        """The module's draws of its blocks in pass ``name``: the sets of every technique and material group they use
        asked once (``sets_of``: the pass's ``_CPassSets``), each block's kept draws while the sets stay."""
        needed: dict[tuple, tuple] = {}
        for block in self.m_blocks:
            needed.update(block.m_keys[self.m_kind])
        sets: dict[tuple, object] = {}
        for key, (technique, group) in needed.items():
            try:
                sets[key] = sets_of.get(technique, group)
            except Exception as exc:  # pattern: ok (a boundary: the parts that bind them fail, ``CLevelBlock.items``)
                sets[key] = exc
        epoch = objects.set_epoch(name)
        out = []
        for block in self.m_blocks:
            out.extend(block.items(name, self.m_kind, sets, epoch, objects))
        return out

    def counts(self) -> list[int]:
        return self.m_counts

    def parts(self) -> list:
        """Each draw's part (a failed part's draws are left out of the record)."""
        return [
            draw[0] for block in self.m_blocks for draw in (block.m_draws if self.m_kind == "main" else block.m_casts)
        ]


class CBlockFrame:
    """One frame's blocks (module docstring): ``add`` each in the frame's order, ``finish`` once."""

    def __init__(self, blocks: CLevelBlocks, frame, has_shadows: bool) -> None:
        self.m_blocks, self.m_frame, self.m_has_shadows = blocks, frame, has_shadows
        self.m_added: list[tuple[CLevelBlock, int, int, CBlockRun, CBlockRun | None]] = []
        frame.m_store.adapt(frame.m_is_terrain_adapted)  # each part's ``place`` asks it; a block asks no part

    def block(self, batch, built: list, level: int, places_of) -> CLevelBlock | None:
        """``batch``'s block at ``level`` (kept, or made: ``CLevelBlock.make``); None where its parts draw on their own
        this frame (maps still going up, or casters the GPU cannot cull)."""
        block = self.m_blocks.get(batch, built, level, places_of, self.m_frame.m_store)
        if block is None or (self.m_has_shadows and not block.m_can_cast):
            return None
        return block

    def add(self, out, block: CLevelBlock, run_start: int, run_count: int) -> None:
        """``block``'s draws of the frame's drawn instances ``run_start`` to ``run_start + run_count`` into ``out``
        (``desktopgameobjects.SDrawn``): one ``CBlockRun`` for consecutive blocks."""
        if not block.m_draws:  # its parts all draw on their own
            return
        main = out.native[-1] if out.native and getattr(out.native[-1], "m_is_block", False) else None
        if main is None:
            main = CBlockRun("main")
            out.native.append(main)
        main.m_blocks.append(block)
        casters = None
        if self.m_has_shadows and block.m_casts:
            last = out.native_casters[-1] if out.native_casters else None
            casters = last if getattr(last, "m_is_block", False) else CBlockRun("cast")
            if casters is not last:
                out.native_casters.append(casters)
            casters.m_blocks.append(block)
        self.m_added.append((block, run_start, run_count, main, casters))

    def finish(self, local: np.ndarray) -> None:
        """Every added block's words and cull objects into the frame's instances at once (``local``: the frame's drawn
        instances, each among its batch's), and each run's slots, counts and arguments."""
        if not self.m_added:
            return
        added = self.m_added
        starts = np.array([run_start for _b, run_start, _c, _m, _k in added], np.int64)
        sizes = np.array([run_count for _b, _s, run_count, _m, _k in added], np.int64)
        blocks = [block for block, *_rest in added]
        entry_counts = np.array([len(block.m_entries) for block in blocks], np.int64)
        draw_counts = [len(block.m_draws) for block in blocks]
        entry_sizes = np.repeat(sizes, entry_counts)
        words = block_words(np.concatenate([block.m_entries for block in blocks]), np.repeat(starts, entry_counts),
                            entry_sizes, local)  # fmt: skip
        entry_slots = self.m_frame.place_words(words, entry_sizes)
        draw_entries = np.concatenate([block.m_draw_entries for block in blocks])
        draw_entries += np.repeat(exclusive_sums(entry_counts), draw_counts)
        slots, counts = entry_slots[draw_entries], np.repeat(sizes, draw_counts)
        for run, first, end in _spans([main for *_rest, main, _k in added], draw_counts):
            run.m_slots, run.m_counts = slots[first:end].tolist(), counts[first:end].tolist()
        with_casts = [k for k, (*_rest, casters) in enumerate(added) if casters is not None]
        if with_casts:
            self._casts([added[k] for k in with_casts], starts[with_casts], sizes[with_casts], local)

    def _casts(self, added: list, starts: np.ndarray, sizes: np.ndarray, local: np.ndarray) -> None:
        """The casters' cull objects of blocks added with casters (``added``: their entries; ``starts``, ``sizes``:
        their instances), placed, and each casters' run's slots and arguments."""
        cast_counts = [len(block.m_casts) for block, *_rest in added]
        rows = np.concatenate([block.m_cast_rows for block, *_rest in added])
        cast_sizes = np.repeat(sizes, cast_counts)
        objects = block_cull_objects(rows[:, :9], np.repeat(starts, cast_counts), cast_sizes, local)
        slots, arguments = self.m_frame.place_culled_rows(objects, cast_sizes, rows[:, 9])
        for run, first, end in _spans([casters for *_rest, casters in added], cast_counts):
            run.m_slots, run.m_args = slots[first:end].tolist(), arguments[first:end].tolist()
            run.m_counts = [0] * (end - first)  # the instances are the GPU's


class CLevelBlocks:
    """A view's kept blocks by batch and level (``frame`` starts a frame's ``CBlockFrame``); let go with the parts
    they hold (``clear``) and when unused (``drop_unused``)."""

    def __init__(self) -> None:
        self._m_blocks: dict[tuple, CLevelBlock] = {}

    def __len__(self) -> int:
        return len(self._m_blocks)

    def frame(self, frame, has_shadows: bool) -> CBlockFrame:
        return CBlockFrame(self, frame, has_shadows)

    def get(self, batch, built: list, level: int, places_of, store) -> CLevelBlock | None:
        key = (id(batch), level)  # pattern: ok (the block holds the batch: ``is_current`` checks it is the same)
        block = self._m_blocks.get(key)
        if block is not None and block.is_current(batch, built, store):
            return block
        block = CLevelBlock.make(batch, built, level, places_of, store)
        if block is None:
            self._m_blocks.pop(key, None)
        else:
            self._m_blocks[key] = block
        return block

    def drop_unused(self, now_frame: int) -> None:
        """The blocks not used for ``STALE_FRAMES`` let go (their module draws hold pipelines and buffers alive)."""
        for key in [key for key, block in self._m_blocks.items() if now_frame - block.m_used > STALE_FRAMES]:
            del self._m_blocks[key]

    def clear(self) -> None:
        self._m_blocks = {}
