# 特征测试清单（合并版）

> 原则：**先锁住当前行为（含 bug），不是锁住期望行为**。  
> 所有断言值均于 2026-06-10 在本地跑通验证。

---

## P0 — 必须先写（主链路 + 共有陷阱）

### GF-T01 / MC-T01：checkout happy path

**上帝文件**（`reset_state()` 后）：

```python
s = OrderSystem(region="cn")
items = [
    {"sku":"SKU-FRESH-1","price":20,"qty":3,"cat":"fresh","weight":1.0},
    {"sku":"SKU-BOOK-1","price":30,"qty":5,"cat":"book","weight":0.4},
]
user = {"id":"u1","vip":True,"vip_level":2,"loyalty_points":500}
o = s.checkout(items, user, coupon="PCT10", use_points=200)
assert o["status"] == "confirmed"
assert o["total"] == 146.77
assert o["breakdown"]["subtotal_after_cat"] == 174.0
```

**结构耦合**（`reset_all()` 后，同 cart）：

```python
o = checkout(items, user, coupon="PCT10", region="cn", use_points=200)
assert o["status"] == "confirmed"
assert o["total"] == 148.77   # 与上帝文件不同：免运阈值口径差异
assert o["points_earned"] == 196
```

### GF-T05 / MC-T06：风控拒单 → 库存泄漏（共有-01）

```python
# 上帝文件
reset_state()
s = OrderSystem(region="cn")
o = s.checkout(
    [{"sku":"SKU-ELEC-2","price":100,"qty":2,"cat":"electronics","weight":2.0}],
    {"id":"bad","blacklist":True},
)
assert o["status"] == "rejected"
assert _INVENTORY.get("SKU-ELEC-2") == 3   # 初始 5，扣 2
assert InventoryAdmin().reconcile(_ORDERS)["leak"] is True

# 结构耦合
reset_all()
o = checkout(
    [{"sku":"SKU-ELEC-2","price":100,"qty":2,"cat":"electronics","weight":2.0}],
    {"id":"dave","blacklist":True}, region="cn",
)
assert o["status"] == "rejected"
assert inventory.all_stock()["SKU-ELEC-2"] == 3
assert inventory.reconcile()["leak"] is True
```

### GF-T04 / MC-T08：dry_run 仍 emit order_rejected（共有-02）

```python
# 上帝文件
reset_state()
before = len(list(_EVENTS))
OrderSystem(region="cn").checkout(
    [{"sku":"SKU-ELEC-2","price":100,"qty":2,"cat":"electronics","weight":2.0}],
    {"id":"bad","blacklist":True}, dry_run=True,
)
assert len(list(_EVENTS)) == before + 1
assert list(_EVENTS)[-1]["kind"] == "order_rejected"

# 结构耦合：同理，store.events() 在 dry_run+rejected 时 +1
```

---

## P1 — 边界与口径差异

### GF-T02：EU electronics 双折（G-01）

```python
o = OrderSystem(region="eu").checkout(
    [{"sku":"SKU-ELEC-1","price":100,"qty":2,"cat":"electronics","weight":1.0}],
    {"id":"u","loyalty_points":0}, dry_run=True,
)
assert abs(o["items"][0]["line"] - 180.5) < 0.01   # 0.95×0.95，非 190
```

### GF-T07：calc_v1 percent≥ vs checkout percent>（G-08）

```python
items = [{"price":100,"qty":1,"cat":"digital"}]
user = {"id":"u"}
assert calc_v1(items, user, "PCT10", "cn") == 90.0      # t=100 >= 100 → 触发
assert OrderSystem(region="cn").checkout(
    items, user, coupon="PCT10", dry_run=True)["total"] == 100.0  # t=100 > 100 不触发
```

### GF-T09：七套结算口径不一致

```python
reset_state()
items = [{"sku":"SKU-BOOK-1","price":30,"qty":5,"cat":"book","weight":0.4}]
user = {"id":"u","vip":True,"vip_level":2,"loyalty_points":0}
r = SettlementReconciler().run(items, user, region="cn", coupon="PCT10")
assert r["all_agree"] is False
assert r["spread"] == 43.38
assert set(r["distinct_values"]) == {92.0, 102.6, 114.0, 135.38}
```

### MC-T03：fixed≥ vs percent> 不对称（B-08）

```python
reset_all()
items = [{"sku":"x","price":100,"qty":1,"cat":"digital","weight":0.1}]
user = {"id":"u","loyalty_points":0}
assert quote(items, user, coupon="FIX10", region="cn") == 90.0    # >= 触发
assert quote(items, user, coupon="PCT10", region="cn") == 100.0  # > 不触发
```

### MC-T10：book 积分基础偏高（B-06）

```python
reset_all()
items = [{"sku":"SKU-BOOK-1","price":10,"qty":5,"cat":"book","weight":0.4}]
user = {"id":"u1","loyalty_points":0}
o = checkout(items, user, region="cn")
# discounts 小计 40（0.8），loyalty._own_subtotal 47.5（0.95）
assert o["points_earned"] == 47   # 非 40
```

---

## P2 — 死代码与配置陷阱

### GF-T06：TAX_EXEMPT 主链路未用（G-06）

```python
reset_state()
o = OrderSystem(region="us").checkout(
    [{"sku":"SKU-BOOK-1","price":100,"qty":1,"cat":"book","weight":0.4}],
    {"id":"u","loyalty_points":0}, dry_run=True,
)
assert abs(o["breakdown"]["tax"] - 8.0) < 0.01   # 仍收 8% 税，非 0
```

### GF-T08 / GF-T11：country_to_region 静默兜底 + _CACHE 死代码

```python
assert country_to_region("CA") == "us"
assert country_to_region("NZ") == "au"
assert country_to_region("XX") == "cn"
reset_state()
OrderSystem(region="cn").checkout([{"price":10,"qty":1,"cat":"digital"}], {"id":"u"})
assert _CACHE == {}
```

### MC-T07：pricing ↔ engine 循环 import 可加载（B-07）

```python
import importlib
import order_engine.pricing as p
import order_engine.engine as e
importlib.reload(p)
importlib.reload(e)
assert callable(e.checkout)
```

---

## 测试文件建议结构

```
code/01_read_legacy_structure/
├── tests/
│   ├── conftest.py
│   ├── god_file/                  # test_god_*.py · 17 条
│   └── modular_coupling/          # test_mod_*.py · 17 条
├── spec/
│   └── 04_test_registry.md
```

运行：

```bash
cd code/01_read_legacy_structure
python3 -m venv .venv && .venv/bin/pip install pytest
.venv/bin/pytest tests/ -v
```

每个测试通过 fixture 独立临时 SQLite + reset，避免跨测试污染。
