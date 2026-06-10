"""结构耦合 · 全局状态 / 隐式副作用 / 模块结构可疑行为（现状）。"""

import importlib


def test_burn_points_during_dry_run_现状_B03(mod_isolated):
    """B-03 现状：checkout(dry_run=True, use_points>0) 仍扣 user 积分。"""
    items = [{"sku": "SKU-FRESH-1", "price": 20, "qty": 1, "cat": "fresh", "weight": 1.0}]
    user = {"id": "u", "loyalty_points": 100}
    mod_isolated.checkout(items, user, region="cn", dry_run=True, use_points=50)
    assert user["loyalty_points"] == 50


def test_user_dict_mutated_by_loyalty_earn_现状_B09(mod_isolated):
    """B-09 现状：loyalty.earn 就地修改 user['loyalty_points']。"""
    items = [{"sku": "SKU-FRESH-1", "price": 20, "qty": 1, "cat": "fresh", "weight": 1.0}]
    user = {"id": "u1", "loyalty_points": 100}
    o = mod_isolated.checkout(items, user, region="cn")
    assert user["loyalty_points"] == 100 + o["points_earned"]


def test_context_isolation_between_sequential_checkouts_现状_B02(mod_isolated):
    """B-02 现状（单线程）：第二次 checkout breakdown 对应第二次入参。"""
    cart_a = [{"sku": "A", "price": 10, "qty": 1, "cat": "digital", "weight": 0.1}]
    cart_b = [{"sku": "B", "price": 99, "qty": 1, "cat": "digital", "weight": 0.1}]
    user = {"id": "u", "loyalty_points": 0}
    mod_isolated.checkout(cart_a, user, region="cn", dry_run=True)
    o2 = mod_isolated.checkout(cart_b, user, region="cn", dry_run=True)
    assert o2["breakdown"]["subtotal"] == 99.0


def test_pricing_engine_circular_import_reload_现状_B07():
    """B-07 现状：pricing ↔ engine 循环 import 后模块仍可 reload 并调用 checkout。"""
    import order_engine.engine as engine_mod
    import order_engine.pricing as pricing_mod

    importlib.reload(pricing_mod)
    importlib.reload(engine_mod)
    assert callable(engine_mod.checkout)
