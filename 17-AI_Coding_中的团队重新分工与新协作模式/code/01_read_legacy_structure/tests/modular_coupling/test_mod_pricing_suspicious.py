"""结构耦合 · 计价 / 券 / 积分 / 区域规则可疑行为（现状）。"""


def test_coupon_fixed_ge_vs_percent_gt_现状_B08(mod_isolated):
    """B-08 现状：fixed 阈值 >= 触发，percent 阈值 > 不触发（total=100）。"""
    items = [{"sku": "x", "price": 100, "qty": 1, "cat": "digital", "weight": 0.1}]
    user = {"id": "u", "loyalty_points": 0}
    assert mod_isolated.quote(items, user, coupon="FIX10", region="cn") == 90.0
    assert mod_isolated.quote(items, user, coupon="PCT10", region="cn") == 100.0


def test_loyalty_own_subtotal_book_points_现状_B06(mod_isolated):
    """B-06 现状：book qty=5 计价 0.8，积分暗算 0.95 → points_earned=47。"""
    items = [{"sku": "SKU-BOOK-1", "price": 10, "qty": 5, "cat": "book", "weight": 0.4}]
    user = {"id": "u1", "loyalty_points": 0}
    o = mod_isolated.checkout(items, user, region="cn")
    assert o["points_earned"] == 47


def test_eu_region_round_per_item_line_现状(mod_isolated):
    """EU region：line_item price round(p, 2)。"""
    items = [{"sku": "x", "price": 0.1 + 0.2, "qty": 1, "cat": "clothing", "weight": 1.0}]
    user = {"id": "u", "loyalty_points": 0}
    o = mod_isolated.checkout(items, user, region="eu", dry_run=True)
    assert o["items"][0]["line"] == 0.3
