"""结构耦合 · Public API / 主链路 / 返回结构 / 持久化。"""


def test_checkout_happy_path_confirmed_total(mod_isolated, sample_cart, sample_vip_user):
    """MC-T01：主链路 checkout（无 use_points）返回 confirmed 与已验证 total。"""
    o = mod_isolated.checkout(sample_cart, sample_vip_user, coupon="PCT10", region="cn")
    assert o["status"] == "confirmed"
    assert o["total"] == 148.77
    assert o["points_earned"] == 196


def test_checkout_return_structure_keys(mod_isolated, sample_cart, sample_vip_user):
    """MC-T01 扩展：checkout 返回 dict 字段集合（含 risk）。"""
    o = mod_isolated.checkout(sample_cart, sample_vip_user, coupon="PCT10", region="cn", dry_run=True)
    assert set(o.keys()) == {
        "id", "user", "region", "items", "total", "status", "risk",
        "points_earned", "points_used", "currency", "breakdown",
    }


def test_quote_public_api_is_dry_run_checkout(mod_isolated, sample_cart, sample_vip_user):
    """quote() 等价于 checkout(..., dry_run=True) 的 total。"""
    from order_engine import store

    before = len(store.all_orders())
    q = mod_isolated.quote(sample_cart, sample_vip_user, coupon="PCT10", region="cn")
    o = mod_isolated.checkout(sample_cart, sample_vip_user, coupon="PCT10", region="cn", dry_run=True)
    assert q == o["total"]
    assert len(store.all_orders()) == before


def test_reset_all_public_api_clears_orders(mod_isolated, sample_cart, sample_vip_user):
    """reset_all() 清库后订单数为 0。"""
    mod_isolated.checkout(sample_cart, sample_vip_user, region="cn")
    mod_isolated.reset_all()
    assert len(mod_isolated.store.all_orders()) == 0


def test_sequential_order_ids_increment(mod_isolated):
    """连续 checkout：序列号递增，落库 2 单。"""
    from order_engine import store

    items = [{"sku": "SKU-FRESH-1", "price": 20, "qty": 1, "cat": "fresh", "weight": 1.0}]
    o1 = mod_isolated.checkout(items, {"id": "a", "loyalty_points": 0}, region="cn")
    o2 = mod_isolated.checkout(items, {"id": "b", "loyalty_points": 0}, region="cn")
    assert o1["id"] < o2["id"]
    assert len(store.all_orders()) == 2
