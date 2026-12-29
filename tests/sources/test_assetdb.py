"""``sources.assetdb``: the number readers every module shares."""

import pytest

from annotoolbox.sources.assetdb import decimal, goods_tons, number, optional_int


def test_optional_int_reads_a_whole_number_text_signed_or_gives_the_default():
    assert optional_int("12") == 12 and optional_int(" -3 ") == -3 and optional_int(7) == 7
    assert optional_int(None) is None and optional_int("", 0) == 0 and optional_int("x", 7) == 7
    assert optional_int("1.5", -1) == -1  # a fraction is no whole number (``number`` cuts it)


def test_number_is_whole_and_falls_back():
    assert number("4096") == 4096 and number("1.9") == 1 and number(None, 7) == 7
    assert number("", 3) == 3 and number("x", 2) == 2


def test_decimal_keeps_the_fraction_and_the_callers_default():
    assert decimal("0.5") == 0.5 and decimal(2) == 2.0
    assert decimal(None, 1.0) == 1.0 and decimal("", 1.0) == 1.0 and decimal("x") == 0.0


def test_goods_are_whole_tons_rounded_up_and_a_cost_never_vanishes():
    assert [goods_tons(k) for k in (3000, 1500, 2500, 20, 1001)] == [3, 2, 3, 1, 2]  # not Python's half-to-even
    assert goods_tons(0) == 0


def test_nan_and_inf_are_no_number_and_do_not_crash_the_whole_number_reader():
    from annotoolbox.sources import assetdb

    with pytest.warns(RuntimeWarning, match="no number a game value holds"):  # said, not dropped silently
        assert assetdb.decimal("nan", 3.0) == 3.0 and assetdb.decimal("inf", 3.0) == 3.0
        assert assetdb.number("inf", 4) == 4 and assetdb.number("nan", 4) == 4
    assert assetdb.decimal("0.5") == 0.5 and assetdb.number("1.0") == 1 and assetdb.number("junk", 2) == 2


def test_the_local_number_readers_follow_the_assetdb_rules():
    from xml.etree import ElementTree as ET

    from annotoolbox.models.cfg import cfg2070
    from annotoolbox.models.particles import particles2070
    from annotoolbox.sources import enums117, propdefaults2070, toolone

    assert enums117._int(" -5 ") == -5 and enums117._int("x") == 0
    assert propdefaults2070._int("7") == 7 and propdefaults2070._int("no") is None
    assert toolone._parse_int("12") == 12 and toolone._parse_int(None) is None
    assert particles2070._float("nan", 2.0) == 2.0 and particles2070._float("0.5") == 0.5
    element = ET.fromstring("<X><A>1.0</A><B>inf</B></X>")
    assert cfg2070._int(element, "A", 9) == 1 and cfg2070.child_float(element, "B", 3.0) == 3.0
