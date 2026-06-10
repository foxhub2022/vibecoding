# 结构耦合订单系统 · 架构梳理

> 系统版本：2.4.1 · 分析时间：2026-06-10  
> 代码路径：`advanced_modular_coupling/order_engine/`  
> 上帝文件系统见 [01_god_file_analysis.md](./01_god_file_analysis.md)，目录总览见 [00_overview.md](./00_overview.md)。  
> 模块架构图：[advanced_modular_coupling/spec/architecture.html](../advanced_modular_coupling/spec/architecture.html)

---

## 1. Public API / 入口清单

下游可能依赖的全部调用面，按暴露层级整理：

### 1.1 `__init__.py` 正式导出（`__all__`）

| 符号 | 签名 | 返回值 | 下游依赖风险 |
|------|------|--------|-------------|
| `checkout` | `(items, user, coupon=None, region="cn", use_points=0, dry_run=False)` | `dict` 订单 | **高**，核心业务入口 |
| `quote` | `(items, user, coupon=None, region="cn")` | `float` 预估总价 | 高，报价入口 |
| `reset_all` | `()` | `None` | 中，测试/初始化入口 |
| `config` | 模块引用 | — | **高**，下游可能直接改 FLAGS/COUPONS |
| `store` | 模块引用 | — | 中，下游可能读订单/事件 |
| `inventory` | 模块引用 | — | 中，下游可能调 reconcile/release |
| `context` | 模块引用 | — | 低，但直接暴露全局 CTX |

### 1.2 `checkout()` 返回的 dict 字段（下游可能绑定）

```
{
  "id":            str,          # "ORD-XXXX"
  "user":          str,          # user["id"]
  "region":        str,
  "items":         list[dict],   # line_items from context
  "total":         float,        # 已含税、运费，round(x, 2)
  "status":        str,          # "confirmed" | "out_of_stock" | "rejected"
  "risk":          int,          # 风控分（0 = 未评分时）
  "points_earned": int,
  "points_used":   int,
  "currency":      str,          # "CNY" | "USD" | "EUR" | "GBP" | "JPY"
  "breakdown":     dict,         # context.CTX 快照，字段不稳定
}
```

> ⚠️ `breakdown` 是 `context.CTX` 的 `dict()` 浅拷贝，字段取决于结算流程走到哪一步，非稳定契约。

### 1.3 `store` 模块（可被下游直接调用）

| 函数 | 说明 |
|------|------|
| `store.all_orders()` | 返回全部订单列表 |
| `store.get(order_id)` | 按 ID 查单 |
| `store.events()` | 返回全部事件日志 |
| `store.audit_log()` | 返回全部审计日志 |

### 1.4 `inventory` 模块（可被下游直接调用）

| 函数 | 说明 |
|------|------|
| `inventory.all_stock()` | 返回 `{sku: stock}` |
| `inventory.reconcile()` | 检测孤立预留 |
| `inventory.reservations()` | 返回 `{order_id: {sku: qty}}` |
| `inventory.release(order_id)` | 释放预留，需调用方自行触发 |

### 1.5 `db` 模块（测试/运维入口）

| 函数 | 说明 |
|------|------|
| `db.configure(path)` | 切换数据库文件，测试时用临时库 |
| `db.reset()` | 清库重建 |

### 1.6 `config` 模块（可被下游读写）

| 符号 | 类型 | 可变性 |
|------|------|--------|
| `config.FLAGS` | dict | **可写**，`set_flag()` 开关特性 |
| `config.COUPONS` | dict | **可写**，`register_promo_pack()` 扩充 |
| `config.CATEGORY_RULES` | dict | 名义上常量，实际 dict 可被外部修改 |
| `config.VIP_RATES` | dict | 同上 |
| `config.TAX` | dict | 同上 |
| `config.SHIPPING` | dict | 同上 |
| `config.CURRENCY` | dict | 同上 |
| `config.RISK` | dict | 同上 |
| `config.LOYALTY_RATE` | float | 模块属性，可被赋值 |

---

## 2. 职责板块拆分

### 2.1 职责分布一览

| 职责板块 | 当前文件 | 核心函数/类 |
|----------|----------|------------|
| **结算编排** | `engine.py` | `checkout()`, `quote()`, `reset_all()` |
| **计价（购物车→小计）** | `pricing.py` | `compute_subtotal()` |
| **品类折扣** | `discounts.py` | `category_discount()` |
| **VIP 折扣** | `discounts.py` | `apply_vip()` |
| **优惠券** | `coupons.py` | `apply_coupon()`, `_resolve()` |
| **税费** | `taxship.py` | `apply_tax()` |
| **运费** | `taxship.py` | `apply_shipping()` |
| **风控打分** | `risk.py` | `score()`, `rejected()` |
| **库存预留/释放** | `inventory.py` | `reserve()`, `release()`, `reconcile()` |
| **积分发放** | `loyalty.py` | `earn()` |
| **积分抵扣** | `loyalty.py` | `burn()` |
| **积分基础小计（独立实现）** | `loyalty.py` | `_own_subtotal()` ← 与 discounts 重复 |
| **订单持久化** | `store.py` | `save()`, `get()`, `all_orders()` |
| **事件总线（写入 DB）** | `store.py` | `emit()` |
| **审计日志** | `store.py` | `audit()`, `audit_log()` |
| **序列号生成** | `store.py` | `next_id()` |
| **数据库连接管理** | `db.py` | `conn()`, `configure()`, `reset()` |
| **全局配置** | `config.py` | 静态 dict + `register_promo_pack()`, `set_flag()` |
| **结算上下文（共享状态）** | `context.py` | `CTX`, `begin()`, `get()`, `put()`, `snapshot()` |

### 2.2 职责聚合建议（现状问题）

- `taxship.py` 把税和运费捆在同一文件，属于两个独立领域
- `store.py` 同时承担持久化、事件、审计、序列号四个职责
- `discounts.py` 的 `apply_vip()` 与品类折扣没有业务关联，凑合放在一起
- `loyalty._own_subtotal()` 把折扣规则隐藏在积分模块内部，是"暗算折扣"

---

## 3. 状态地图

### 3.1 数据库（SQLite：`order_engine.db`）

| 表 | 写入方 | 读取方 | 说明 |
|----|--------|--------|------|
| `orders` | `store.save()` | `store.get()`, `store.all_orders()` | 订单主表，INSERT OR REPLACE |
| `inventory` | `inventory.reserve()`, `inventory.release()` | `inventory.stock()`, `inventory.all_stock()` | 种子数据由 `db._ensure()` 初始化 |
| `reservations` | `inventory.reserve()`, `inventory.release()` | `inventory.reservations()`, `inventory.reconcile()` | 库存预留明细 |
| `audit` | `store.audit()` | `store.audit_log()` | 追加写，无索引 |
| `events` | `store.emit()` | `store.events()` | 追加写，按 id 排序 |
| `seq` | `store.next_id()` | `store.next_id()` | 订单序列号，初始 1000 |

### 3.2 进程级全局变量（非线程安全 ⚠️）

| 变量 | 所在模块 | 作用域 | 修改时机 |
|------|----------|--------|---------|
| `context.CTX` | `context.py` | 进程全局 dict | `begin()` 每次结算前清空；各模块通过 `put()`/`get()` 传递中间值 |
| `engine.REGION` | `engine.py` | 进程全局 str | `checkout()` / `quote()` 调用开头被覆盖 |
| `db._state` | `db.py` | 进程全局 dict | `configure()` 或首次 `conn()` 时初始化 |
| `config.FLAGS` | `config.py` | 进程全局 dict | `set_flag()` 可随时修改 |
| `config.COUPONS` | `config.py` | 进程全局 dict | `register_promo_pack()` 在 `coupons.py` **import 时自动执行** |

### 3.3 隐式输入（外部传入，内部修改）

| 对象 | 哪里修改 | 被修改的字段 | 影响 |
|------|----------|------------|------|
| `user` dict（调用方传入） | `loyalty.earn()` | `user["loyalty_points"] += pts` | 调用方原始对象被就地修改 |
| `user` dict（调用方传入） | `loyalty.burn()` | `user["loyalty_points"] -= used` | 同上；且 dry_run 时 burn 仍执行（见可疑行为 3） |

### 3.4 事件（写入 `events` 表）

| 事件名 | 触发时机 | payload 字段 |
|--------|----------|------------|
| `order_rejected` | 风控拒绝时 | `{order_id, risk}` |
| `order_confirmed` | 确认下单后 notify.send() | `{order_id, total}` |
| `points_earned` | 积分发放后 loyalty.earn() | `{user, points, base}` |

### 3.5 CTX 关键字段（结算链路中流转）

```
begin()      → user, items, region, subtotal=0, total=0, line_items=[], flags={}
compute_subtotal → subtotal, line_items
apply_vip    → total（更新）, after_vip
apply_coupon → total（更新）, after_coupon, [force_freeship]
apply_tax    → tax, total（更新）
apply_shipping → shipping, total（更新）
score()      → risk（写入 CTX）
snapshot()   → 全量快照，存入 order["breakdown"]
```

---

## 4. 多套实现 / 多套规则并存

### 4.1 品类折扣的双重计算

系统中存在两套品类折扣实现，逻辑不同步：

**实现 A：`discounts.category_discount(item)`（使用 `config.CATEGORY_RULES`）**

```python
# book 双档：qty>=5 → 0.8，qty>=2 → 0.95
if c == "book":
    if item["qty"] >= r["q2"]:   # q2=5
        p = p * r["r2"]          # r2=0.8
    elif item["qty"] >= r["q1"]: # q1=2
        p = p * r["r1"]          # r1=0.95
```

**实现 B：`loyalty._own_subtotal(items)`（硬编码）**

```python
# book 单档：qty>=2 → 0.95（缺少 qty>=5 → 0.8 的分档）
elif c == "book" and it["qty"] >= 2:
    p *= 0.95
```

**差异后果**：book qty>=5 时，discounts 打 0.8，loyalty 仍以 0.95 计积分基础，导致积分计算基础偏高，用户获得超额积分。

### 4.2 运费免除的判断基础

`apply_shipping()` 使用 `context.get("subtotal")` 与免运阈值对比：

```python
sub = context.get("subtotal", 0.0)   # 品类折扣后，VIP/优惠券之前
if sub >= cfg["free"]:
    ship = 0.0
```

而非最终付款金额（已含 VIP 折扣、优惠券）。结果：VIP 或优惠券打折后实际付款额低于免运门槛，但 subtotal 超门槛时仍免运。

### 4.3 优惠券阈值的两套规则

| 优惠券类型 | 条件 | 阈值行为 |
|-----------|------|---------|
| `fixed` | `t >= threshold` | **含等于**，满 100 减 10 时恰好 100 也生效 |
| `percent` | `t > threshold` | **严格大于**，恰好 100 不触发 |

### 4.4 `coupons.py` import 时的副作用注册

```python
# coupons.py 模块级（第 7 行）：
config.register_promo_pack()
```

只要 `coupons` 被 import（包括 `engine.py` 的 `from . import coupons`），就自动向全局 `config.COUPONS` 注册 `SPRING30`/`PCT30`/`FREESHIP`。导入即注册，无法按需关闭。

---

## 5. 可疑行为清单

> ⚠️ 以下行为重构前必须先以特征测试原样锁住，不得"修复"后才测试。

### B-01：`engine.REGION` 全局变量（线程不安全）

**位置**：`engine.py:16`，`pricing.py:9`

`checkout()` 开头执行 `global REGION; REGION = region`。`pricing.compute_subtotal()` 通过 `getattr(engine, "REGION", "cn")` 读取。两次 checkout 并发时，REGION 会相互覆盖，导致 EU 的 `round(p, 2)` 特殊分支被其他 region 的请求触发或遗漏。

**锁住测试**：单线程下 region="eu" 时，每个 line_item 的 price 是 round(p, 2)；region="cn" 时不 round。

---

### B-02：`context.CTX` 全局字典（线程不安全）

**位置**：`context.py:3`

进程全局单例，并发请求会在同一个 CTX dict 上互相覆盖 `total`、`items`、`user` 等字段。

**锁住测试**：单线程顺序调用两次 checkout，第二次返回的 breakdown 应是第二次入参，与第一次无关。

---

### B-03：`loyalty.burn()` 不受 `dry_run` 保护

**位置**：`engine.py:37-40`

```python
if use_points and config.FLAGS["enable_loyalty"]:
    used_pts = loyalty.burn(user, use_points)   # ← dry_run 时也执行
    ...
```

`burn()` 直接修改 `user["loyalty_points"]`。调用 `quote()` 时若传入 `use_points>0`，用户积分被扣减但订单不存在。

**锁住测试**：`quote(items, user, use_points=100)`，调用后 `user["loyalty_points"]` 应保持不变（当前实际上会被扣减——锁住现状，不是期望值）。

> 注：`quote()` 目前不接受 `use_points` 参数，所以该路径只能通过直接调用 `checkout(..., dry_run=True, use_points=N)` 触发。

---

### B-04：`store.emit("order_rejected")` 不受 `dry_run` 保护

**位置**：`engine.py:65`

```python
store.emit("order_rejected", {"order_id": oid, "risk": s})  # 无 dry_run 判断
return order
```

同路径里 `store.save(order)` 受 `if not dry_run` 保护，但 `emit` 不受。dry_run=True 时，events 表仍会插入 `order_rejected` 记录。

**锁住测试**：risk 分超阈值时 dry_run=True 调用，`store.events()` 不应新增 `order_rejected` 事件（当前实际上会新增——锁住现状）。

---

### B-05：库存预留先于风控拒绝（库存泄漏）

**位置**：`engine.py:53-66`

```python
reserved = inventory.reserve(oid, items)   # 先扣库存
...
if config.FLAGS["enable_risk"] and risk.rejected(s):   # 后判断风控
    # 此时库存已扣，订单 status=rejected，预留不释放
    store.save(order)
    return order
```

被风控拒绝的订单，`reservations` 表里仍有预留行，`inventory` 表库存已被扣减。`reconcile()` 能检测到泄漏，但不会自动 `release()`。

**锁住测试**：黑名单用户下单后，`inventory.reconcile()["leak"]` 为 True，预留存在于 `reservations` 表中。

---

### B-06：`loyalty._own_subtotal()` book 折扣只有单档

**位置**：`loyalty.py:8-24`

book qty>=5 时，`discounts.category_discount()` 打 0.8，但 `_own_subtotal()` 打 0.95，用户按实际付款 0.8 折，但积分按 0.95 折的基础计算，多拿 ~18.75% 积分。

**锁住测试**：book qty=5，`loyalty.earn()` 返回的积分，与 `pricing.compute_subtotal()` 用到的小计相差特定比例（锁住实际差值，不是 0）。

---

### B-07：`pricing.py` ↔ `engine.py` 循环依赖

**位置**：`pricing.py:5`，`engine.py:5`

```python
# pricing.py
from . import engine   # 只为读 engine.REGION

# engine.py
from . import pricing  # 调用 pricing.compute_subtotal()
```

Python 通过 import 缓存（partial module）绕过了这个循环，但任何改变 import 顺序的重构都可能导致 `AttributeError: partially initialized module`。

---

### B-08：优惠券 `fixed` vs `percent` 阈值不对称

**位置**：`coupons.py:23-27`

threshold=100，total 恰好等于 100：
- `FIX10`（fixed）：`t >= 100` → 触发，减 10
- `PCT10`（percent）：`t > 100` → 不触发，不打折

这是两个人写的还是有意为之？重构前需要锁住边界值行为。

---

### B-09：`user` dict 被就地修改

**位置**：`loyalty.py:33`，`loyalty.py:40`

`earn()` 和 `burn()` 直接修改传入的 user dict（调用方所拥有的对象）。多次调用 checkout，使用同一个 user 对象，积分会累加/扣减在该对象上，可能影响调用方逻辑。

**锁住测试**：同一个 `user` dict 对象连续参与两次 checkout，第二次的 `points_earned` 应与第一次调用后 `user["loyalty_points"]` 的变化量相符（锁住就地修改语义）。

---

## 6. 第一批特征测试建议

> 目标：在任何重构动作之前，先用测试把当前行为钉死，防止重构过程中意外改变可观测结果。

### T-01：品类折扣边界

```python
# 锁住各品类 qty threshold 行为
assert category_discount({"cat":"fresh","price":10,"qty":2}) == 20    # 不打折
assert category_discount({"cat":"fresh","price":10,"qty":3}) == 27.0  # 0.9
assert category_discount({"cat":"book","price":10,"qty":2})  == 19.0  # 0.95
assert category_discount({"cat":"book","price":10,"qty":5})  == 40.0  # 0.8
assert category_discount({"cat":"book","price":10,"qty":6})  == 48.0  # 0.8
```

### T-02：VIP 折扣各档 + 边界

```python
# vip_level 0~5，以及 >5 fallback
for level, rate in [(0,1.0),(1,0.98),(2,0.95),(3,0.9),(4,0.88),(5,0.85)]:
    ...
# vip_level=6 应使用 VIP_RATES[5]=0.85（当前逻辑验证）
```

### T-03：优惠券阈值边界（锁住 fixed≥ vs percent> 不对称）

```python
# total=100 时
# FIX10 threshold=100: fixed >= → 触发，结果 90
# PCT10 threshold=100: percent > → 不触发，结果 100
checkout_result_fix  = quote(items_making_100, user, coupon="FIX10")   # should be 90
checkout_result_pct  = quote(items_making_100, user, coupon="PCT10")   # should be 100 (no discount)
checkout_result_pct2 = quote(items_making_101, user, coupon="PCT10")   # should be ~90.9
```

### T-04：FREESHIP 优惠券

```python
# FREESHIP 券：context["force_freeship"]=True，shipping=0
o = checkout(heavy_items, user, coupon="FREESHIP", region="cn")
assert o["breakdown"]["shipping"] == 0.0
```

### T-05：运费免运阈值基于 subtotal

```python
# subtotal=99（<cn free=99 → 有运费），subtotal=100（>=99 → 免运）
# 注意：免运判断用 subtotal，不是税后 total
```

### T-06：风控拒绝路径

```python
# 黑名单用户：score += 100 → rejected
o = checkout(items, {"id":"x","blacklist":True}, region="cn")
assert o["status"] == "rejected"
assert o["risk"] >= 80
# 验证 B-05：库存被扣，reconcile 检测到泄漏
assert inventory.reconcile()["leak"] == True
```

### T-07：库存不足

```python
# SKU-ELEC-2 初始库存=5，请求 qty=6
o = checkout([{"sku":"SKU-ELEC-2","price":100,"qty":6,...}], user)
assert o["status"] == "out_of_stock"
```

### T-08：dry_run 不写数据库（及当前的异常：emit 仍写入）

```python
before = len(store.all_orders())
before_events = len(store.events())
checkout(items, user, dry_run=True)
assert len(store.all_orders()) == before          # 不写订单 ✓
# 锁住当前行为（B-04）：非 rejected 路径下不 emit
# 若 rejected 路径：assert len(store.events()) == before_events + 1  # emit 仍写入
```

### T-09：积分就地修改 user dict（锁住 B-09 现状）

```python
user = {"id":"u1","loyalty_points":100}
o = checkout(items, user, region="cn")
# loyalty.earn() 修改了 user["loyalty_points"]
assert user["loyalty_points"] == 100 + o["points_earned"]
```

### T-10：loyalty._own_subtotal book 多档差异（锁住 B-06 现状）

```python
items = [{"sku":"SKU-BOOK-1","price":10,"qty":5,"cat":"book","weight":0.4}]
user  = {"id":"u1","loyalty_points":0}
o = checkout(items, user)
# discounts 计价：50 * 0.8 = 40（小计 40）
# loyalty._own_subtotal：50 * 0.95 = 47.5（积分基础 47.5）
assert o["points_earned"] == 47   # int(47.5 * 1.0) = 47，而非 40
```

### T-11：EU region round(p, 2) 特殊逻辑

```python
# eu region，line_item price 会被 round(p, 2)
o = checkout([{"sku":"x","price":0.1+0.2,"qty":1,"cat":"clothing","weight":1}],
             user, region="eu")
# line price 应 round 到分，total 也应 round(x, 2)
```

### T-12：连续下单后 all_orders 数量与序列号

```python
reset_all()
o1 = checkout(items, user1)
o2 = checkout(items, user2)
assert len(store.all_orders()) == 2
assert o1["id"] < o2["id"]   # 序列号递增
```

---

## 附录：模块依赖图

```
__init__
  └─ engine ──→ db, context, pricing, discounts, coupons,
                taxship, risk, inventory, loyalty, notify, store, config
       pricing ──→ discounts, context, engine  ← 循环依赖！
       discounts ──→ config, context
       coupons ──→ config, context, discounts
                   (import 时自动调 config.register_promo_pack())
       taxship ──→ config, context
       risk ──→ config, context
       inventory ──→ db, store
       loyalty ──→ config, store, pricing  (pricing import 仅为 noqa)
       notify ──→ config, store
       store ──→ db
       db ──→ os, sqlite3
       config ──→ (无内部依赖)
       context ──→ (无内部依赖)
```
