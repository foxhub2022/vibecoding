"""上帝文件 · 计价 / 税 / 积分 / 运费可疑行为（现状）。"""


def test_eu_electronics_double_discount_现状_G01(god_isolated):
    """G-01 现状：EU electronics qty>=2 叠加两次 0.95 → line=180.5。"""
    s = god_isolated.OrderSystem(region="eu")
    items = [{"sku": "SKU-ELEC-1", "price": 100, "qty": 2, "cat": "electronics", "weight": 1.0}]
    user = {"id": "u", "loyalty_points": 0}
    o = s.checkout(items, user, dry_run=True)
    assert abs(o["items"][0]["line"] - 180.5) < 0.01


def test_quote_vs_checkout_shipping_threshold_现状_G02(god_isolated):
    """G-02 现状：quote 用税前 sub 判免运，checkout 用税后 t 判免运，结果不同。"""
    s = god_isolated.OrderSystem(region="eu")
    items = [{"sku": "X", "price": 180, "qty": 1, "cat": "digital", "weight": 1.0}]
    user = {"id": "u", "loyalty_points": 0}
    quote_total = s.quote(items, user)
    o = s.checkout(items, user, dry_run=True)
    assert quote_total == 235.0
    assert o["total"] == 216.0
    assert o["breakdown"]["shipping"] == 0.0


def test_points_base_us_after_tax_eu_pre_tax_现状_G03(god_isolated):
    """G-03 现状：us 积分按税后，eu 按税前（VIP2 bonus=1.1）。"""
    items = [{"sku": "X", "price": 100, "qty": 1, "cat": "digital", "weight": 1.0}]
    user = {"id": "u", "vip": True, "vip_level": 2, "loyalty_points": 0}
    us_o = god_isolated.OrderSystem(region="us").checkout(items, user.copy(), dry_run=True)
    god_isolated.reset_state()
    eu_o = god_isolated.OrderSystem(region="eu").checkout(items, user.copy(), dry_run=True)
    assert us_o["points_earned"] == 112  # int(102.6 * 1.1)
    assert eu_o["points_earned"] == 104  # int(95.0 * 1.1)


def test_tax_exempt_categories_unused_in_checkout_现状_G06(god_isolated):
    """G-06 现状：us book 在 TAX_EXEMPT 中定义，checkout 仍收 8% 税。"""
    s = god_isolated.OrderSystem(region="us")
    items = [{"sku": "SKU-BOOK-1", "price": 100, "qty": 1, "cat": "book", "weight": 0.4}]
    user = {"id": "u", "loyalty_points": 0}
    o = s.checkout(items, user, dry_run=True)
    assert abs(o["breakdown"]["tax"] - 8.0) < 0.01
