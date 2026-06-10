"""上帝文件 · 拒绝 / 错误路径（风控、库存不足）。"""


def test_risk_reject_status_and_inventory_leak_现状_G05(
    god_isolated, elec_item, blacklist_user,
):
    """G-05 现状：风控拒单后库存已扣、预留未释放，reconcile leak=True。"""
    s = god_isolated.OrderSystem(region="cn")
    o = s.checkout([elec_item], blacklist_user)
    assert o["status"] == "rejected"
    assert o["points_earned"] == 0
    assert god_isolated._INVENTORY.get("SKU-ELEC-2") == 3  # 种子 5，扣 2
    r = god_isolated.InventoryAdmin().reconcile(god_isolated._ORDERS)
    assert r["leak"] is True
    assert "SKU-ELEC-2" in str(god_isolated._RESERVATIONS)


def test_out_of_stock_status(god_isolated):
    """库存不足时 status=out_of_stock，不扣库存。"""
    s = god_isolated.OrderSystem(region="cn")
    items = [{"sku": "SKU-ELEC-2", "price": 100, "qty": 6, "cat": "electronics", "weight": 2.0}]
    user = {"id": "u", "loyalty_points": 0}
    o = s.checkout(items, user)
    assert o["status"] == "out_of_stock"
    assert god_isolated._INVENTORY.get("SKU-ELEC-2") == 5
