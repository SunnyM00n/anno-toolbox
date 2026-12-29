"""The catalogue of services (``suite.apps.services``): names, versions, the contracts' fields and the value types."""

from __future__ import annotations

import pytest

from annotoolbox.suite.apps import services


@pytest.mark.parametrize(
    ("ref", "expected"),
    [
        ("file.view", ("file.view", 1, 0)),
        ("file.view@1", ("file.view", 1, 0)),
        ("island.render_view@2.3", ("island.render_view", 2, 3)),
    ],
)
def test_a_reference_reads_as_name_major_and_minor(ref, expected):
    assert services.parse_ref(ref) == expected


@pytest.mark.parametrize("ref", ["", "view", "File.view", "file.view@", "file.view@x", "file..view", "file.view@1.2.3"])
def test_a_text_that_is_no_service_name_is_refused(ref):
    with pytest.raises(ValueError, match="not a service name"):
        services.parse_ref(ref)


def test_a_catalogued_name_is_known_in_its_major_version_only():
    assert services.is_known("file.view@1.0")
    assert not services.is_known("file.view@2")
    assert not services.is_known("no.such_service")
    assert not services.is_known("not a name")


def test_every_contract_has_a_kind_a_doc_line_and_a_key_of_its_own_name():
    for name, contract in services.CATALOGUE.items():
        assert contract.name == name
        assert contract.kind in services.KINDS
        assert contract.doc.endswith(".")
    assert len(services.CATALOGUE) == len(services.CONTRACTS)


def test_the_names_are_listed_by_kind():
    assert "settings.changed" in services.names(services.EVENT)
    assert "settings.changed" not in services.names(services.QUERY)
    assert services.names() == sorted(services.CATALOGUE)


def test_a_request_that_fits_its_schema_has_no_problems():
    schema = {"game": "str", "paths": "str[]", "ref": "SDocRef", "size": "int[2]", "text": "str|null"}
    payload = {
        "game": "anno117",
        "paths": ["a"],
        "ref": services.SDocRef("anno117", "cfg"),
        "size": [3, 4],
        "text": None,
    }
    assert services.validate(payload, schema) == []


@pytest.mark.parametrize(
    ("payload", "text"),
    [
        ({"game": 1}, "field 'game' is not str"),
        ({"game": True}, "field 'game' is not str"),
        ({}, "field 'game' is missing"),
        ({"game": "x", "extra": 1}, "field 'extra' is not in the contract"),
        ([], "not an object"),
    ],
)
def test_a_payload_that_breaks_the_schema_names_the_field(payload, text):
    assert text in "; ".join(services.validate(payload, {"game": "str"}))


@pytest.mark.parametrize(
    ("value", "type_name", "is_match"),
    [
        (3, "int", True),
        (True, "int", False),
        ([1, 2], "int[2]", True),
        ([1], "int[2]", False),
        ([services.SGameFile("g", "p")], "SGameFile[]", True),
        (["x"], "SGameFile[]", False),
        (None, "str|null", True),
        (None, "str", False),
        (b"x", "bytes", True),
        ("x", "NoSuchType", False),
    ],
)
def test_a_value_is_matched_to_a_schema_type(value, type_name, is_match):
    assert services.matches(value, type_name) is is_match


def test_a_contract_without_written_fields_takes_any_object():
    assert services.validate({"anything": 1}, None) == []
    assert services.validate(5, None)


def test_the_value_types_are_frozen_plain_data():
    image = services.SImage(2, 1, "rgba8", bytes(8))
    with pytest.raises(AttributeError):
        image.width = 3
    assert services.SDocRef("anno117", "cfg", path="a.cfg").guid == 0
