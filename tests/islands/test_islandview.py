"""The editor's ground look reads the material maps the way the island build's encoder writes them."""

import numpy as np
import pytest
from tests.fakes import FakeFiles
from tests.formats.formatfakes import write_packed_mod

from annotoolbox.islands.islandground import CGroundMixin
from annotoolbox.islands.islandview import CFiles, CIslandView
from annotoolbox.islands.materialorder import ranks

SET = "data/base/graphics/material_sets/test.xml"
LISTED = [7, 3, 11, 5]  # the set's draw order: not the IDs' and not any slot order


class FakeEncoder(CGroundMixin):
    """The island build's encoder over weights given, as ``groundedit`` uses it."""

    def __init__(self, mats, weights, rank) -> None:
        self._mats, self._weights, self.material_rank = mats, weights, rank

    def material_weights(self, texels_per_tile, material_of):
        return self._mats, self._weights


class FakeMaps(CIslandView):
    """An island view over material maps already in hand."""

    def __init__(self, ids, alphas, listed) -> None:
        body = "".join(f"<Material><ID>{m}</>\n<FileName>data/m/{m}.xml</>\n</>\n" for m in listed)
        self.files, self.material_set = FakeFiles({SET: f"<MaterialSet>{body}</MaterialSet>".encode()}), SET
        self._maps = ids, alphas

    def material_maps(self):
        return self._maps


def _ground(seed: int) -> np.ndarray:
    """Four grounds per texel, some of them zero, in smooth-ish patches (a block of 2 x 2 texels keeps its mix)."""
    rng = np.random.default_rng(seed)
    raw = rng.random((4, 8, 8)) ** 3
    raw[rng.random((4, 8, 8)) < 0.3] = 0
    raw[0] += 0.01  # something stands everywhere
    raw = np.repeat(np.repeat(raw, 2, axis=1), 2, axis=2)
    return (raw / raw.sum(axis=0)).astype(np.float32)


@pytest.mark.parametrize("listed", [LISTED, sorted(LISTED)])
def test_the_editor_reads_the_ground_in_the_order_the_encoder_wrote_it(listed):
    mats = sorted(LISTED)
    weights = _ground(1)
    ids, alphas, _ = FakeEncoder(mats, weights, ranks(listed)).encode_materials(8, {}, 2)

    mids, wts = FakeMaps(ids, alphas, listed).weights()

    read = {m: np.where(mids == m, wts, 0).sum(axis=0) for m in mats}
    for k, m in enumerate(mats):
        assert np.abs(read[m] - weights[k]).max() < 0.1, m  # 5-bit opacities, stacked
    assert np.allclose(sum(read.values()), 1.0, atol=1e-5)
    assert (np.argmax([read[m] for m in mats], axis=0) == weights.argmax(axis=0)).mean() > 0.97


def test_a_packed_mod_is_read_like_a_loose_one(tmp_path):
    root = write_packed_mod(tmp_path / "mod", {"data/own/a.cfg": b"a"}, {"data/own/m/b.rdm": b"b"})
    files = CFiles(FakeFiles({"data/own/m/b.rdm": b"game"}), root)
    assert files.read("data/own/m/b.rdm") == b"b" and files.where("data/own/m/b.rdm") == "mod"
    assert files.mod_paths(".rdm") == ["data/own/m/b.rdm"] and files.exists("data/own/m/b.rdm")
    assert CFiles(FakeFiles(), root, exclude=("data/own/m/",)).mod_paths(".rdm") == []
    (root / "data/own/archives/models-00.rda").write_bytes(b"not an archive")
    files.refresh()
    assert files.m_unreadable == ["data/own/archives"] and files.read("data/own/m/b.rdm") == b"game"
