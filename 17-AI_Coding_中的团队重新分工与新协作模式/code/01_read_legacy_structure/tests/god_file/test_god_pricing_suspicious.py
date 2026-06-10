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


def test_freeship_coupon_zero_shipping_现状(god_isolated):
    """FREESHIP 现状：force_freeship 生效，sub=50 未达免运门槛仍 shipping=0。"""
    items = [{"sku": "X", "price": 50, "qty": 1, "cat": "digital", "weight": 1.0}]
    user = {"id": "u", "loyalty_points": 0}
    o = god_isolated.OrderSystem(region="cn").checkout(items, user, coupon="FREESHIP", dry_run=True)
    assert o["breakdown"]["after_coupon"] == 50.0
    assert o["breakdown"]["shipping"] == 0.0
    assert o["total"] == 50.0


def test_bogo_cheapest_by_discounted_unit_现状_G11(god_isolated):
    """G-11 现状：BOGO 按折后单价选最便宜一件，B2(20) 而非 B1(28.5/件)。"""
    items = [
        {"sku": "B1", "price": 30, "qty": 2, "cat": "book", "weight": 0.4},
        {"sku": "B2", "price": 20, "qty": 1, "cat": "book", "weight": 0.4},
    ]
    user = {"id": "u", "loyalty_points": 0}
    o = god_isolated.OrderSystem(region="cn").checkout(items, user, coupon="BOGO", dry_run=True)
    assert o["breakdown"]["subtotal_after_cat"] == 77.0
    assert o["breakdown"]["after_coupon"] == 57.0  # 77 - 20
