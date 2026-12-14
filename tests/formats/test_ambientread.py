"""Blocks of 117's ambient files (formats/ambientread.py): values that close with ``</>``."""

from annotoolbox.formats.ambientread import block, block_number, block_vector

TEXT = (
    "<Ambient><Water><OffshoreWaveFetch>80000</>\n<WaveSeed>51</>\n<WaterColorDeep><x>0.09</>\n<y>0.17</>\n"
    "<z>0.25</>\n</>\n</>\n<Info><WaveSeed>7</>\n</></>"
)


def test_a_block_is_the_text_inside_the_first_tag_of_that_name_with_its_nested_closes():
    water = block(TEXT, "Water")
    assert "<WaterColorDeep>" in water and "<Info>" not in water
    assert block(TEXT, "WaveSeed") == "51"  # the first one, not the Info block's
    assert block(TEXT, "Missing") == ""


def test_a_number_is_read_and_the_default_stands_for_a_missing_or_empty_tag():
    assert block_number(block(TEXT, "Water"), "OffshoreWaveFetch") == 80000.0
    assert block_number(TEXT, "Missing") == 0.0 and block_number(TEXT, "Missing", 2.5) == 2.5
    assert block_number("<A></>", "A", 4.0) == 4.0


def test_a_vector_is_read_per_axis_and_a_missing_one_gives_the_default():
    assert block_vector(TEXT, "WaterColorDeep") == (0.09, 0.17, 0.25)
    assert block_vector("<V><x>1</>\n</>", "V", (5.0, 6.0, 7.0)) == (1.0, 6.0, 7.0)
    assert block_vector(TEXT, "Missing", (1.0, 2.0, 3.0)) == (1.0, 2.0, 3.0)


def test_text_that_never_closes_its_block_gives_nothing():
    assert block("<A><B>1</>", "A") == ""
