"""上帝文件 · dry_run、事件、审计日志。"""


def test_dry_run_confirmed_no_persist(god_isolated):
    """dry_run=True 且 confirmed：不写 orders、不 emit order_confirmed。"""
    s = god_isolated.OrderSystem(region="cn")
    items = [{"sku": "SKU-FRESH-1", "price": 20, "qty": 1, "cat": "fresh", "weight": 1.0}]
    user = {"id": "u", "loyalty_points": 0}
    before_orders = len(god_isolated._ORDERS)
    before_events = len(list(god_isolated._EVENTS))
    s.checkout(items, user, dry_run=True)
    assert len(god_isolated._ORDERS) == before_orders
    assert len(list(god_isolated._EVENTS)) == before_events


def test_dry_run_rejected_still_emits_order_rejected_现状_G04(
    god_isolated, elec_item, blacklist_user,
):
    """G-04 现状：dry_run=True 风控拒绝仍写入 order_rejected 事件。"""
    before = len(list(god_isolated._EVENTS))
    god_isolated.OrderSystem(region="cn").checkout(
        [elec_item], blacklist_user, dry_run=True,
    )
    assert len(list(god_isolated._EVENTS)) == before + 1
    assert list(god_isolated._EVENTS)[-1]["kind"] == "order_rejected"


def test_confirmed_emits_order_confirmed_and_audit(god_isolated):
    """confirmed 下单：emit order_confirmed + audit notify。"""
    s = god_isolated.OrderSystem(region="cn")
    items = [{"sku": "SKU-FRESH-1", "price": 20, "qty": 1, "cat": "fresh", "weight": 1.0}]
    user = {"id": "u", "loyalty_points": 0}
    before_e = len(list(god_isolated._EVENTS))
    before_a = len(list(god_isolated._AUDIT_LOG))
    s.checkout(items, user)
    new_events = list(god_isolated._EVENTS)[before_e:]
    new_audit = list(god_isolated._AUDIT_LOG)[before_a:]
    assert any(e["kind"] == "order_confirmed" for e in new_events)
    assert any("notify" in m for m in new_audit)
