import re

from annotoolbox.gamedata.patterns.game117.kinds import goods


def _selector(name):
    return next(k for k in goods.KINDS if k.name == name).selectors[0]


def test_the_good_and_need_kinds_pick_the_goods_and_not_the_money_and_permits():
    product = _selector("goods-product")
    assert re.search(product.names, "Good Wheat")
    assert not re.search(product.names, "Guesthouse Permit")
    assert re.search(_selector("goods-need").names, "Need Roman Food Bread")


def test_item_kinds_pick_specialists_and_captains():
    effect = _selector("item-effect")
    assert re.search(effect.names, "Captain Combat Damage 01")
    assert not re.search(effect.names, "TestItem QC")
    assert _selector("item-ui").template == "ItemWithUI"
