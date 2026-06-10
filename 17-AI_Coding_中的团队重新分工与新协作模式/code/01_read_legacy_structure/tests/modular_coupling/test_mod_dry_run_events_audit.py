"""结构耦合 · dry_run、事件、审计日志。"""


def test_dry_run_confirmed_no_order_saved(mod_isolated):
    """dry_run confirmed：不写 orders 表。"""
    from order_engine import store

    items = [{"sku": "SKU-FRESH-1", "price": 20, "qty": 1, "cat": "fresh", "weight": 1.0}]
    user = {"id": "u", "loyalty_points": 0}
    before = len(store.all_orders())
    mod_isolated.checkout(items, user, region="cn", dry_run=True)
    assert len(store.all_orders()) == before


def test_dry_run_rejected_still_emits_order_rejected_现状_B04(
    mod_isolated, elec_item, blacklist_user,
):
    """B-04 现状：dry_run + 风控拒绝仍 emit order_rejected。"""
    from order_engine import store

    before = len(store.events())
    mod_isolated.checkout([elec_item], blacklist_user, region="cn", dry_run=True)
    assert len(store.events()) == before + 1
    assert store.events()[-1]["kind"] == "order_rejected"


def test_confirmed_emits_order_confirmed_points_and_audit(mod_isolated):
    """confirmed：emit order_confirmed + points_earned + audit notify。"""
    from order_engine import store

    items = [{"sku": "SKU-FRESH-1", "price": 20, "qty": 1, "cat": "fresh", "weight": 1.0}]
    user = {"id": "u", "loyalty_points": 0}
    before_e = len(store.events())
    before_a = len(store.audit_log())
    mod_isolated.checkout(items, user, region="cn")
    kinds = [e["kind"] for e in store.events()[before_e:]]
    audit_new = store.audit_log()[before_a:]
    assert "order_confirmed" in kinds
    assert "points_earned" in kinds
    assert any("notify" in m for m in audit_new)
