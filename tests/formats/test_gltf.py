"""The glTF reader's error and URI handling (formats/gltf) on synthetic files."""

import struct

import pytest

from annotoolbox.formats.gltf import CBuilder, CGltfError, SGltf, parse_glb, read_gltf


def _builder():
    b = CBuilder()
    b.view(b"\1\2\3\4")
    return b


def test_a_buffer_named_with_a_space_and_an_umlaut_is_found(tmp_path):
    files = _builder().files(tmp_path / "my model ä.gltf", "gltf")
    for path, data in files.items():
        path.write_bytes(data)
    assert " " not in files[tmp_path / "my model ä.gltf"].decode().split('"uri"')[1].split('"')[1]
    assert read_gltf(tmp_path / "my model ä.gltf").buffers[0].startswith(b"\1\2\3\4")


def test_a_buffer_named_as_it_is_still_reads(tmp_path):
    (tmp_path / "a b.bin").write_bytes(b"\1\2\3\4")
    (tmp_path / "a.gltf").write_text('{"asset":{"version":"2.0"},"buffers":[{"byteLength":4,"uri":"a b.bin"}]}')
    assert read_gltf(tmp_path / "a.gltf").buffers == [b"\1\2\3\4"]


def _accessor(count, view=None, **accessor) -> SGltf:
    doc = {"accessors": [{"componentType": 5126, "type": "VEC3", "count": count, **accessor}]}
    if view is not None:
        doc["bufferViews"] = [{"buffer": 0, "byteLength": 48, **view}]
        doc["accessors"][0]["bufferView"] = 0
    return SGltf(doc, [bytes(48)])


def test_an_accessor_over_a_view_reads_its_elements_and_a_stride_of_the_element_size_or_more_is_kept():
    assert len(_accessor(4, {}).values(0)) == 4
    assert len(_accessor(2, {"byteStride": 24}).values(0)) == 2


@pytest.mark.parametrize("stride", [0, 4, 11])
def test_a_stride_below_the_element_size_is_a_gltf_error_not_overlapping_elements(stride):
    with pytest.raises(CGltfError, match="stride"):
        _accessor(10, {"byteStride": stride}).values(0)  # stride 0 once read ten times the first element


def test_a_count_beyond_its_view_or_without_a_view_is_a_gltf_error():
    with pytest.raises(CGltfError, match="past the end"):
        _accessor(5, {}).values(0)  # five elements of twelve bytes in a view of 48
    with pytest.raises(CGltfError, match="count"):
        _accessor(400_000_000).values(0)  # no view: zeros for every element
    with pytest.raises(CGltfError, match="count"):
        _accessor(-1, {}).values(0)
    assert _accessor(3).values(0) == [(0, 0, 0)] * 3  # an accessor without a view is zeros, as the specification says


def test_an_accessor_the_document_lacks_is_a_gltf_error_not_a_key_error():
    with pytest.raises(CGltfError, match="accessor 7"):
        SGltf({"asset": {"version": "2.0"}}, []).values(7)
    with pytest.raises(CGltfError, match="accessor 3"):
        _accessor(1).values(3)
    with pytest.raises(CGltfError, match="accessor 0"):
        SGltf({"accessors": [{"count": 1}]}, []).values(0)  # no type or component


def test_a_sparse_accessor_naming_an_element_it_does_not_have_is_a_gltf_error():
    data = struct.pack("<H", 9) + struct.pack("<3f", 1, 2, 3)  # element 9 of three
    doc = {
        "accessors": [
            {
                "componentType": 5126,
                "type": "VEC3",
                "count": 3,
                "sparse": {
                    "count": 1,
                    "indices": {"bufferView": 0, "componentType": 5123},
                    "values": {"bufferView": 1},
                },
            }
        ],
        "bufferViews": [{"buffer": 0, "byteLength": 2}, {"buffer": 0, "byteOffset": 2, "byteLength": 12}],
    }
    with pytest.raises(CGltfError, match="element 9"):
        SGltf(doc, [data]).values(0)
    doc["accessors"][0]["sparse"]["count"] = 99
    with pytest.raises(CGltfError, match="sparse"):
        SGltf(doc, [data]).values(0)
    doc["accessors"][0]["sparse"]["count"] = 1
    doc["accessors"][0]["sparse"]["indices"]["componentType"] = 5122  # a signed index: -1 would be the last element
    with pytest.raises(CGltfError, match="element -1"):
        SGltf(doc, [struct.pack("<h", -1) + data[2:]]).values(0)


def test_a_cut_short_glb_is_a_gltf_error():
    with pytest.raises(CGltfError):
        parse_glb(b"glTF\2\0\0\0")


def test_a_glb_with_broken_json_is_a_gltf_error():
    body = b"{nope}   "
    chunk = struct.pack("<I4s", len(body), b"JSON") + body
    data = struct.pack("<4sII", b"glTF", 2, 12 + len(chunk)) + chunk
    with pytest.raises(CGltfError):
        parse_glb(data)
