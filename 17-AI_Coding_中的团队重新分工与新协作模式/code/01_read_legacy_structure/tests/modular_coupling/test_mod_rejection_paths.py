"""结构耦合 · 拒绝 / 错误路径（风控、库存不足）。"""


def test_risk_reject_inventory_leak_现状_B05(mod_isolated, elec_item, blacklist_user):
    """B-05 现状：风控拒单后库存已扣，reconcile leak=True。"""
    from order_engine import inventory

    o = mod_isolated.checkout([elec_item], blacklist_user, region="cn")
    assert o["status"] == "rejected"
    assert o["risk"] >= 80
    assert inventory.all_stock()["SKU-ELEC-2"] == 3
    r = inventory.reconcile()
    assert r["leak"] is True
    assert "ORD-" in next(iter(r["orphan_reservations"]))


def test_out_of_stock_status(mod_isolated):
    """库存不足 → out_of_stock。"""
    from order_engine import inventory

    items = [{"sku": "SKU-ELEC-2", "price": 100, "qty": 6, "cat": "electronics", "weight": 2.0}]
    user = {"id": "u", "loyalty_points": 0}
    o = mod_isolated.checkout(items, user, region="cn")
    assert o["status"] == "out_of_stock"
    assert inventory.all_stock()["SKU-ELEC-2"] == 5
