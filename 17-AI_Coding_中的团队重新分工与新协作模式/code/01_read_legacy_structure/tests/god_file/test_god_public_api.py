"""上帝文件 · Public API / 主链路 / 返回结构。"""


def test_checkout_happy_path_confirmed_total(god_isolated, sample_cart, sample_vip_user):
    """GF-T01：主链路 checkout 返回 confirmed 与已验证 total。"""
    s = god_isolated.OrderSystem(region="cn")
    o = s.checkout(sample_cart, sample_vip_user, coupon="PCT10", use_points=200)
    assert o["status"] == "confirmed"
    assert o["total"] == 146.77
    assert o["breakdown"]["subtotal_after_cat"] == 174.0


def test_checkout_return_structure_keys(god_isolated, sample_cart, sample_vip_user):
    """GF-T01 扩展：checkout 返回 dict 字段集合（下游绑定面）。"""
    s = god_isolated.OrderSystem(region="cn")
    o = s.checkout(sample_cart, sample_vip_user, coupon="PCT10", dry_run=True)
    assert set(o.keys()) == {
        "id", "user", "region", "items", "total", "status",
        "points_earned", "points_used", "currency", "breakdown",
    }
    assert o["region"] == "cn"
    assert o["user"] == "u1"
    assert isinstance(o["items"], list)
    assert isinstance(o["breakdown"], dict)


def test_dispatch_checkout_public_api(god_isolated):
    """dispatch_checkout 统一入口返回完整订单 dict（非 legacy v1 路径）。"""
    items = [{"price": 100, "qty": 1, "cat": "digital", "weight": 0.5}]
    user = {"id": "u", "loyalty_points": 0}
    o = god_isolated.dispatch_checkout(items, user, region="cn")
    assert "total" in o
    assert "status" in o
    assert o["status"] == "confirmed"


def test_quote_public_api_returns_float(god_isolated):
    """OrderSystem.quote 返回 round 后的 float（含运费，sub=50 未达免运门槛）。"""
    items = [{"price": 50, "qty": 1, "cat": "digital", "weight": 0.5}]
    user = {"id": "u", "loyalty_points": 0}
    total = god_isolated.OrderSystem(region="cn").quote(items, user)
    assert isinstance(total, float)
    assert total == 59.0  # 50 + shipping(base8 + 0.5kg*2)


def test_vip_level_0_no_discount_现状(god_isolated):
    """VIP lv=0 现状：vip=True 但无档位匹配内联分支 → after_vip 等于 subtotal。"""
    items = [{"price": 100, "qty": 1, "cat": "digital", "weight": 0.5}]
    user = {"id": "u", "vip": True, "vip_level": 0, "loyalty_points": 0}
    o = god_isolated.OrderSystem(region="cn").checkout(items, user, dry_run=True)
    assert o["breakdown"]["subtotal_after_cat"] == 100.0
    assert o["breakdown"]["after_vip"] == 100.0


def test_vip_level_6_fallback_to_tier_5_现状(god_isolated):
    """VIP lv=6 现状：>=5 档 fallback → after_vip = subtotal * 0.85。"""
    items = [{"price": 100, "qty": 1, "cat": "digital", "weight": 0.5}]
    user = {"id": "u", "vip": True, "vip_level": 6, "loyalty_points": 0}
    o = god_isolated.OrderSystem(region="cn").checkout(items, user, dry_run=True)
    assert o["breakdown"]["after_vip"] == 85.0
    assert o["total"] == 94.0  # 85 + shipping(9)，未达免运门槛
