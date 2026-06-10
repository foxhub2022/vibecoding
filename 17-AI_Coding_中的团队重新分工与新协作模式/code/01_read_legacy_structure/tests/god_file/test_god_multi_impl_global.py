"""上帝文件 · 多套实现并存、工具函数、全局状态可疑行为（现状）。"""


def test_calc_v1_percent_ge_vs_checkout_gt_现状_G08(god_isolated):
    """G-08 现状：calc_v1 percent 阈值用 >=，checkout 用 >，恰好等于时不一致。"""
    items = [{"price": 100, "qty": 1, "cat": "digital"}]
    user = {"id": "u"}
    v1 = god_isolated.calc_v1(items, user, "PCT10", "cn")
    checkout_total = god_isolated.OrderSystem(region="cn").checkout(
        items, user, coupon="PCT10", dry_run=True,
    )["total"]
    assert v1 == 90.0
    assert checkout_total == 100.0
    assert v1 != checkout_total


def test_country_to_region_silent_fallback_现状_G12(god_isolated):
    """G-12 现状：CA→us、NZ→au、未知→cn 静默兜底。"""
    assert god_isolated.country_to_region("CA") == "us"
    assert god_isolated.country_to_region("NZ") == "au"
    assert god_isolated.country_to_region("XX") == "cn"
    assert god_isolated.country_to_region(None) == "cn"


def test_cache_always_empty_现状_G09(god_isolated):
    """G-09 现状：_CACHE 从未被写入，checkout 后仍为空 dict。"""
    s = god_isolated.OrderSystem(region="cn")
    s.checkout(
        [{"price": 10, "qty": 1, "cat": "digital"}],
        {"id": "u", "loyalty_points": 0},
    )
    assert god_isolated._CACHE == {}


def test_settlement_reconciler_seven_paths_differ_现状(god_isolated):
    """七套结算路径数值不一致（SettlementReconciler spread=43.38）。"""
    items = [{"sku": "SKU-BOOK-1", "price": 30, "qty": 5, "cat": "book", "weight": 0.4}]
    user = {"id": "u", "vip": True, "vip_level": 2, "loyalty_points": 0}
    r = god_isolated.SettlementReconciler().run(items, user, region="cn", coupon="PCT10")
    assert r["all_agree"] is False
    assert r["spread"] == 43.38
    assert set(r["distinct_values"]) == {92.0, 102.6, 114.0, 135.38}
