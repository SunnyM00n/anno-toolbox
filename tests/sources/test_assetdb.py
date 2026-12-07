"""``sources.assetdb``: the number readers every module shares."""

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
