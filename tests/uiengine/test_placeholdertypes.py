"""What the preview makes up for a value the running game gives, named by its use: a comparison holds what it is held
against, a condition is a flag, a text is a plainly marked sample (docs/ui/117/coverage.md "Placeholders shown")."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.uiengine import operators, placeholders, previewdefaults

HASH = {op.name: key for key, op in operators.OPERATORS.items()}
SINGLE, SHARED = previewdefaults.SDefaults(), previewdefaults.SDefaults(session="multi")


def _binding(operator: str, *sources, target=("float", "Target")):
    ends = [
        SimpleNamespace(kind="path", ids=[1], value=None, **{"name": name}) for name in sources if isinstance(name, str)
    ]
    ends = [SimpleNamespace(kind="path", ids=[1], value=None, name=s) if isinstance(s, str) else s for s in sources]
    return SimpleNamespace(
        operator=HASH[operator], sources=ends, targets=[SimpleNamespace(kind="path", ids=[2], name="t")]
    )


def _describe(target):
    def describe(end):
        return target if getattr(end, "name", None) == "t" else (getattr(end, "vtype", "value"), end.name)

    return describe


def _constant(value):
    return SimpleNamespace(kind="constant", ids=[], value=(4096, value), name="")


def _guess(binding, index, defaults=None):
    return placeholders.guess(binding, index, _describe(("bool", "Visible")), False, defaults)


def test_a_source_held_against_a_text_is_a_picture_name_not_a_flag():
    binding = _binding("NotEqual", "Icon", _constant(""))
    value = _guess(binding, 0)
    assert isinstance(value, str) and value == placeholders.PICTURE + "Icon"


def test_a_number_compared_stays_the_flag_its_target_makes_it():
    """Typed as numbers, two equal samples (a scroll's content and visible size) compare equal: 45 elements more went
    wrong over ten scenes against the running game, so a number is not typed by its use (coverage.md "Placeholders shown")."""
    for operator, name in (("NotEqual", "Cost"), ("Greater", "ContentSize")):
        assert _guess(_binding(operator, name, _constant(0.0)), 0) is True


def test_a_source_held_against_an_own_text_takes_its_type():
    other = SimpleNamespace(kind="own", ids=[3], value=None, name="Title", vtype="string")
    value = _guess(_binding("NotEqual", "Header_Title", other), 0)
    assert isinstance(value, str) and value in placeholders.FILLERS
    picture = SimpleNamespace(kind="own", ids=[3], value=None, name="Icon", vtype="picture")
    assert _guess(_binding("Equal", "Icon", picture), 0) == placeholders.PICTURE + "Icon"


def test_a_condition_is_a_flag_named_by_the_defaults_whatever_it_writes():
    for operator, index in (("IfTrueFalseAssign", 2), ("IfFalseAssign", 1), ("IfTrueAssign", 1)):
        sources = [_constant(0.0), _constant(1.0), _constant(2.0)][:index] + ["IsMultiplayer"]
        binding = _binding(operator, *sources)
        assert _guess(binding, index, SINGLE) is False
        assert _guess(binding, index, SHARED) is True


def test_a_flag_in_a_logical_operator_is_named_by_the_defaults():
    binding = _binding("LogicalAnd", "ConsumeGamepadEvents", "IsOpen")
    assert _guess(binding, 0, SINGLE) is False
    assert _guess(binding, 0, previewdefaults.SDefaults(input="xbox")) is True


def test_the_texts_the_preview_makes_up_are_plainly_samples():
    assert all("lorem" not in text.lower() for text in placeholders.FILLERS)
    assert all(placeholders.is_filler(text) for text in placeholders.TEXTS.values())
    assert len(set(placeholders.TEXTS.values())) == 3  # a header, a line and a description differ


def test_a_text_that_shows_a_time_is_a_time():
    assert placeholders.text_for("Timer") == placeholders.SAMPLE_TIME
    assert placeholders.text_for("RemainingDuration") == placeholders.SAMPLE_TIME
    assert placeholders.is_filler(placeholders.SAMPLE_TIME)  # a recorded text replaces it
    assert placeholders.text_for("Description") == placeholders.TEXTS["long"]


def test_the_flag_input_of_an_operator_is_told_in_one_place():
    assert [
        placeholders.condition_input(name) for name in ("IfTrueAssign", "IfFalseAssign", "IfTrueFalseAssign", "Assign")
    ] == [1, 1, 2, None]
    assert (
        placeholders.condition_inputs("IfTrueFalseAssign", 3) == (2,)
        and placeholders.condition_inputs("IfFalseAssign", 1) == ()
    )
    assert placeholders.condition_inputs("LogicalAnd", 3) == (0, 1, 2) and placeholders.condition_inputs("Add", 2) == ()
