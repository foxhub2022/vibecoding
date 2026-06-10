# 上帝文件订单系统 · 架构梳理

> 分析时间：2026-06-10  
> 代码路径：`god_file_order_system/order_system.py`（3197 行）  
> 结构耦合系统见 [02_modular_coupling_analysis.md](./02_modular_coupling_analysis.md)，目录总览见 [00_overview.md](./00_overview.md)。

---

## 1. Public API / 入口清单

### 1.1 `__all__` 正式声明（共 41 个符号）

> **警告**：`__all__` 是"名义公共面"。注释明确指出"很多调用方绕过它直接 import 内部符号"。

#### 主结算入口（下游最可能依赖）

| 符号 | 签名 | 说明 | 风险 |
|------|------|------|------|
| `dispatch_checkout` | `(items, user, coupon=None, region="cn", **kw)` | **统一入口**，按 `FEATURE_FLAGS["use_legacy_v1"]` 分流到 v1 或 `OrderSystem.checkout` | **极高**，主链路入口 |
| `OrderSystem.checkout` | `(items, user, coupon=None, use_points=0, dry_run=False)` | god 方法，12 步完整结算 | 高 |
| `OrderSystem.quote` | `(items, user, coupon=None)` | 报价，不含券逻辑，用税前 sub 算运费 | 高，与 checkout 口径不同 |
| `CheckoutFacade.place_order` | `(items, user, coupon, use_points, method, province)` | 校验→下单→支付→路由→通知→小票 全链路门面 | 高 |

#### 遗留计算函数（仍被调用）

| 符号 | 说明 | 与现行 checkout 的差异 |
|------|------|----------------------|
| `calc_v0` | 最老版，无券，VIP 一刀切 0.95，仅 3 区域税 | 无运费、无积分、VIP 单档 |
| `calc_v1` | 加了券，VIP 3 档，percent 阈值用 `>=` | 无运费、无积分、percent≥（checkout 用 >） |
| `calc_v2` | 加了积分抵扣，percent 改 `>`，VIP 仍 3 档 | 无运费、无库存、无风控 |
| `checkout_v3_experimental` | 用 TaxCalculator+ShippingCalculator+PromoEngine 组合 | 税口径不同（含免税品类），运费用 SHIPPING_ZONES 分区表 |
| `legacy_calc` | 转发到 calc_v1，`@deprecated` | — |
| `legacy_calc_total` | 参数名为 cart/customer，转发 calc_v1 | — |
| `get_price` | 转发 dispatch_checkout，返回 total float | — |
| `quick_total` | 不带 user 的快算，假设非 VIP cn 无券 | — |

#### 服务类（下游可能直接实例化）

| 类 | 核心方法 | 说明 |
|----|----------|------|
| `CartValidator` | `validate(items, user, coupon)` | 校验，但 dispatch_checkout 不强制调它 |
| `RefundEngine` | `refund(order_id, return_items)` | 退款，用独立的 `_reprice_line`（与 checkout 折扣略不同）|
| `InventoryAdmin` | `restock`, `adjust`, `low_stock`, `reconcile` | 库存后台管理 |
| `ReportBuilder` | `gmv`, `by_region`, `to_csv`, `reconcile_gmv` | 报表，两套 GMV 口径 |
| `LoyaltyManager` | `earn`, `burn`, `redeem`, `expire` | 独立积分管理，和 checkout 内积分计算是两套 |
| `BatchProcessor` | `run(carts)` | 批量下单，自带一套校验+统计逻辑 |
| `TaxCalculator` | `order_tax`, `line_tax`, `effective_rate` | 细口径税（含免税品类），checkout 没用它 |
| `ShippingCalculator` | `quote(items, province, express)` | 分区运费，checkout 没用它 |
| `PromoEngine` | `apply_seasonal`, `apply_tiered`, `best_of` | 促销引擎，checkout 没用它 |
| `RegionalSettlement` | `settle(region, items, user)` / `settle_cn/us/eu/...` | 7 个区域各自一套计算，老渠道调用 |
| `GiftCardService` | `issue`, `balance`, `redeem`, `apply_to_order` | 礼品卡，事后修改 order["total"] |
| `SubscriptionBilling` | `price`, `renew` | 订阅计费，自带税 |
| `ExtRiskEngine` | `evaluate(items, user, amount, points_used)` | 扩展风控，比 checkout 多 2 条规则 |
| `CouponIssuer` | `issue_fixed`, `issue_percent`, `revoke` | 写 COUPON_CATALOG 全局 |
| `WarehouseRouter` | `route(region, items)` | 仓储路由，checkout 不调它 |
| `PriceQuoteBuilder` | `build(items, user, ...)` | 给前端的"完整报价"，口径与 checkout 不同 |
| `PaymentSimulator` | `authorize`, `refund_payment` | 确定性支付模拟 |
| `OrderStateMachine` | `transition`, `can` | 状态机，checkout 绕过它直接赋字符串 |
| `NotificationDispatcher` | `dispatch`, `broadcast` | 多渠道通知，与 OrderSystem.notify 是两套 |
| `DisputeCenter` | `open_case`, `resolve`, `reconsider_risk` | 争议处理 |
| `ConfigManager` | `set_flag`, `set_tax_rate`, `enable_legacy` | 配置管理，改全局，有半生效陷阱 |
| `CustomerSegmentation` | `segment`, `lifetime_value`, `churn_risk` | 客户分层 |
| `OrderRepository` | `save`, `get`, `list`, `page`, `delete` | 带分页/软删的仓储层 |
| `SettlementReconciler` | `run`, `report` | 七套结算对账器 |

#### 工具函数

```python
reset_state()            # 清库重建，测试/重跑必调
configure_db(path)       # 切换 SQLite 文件，测试用
format_money(amount, region)  # 按 locale 格式化金额
country_to_region(country, default)  # 国家码→区域（静默兜底）
audit_config_consistency()    # 配置表一致性自检
seed_demo_data()         # 造演示数据
demo_full_pipeline()     # 串主要子系统输出概览
health_check()           # 运维自检
```

### 1.2 checkout 返回的 dict 字段（下游绑定面）

```python
{
  "id":            str,   # "ORD-XXXX"，从 seq 表 +1
  "user":          str,   # user["id"]
  "region":        str,
  "items":         list,  # line_items: [{sku, cat, line, qty}]
  "total":         float, # round(t, 2)
  "status":        str,   # "confirmed" | "out_of_stock" | "rejected"
  "points_earned": int,   # 0 当风控拒绝
  "points_used":   int,
  "currency":      str,   # from CURRENCY_RATES[region][0]
  "breakdown":     dict,  # subtotal_after_cat, after_vip, after_coupon,
                          # tax, after_tax, shipping, points_earned,
                          # points_used, risk_score
}
```

---

## 2. 职责板块拆分

### 2.1 职责散落矩阵

| 职责 | 主实现位置 | 其他副本 / 重复位置 |
|------|-----------|-------------------|
| **逐行计价 + 品类折扣** | `OrderSystem.price_item()` L420-442 | `checkout()` L577-611（内联，完整版含 EU 双折）、`calc_v0/v1/v2`（各自内联）、`RefundEngine._reprice_line()` L1054-1073（少了 EU 双折）、`RegionalSettlement._lines()` L1808-1827、`PriceQuoteBuilder.build()` L2257-2271、`checkout_v3_experimental` L1731-1743 |
| **VIP 折扣** | `OrderSystem.vip_discount()` L444-450 | `checkout()` L616-628（if/elif 内联，5档）、`calc_v0` 一刀切 0.95、`calc_v1/v2` 3档、`RegionalSettlement.settle_*`（各自内联） |
| **优惠券** | `checkout()` L631-661（5 种类型）| `calc_v1/v2`（仅 fixed/percent） |
| **税费计算** | `checkout()` L669-671（粗口径 `t*self.tax`）| `TaxCalculator.order_tax()` L1583-1591（细口径，含免税品类）、`RegionalSettlement.settle_us/eu/uk/au`（partial exemption） |
| **运费计算** | `checkout()` L675-688（SHIPPING_TABLE，免运用 after-tax t）| `OrderSystem.estimate_shipping()` L452-460（用税前 subtotal）、`ShippingCalculator.quote()` L1635（SHIPPING_ZONES 分区表）、`RegionalSettlement.settle_*`（各自内联） |
| **积分发放** | `checkout()` L706-714 + `earn_points()` L529-532 | `LoyaltyManager.earn()` L1356-1363（按 tier 自动计 bonus）、`SubscriptionBilling.renew()` L1990（直接 `int(q["base"])`） |
| **积分抵扣** | `checkout()` L696-703 + `burn_points()` L534-537 | `LoyaltyManager.redeem()` L1365（兑换目录）、`calc_v2` L1213-1214 |
| **风控打分** | `OrderSystem.risk_score()` L476-494 | `ExtRiskEngine.evaluate()` L2100-2130（多 2 条规则：many_skus + points_drain）|
| **库存预留** | `OrderSystem.reserve()` L498-516 | 无副本，但 `InventoryAdmin.reconcile()` 包含对账逻辑 |
| **库存补充** | `InventoryAdmin.restock()` L1112 | `RefundEngine.refund()` 内含退货补库存 L1098、`DisputeCenter.resolve("refund")` L2443-2446 |
| **订单持久化** | `OrderSystem.save_order()` L541-544 | `OrderRepository.save()` L2872-2874（另一个包装层） |
| **通知发送** | `OrderSystem.notify()` L551-556（只写 audit + emit）| `NotificationDispatcher.dispatch()` L2646-2653（多渠道，用 render_notification 模板） |
| **报表 GMV** | `ReportBuilder.gmv()` L1238-1240（从 store）| `ReportBuilder.gmv_from_events()` L1242-1249（从 events 流），两套数字通常不同 |
| **运费报价** | `OrderSystem.quote()` L462-472（税前 subtotal）| `PriceQuoteBuilder.build()` L2283-2285（ShippingCalculator，分区）|

### 2.2 OrderSystem（God Class）职责边界

`OrderSystem` 单一类包含：计价、折扣、税、运费、积分、风控、库存、持久化、通知、报表——这正是 god class 的典型症状。

```
OrderSystem
├── price_item()          ← 计价
├── vip_discount()        ← VIP 折扣
├── estimate_shipping()   ← 运费预估
├── quote()               ← 报价入口
├── risk_score()          ← 风控
├── reserve()             ← 库存预留（副作用）
├── release()             ← 库存释放（副作用）
├── earn_points()         ← 积分发放
├── burn_points()         ← 积分抵扣
├── save_order()          ← 持久化（副作用）
├── load_order()          ← 读取订单
├── notify()              ← 通知（副作用）
├── checkout()            ← 编排上述所有
└── report_last()         ← 最后一单明细
```

---

## 3. 状态地图

### 3.1 数据库（SQLite：`order_system.db`，8 张表）

| 表 | Schema 要点 | 写入方 | 读取方 |
|----|------------|--------|--------|
| `orders` | `id TEXT PK, data TEXT`（整单 JSON blob）| `_ORDERS[id] = order`（INSERT OR REPLACE）| `_ORDERS.get()`, `.values()` |
| `inventory` | `sku TEXT PK, stock INTEGER` | `_INVENTORY[sku] = val`（INSERT OR REPLACE）| `_INVENTORY.get()`, `InventoryAdmin` |
| `reservations` | `order_id TEXT PK, need TEXT`（JSON）| `_RESERVATIONS[oid] = need` | `_RESERVATIONS.get()`, `.items()` |
| `audit` | `id AUTOINCREMENT, msg TEXT` | `_audit(msg)` | `_AUDIT_LOG._all()` |
| `events` | `id AUTOINCREMENT, data TEXT`（JSON）| `_emit(kind, payload)` | `_EVENTS._all()`, `ReportBuilder.gmv_from_events()`, `Analytics.funnel()` |
| `gift_cards` | `code TEXT PK, balance REAL` | `_GIFT_CARDS[code] = val` | `GiftCardService.balance()` |
| `payments` | `order_id TEXT PK, data TEXT`（JSON）| `_PAYMENTS[oid] = rec` | `PaymentSimulator.status_of()` |
| `seq` | `name TEXT PK, val INTEGER` | `_next_order_id()` | `_next_order_id()`, `health_check()` |

### 3.2 进程级全局变量（非线程安全 ⚠️）

| 变量 | 类型 | 初始值 | 修改路径 |
|------|------|--------|---------|
| `_db_state` | dict | `{"path": …, "conn": None}` | `configure_db()`, `_conn()` 首次调用 |
| `COUPON_CATALOG` | dict | 8 条预置券 | `CouponIssuer.issue_*()`, `.revoke()` |
| `FEATURE_FLAGS` | dict | `{use_legacy_v1: False, ...}` | `ConfigManager.set_flag()` |
| `TAX_TABLE` | dict | 7 个区域税率 | `ConfigManager.set_tax_rate()` ⚠️ 半生效 |
| `WAREHOUSE_STOCK` | dict | 各仓库存 | 无写入路径（只读配置，但 reconcile 用它对账）|
| `_CACHE` | dict | `{}` | **从未被写入**（死代码）|
| `_SESSION` | dict | `{"current_user": None, "last_region": "cn"}` | `checkout()` 写 current_user，`__init__` 写 last_region；**从未被读用于逻辑判断** |

### 3.3 实例级状态（OrderSystem 实例）

| 属性 | 用途 | 生命周期 |
|------|------|---------|
| `self.region` | 结算区域 | 构造时确定，不变 |
| `self.tax` | 税率快照 | 构造时从 TAX_TABLE 快照；TAX_TABLE 改变后老实例的税率不变 |
| `self._tmp` | 临时状态（`force_freeship`）| 每次 `checkout()` 开头重置为 `{}` |
| `self._last_breakdown` | 最后一单明细 | 每次 `checkout()` 末尾写入，`report_last()` 读取 |

### 3.4 内存中非持久化状态

| 变量 | 所在类 | 说明 |
|------|--------|------|
| `LoyaltyManager.history` | `LoyaltyManager` | 积分变动记录，进程重启丢失 |
| `DisputeCenter.cases` | `DisputeCenter` | 争议列表，进程重启丢失 |

### 3.5 事件类型（写入 `events` 表）

| 事件名 | 触发位置 | payload |
|--------|----------|---------|
| `order_confirmed` | `OrderSystem.notify()` | `{order_id, total}` |
| `order_rejected` | `checkout()` L741 | `{order_id, risk}` ⚠️ 不受 dry_run 保护 |
| `order_refunded` | `RefundEngine.refund()`, `DisputeCenter.resolve("refund")` | `{order_id, amount}` |
| `payment_captured` | `PaymentSimulator.authorize()` | `{order_id, amount, fee}` |
| `payment_refunded` | `PaymentSimulator.refund_payment()` | `{order_id, amount}` |
| `subscription_renewed` | `SubscriptionBilling.renew()` | `{order_id, total}` |
| `giftcard_issued` | `GiftCardService.issue()` | `{code, amount}` |
| `dispute_opened` | `DisputeCenter.open_case()` | `{order_id, reason}` |
| `notification_sent` | `NotificationDispatcher.dispatch()` | `{order_id, channels}` |

---

## 4. 多套实现 / 多套规则并存

这是上帝文件最核心的风险点：**同一职责有 3~7 套实现，且口径不同**。

### 4.1 结算实现——7 条路径

`SettlementReconciler.run()` 把这 7 条路拼在一起对账，揭示它们的数字通常不同：

| 实现 | 税口径 | 运费口径 | VIP档 | 优惠券 | 积分 | 风控 | 库存 |
|------|--------|----------|-------|--------|------|------|------|
| `OrderSystem.checkout` | 粗（t×rate）| SHIPPING_TABLE，免运用 after-tax | 5档 | 5种 | ✓ | ✓ | ✓ |
| `calc_v0` | 仅 us/eu | 无 | 1档(0.95) | 无 | 无 | 无 | 无 |
| `calc_v1` | 仅 cn/us/eu | 无 | 3档 | fixed/percent（阈值用 `>=`）| 无 | 无 | 无 |
| `calc_v2` | TAX_TABLE | 无 | 3档 | fixed/percent（阈值用 `>`）| 抵扣 | 无 | 无 |
| `checkout_v3_experimental` | TaxCalculator（免税）| ShippingCalculator（分区）| 5档 | PromoEngine（择优）| 无 | 无 | 无 |
| `RegionalSettlement.settle_*` | partial exemption（us/eu/uk/au）| 内联 SHIPPING_TABLE | 5档 | 无 | 无 | 无 | 无 |
| `PriceQuoteBuilder.build` | TaxCalculator（免税）| ShippingCalculator（分区）| 5档 | PromoEngine（择优）| 无 | ExtRisk | 无 |

### 4.2 税费——3 套口径

1. **checkout 粗口径**（L669）：`tax = t * self.tax`，整体一刀切，不分品类
2. **TaxCalculator 细口径**（L1567-1581）：`TAX_EXEMPT_CATEGORIES` 品类免税 + 奢品/数字服务附加税
3. **RegionalSettlement 部分免税**（L1843-1846 等）：用 taxable/sub 比例缩放，但只有 us/eu/uk/au 有

> ⚠️ `TAX_EXEMPT_CATEGORIES` 定义了 us 的 grocery/book、eu 的 book、uk 的 book/fresh 等免税品类，但 `OrderSystem.checkout` **从未读这张表**，下单主链路用户实际被收了本该免的税。

### 4.3 运费——3 套口径

1. **checkout 口径**：`SHIPPING_TABLE[region]`，免运阈值 `t >= free_threshold`，其中 `t` 是**加税后**金额
2. **estimate_shipping 口径**（L452）：相同的 `SHIPPING_TABLE`，但传入的是**税前 subtotal**
3. **ShippingCalculator 口径**（L1605）：`SHIPPING_ZONES` 分区表（local/remote），阶梯重量费，支持加急，与 SHIPPING_TABLE 完全不同

### 4.4 VIP 折扣——3 套规则

1. **checkout / vip_discount（当前主链路）**：`VIP_TIERS` dict，0-5 五档（0→1.0，5→0.85），lv>5 回退到 0.85
2. **calc_v0**：一刀切 `t * 0.95`，不分等级
3. **calc_v1 / calc_v2 / RegionalSettlement**：3 档（lv1→0.98，lv2→0.95，lv≥3→0.9）

### 4.5 积分发放——2 套逻辑

1. **checkout 内 earn_points()**（L529）：`base_amount * LOYALTY_RATE * LOYALTY_TIER_BONUS[vip_level_from_user]`；base 对 eu/uk 用税前、其他用税后
2. **LoyaltyManager.earn()**（L1356）：`amount * LOYALTY_RATE * tier_bonus`，但 tier 由 `tier_of(user)` 按积分点数计算（≠ user["vip_level"]），两者可以不同

### 4.6 通知发送——2 套实现

1. **OrderSystem.notify()**（L551）：写 audit + emit `order_confirmed`，无模板，无渠道选择
2. **NotificationDispatcher.dispatch()**（L2646）：按用户偏好选渠道（sms/email/inapp），用 `render_notification` 模板，emit `notification_sent`

`CheckoutFacade.place_order()` 调 NotificationDispatcher；`OrderSystem.checkout()` 调 notify()——两条路径发的内容不同。

### 4.7 风控打分——2 套口径

1. **OrderSystem.risk_score()**（L476）：5 条规则，总分可达 255
2. **ExtRiskEngine.evaluate()**（L2100）：7 条规则（多 `many_skus+15` 和 `points_drain+10`），返回可解释明细

`DisputeCenter.reconsider_risk()` 用 ExtRiskEngine；checkout 主链路用 risk_score。同一单两套分不同。

---

## 5. 可疑行为清单

> ⚠️ 以下行为看起来像 bug，但重构前**必须先以特征测试原样锁住**，不得"顺手修了"。

### G-01：EU electronics 双折（2019Q4 大促死代码）

**位置**：`checkout()` L589-592

```python
elif c == "electronics":
    if i["qty"] >= 2:
        p = p * 0.95
        # eu 区清仓追加折扣（2019Q4 大促临时加的，活动早结束了）
        if self.region == "eu":
            p = p * 0.95   # 叠加第二个 0.95 = 实际 0.9025 折
```

EU 区 electronics qty≥2 时实际折扣是 `0.95×0.95=0.9025`，而非 0.95。`price_item()`、`RefundEngine._reprice_line()` 等都没有这段，只有 checkout 主链路有。活动已结束但代码未删。

---

### G-02：运费免运阈值用 after-tax t（与报价不一致）

**位置**：`checkout()` L684，`estimate_shipping()` L458

```python
# checkout 里（使用加税后的 t）：
if t >= cfg["free_threshold"]:    # t = 税后金额
    ship = 0.0

# estimate_shipping 里（使用税前 subtotal）：
if subtotal >= cfg["free_threshold"]:  # subtotal = 品类折扣后
    return 0.0
```

用户用 `quote()` 看到的免运判断（税前）和实际下单时的免运判断（税后）不一致，eu 区加了 20% 税后可能触发免运而 quote 没显示。

---

### G-03：积分基础 eu/uk 用税前，其他用税后

**位置**：`checkout()` L709-713

```python
if self.region in ("eu", "uk"):
    base_for_pts = sub_after_discounts   # 税前（品类+VIP+券后）
else:
    base_for_pts = bd["after_tax"]       # 税后
```

cn/us/jp/au/sg 用户按税后金额积分，eu/uk 用户按税前积分。这一差异未文档化，是有意设计还是遗留？重构前必须锁住。

---

### G-04：`order_rejected` event 不受 dry_run 保护

**位置**：`checkout()` L741-743

```python
_emit("order_rejected", {"order_id": oid, "risk": risk})   # 无 dry_run 判断
if not dry_run:
    self.save_order(order)
```

风控拒绝路径中，`_emit` 在 `dry_run` 判断之前执行。调用 `dry_run=True` 的 checkout（如 `SettlementReconciler.run()`）仍会往 events 表写入 `order_rejected` 事件。

---

### G-05：库存预留先于风控判断（库存泄漏）

**位置**：`checkout()` L726-743

```python
reserved = self.reserve(oid, items)   # 先扣库存
...
if risk >= RISK_RULES["reject_score"]:
    status = "rejected"
    # 订单 rejected，但 _RESERVATIONS 里还有预留，_INVENTORY 已经减了
    ...
    return order   # 不释放库存！
```

黑名单用户下单：库存被预留后风控拒绝，预留记录留在 `_RESERVATIONS`，`_INVENTORY` 减少。`InventoryAdmin.reconcile()` 能检测到 `orphan_reservations`，但**不会自动释放**。

---

### G-06：`TAX_EXEMPT_CATEGORIES` 在 checkout 主链路从未使用

**位置**：L854-862 定义，checkout L669 未读取

```python
TAX_EXEMPT_CATEGORIES = {
    "us": {"grocery", "book"},   # us book/grocery 免税
    "eu": {"book"},
    "uk": {"book", "fresh"},
    ...
}
```

checkout 用的是 `tax_amt = t * self.tax` 全额一刀切，US 用户购买 book/grocery 实际被收了 8% 税。`TaxCalculator` 和 `RegionalSettlement.settle_us/eu` 读了这张表，但主链路没有。

---

### G-07：`ConfigManager.set_tax_rate` 半生效

**位置**：`ConfigManager.set_tax_rate()` L2686-2690，注释 L2687-2688

```python
def set_tax_rate(self, region, rate):
    TAX_TABLE[region] = rate   # 改全局
    # 危险：OrderSystem.__init__ 里 self.tax = TAX_TABLE.get(region, 0.0)
    # 已建实例的 self.tax 是快照，改了全局对它们无效！
```

改税率后，已存在的 `OrderSystem` 实例（包括 `BatchProcessor` 持有的那个）不受影响；只有新建实例才用新税率。

---

### G-08：`calc_v1` percent 券阈值用 `>=`（与 checkout 的 `>` 不一致）

**位置**：`calc_v1()` L813-815

```python
elif c and c["type"] == "percent":
    if t >= c.get("threshold", 0):   # v1 用 >=
        t = t * (1 - c["rate"])
```

`checkout()` 对 percent 券用 `if t > c.get("threshold", 0):`（严格大于）。total 恰好等于阈值时，`calc_v1` 触发折扣而 checkout 不触发。

---

### G-09：`_CACHE` 永远是空 dict（死代码）

**位置**：L361，`reset_state()` L395

```python
_CACHE = {}   # 从未被任何代码写入或读取
# reset_state 里只是 _CACHE.clear()，也没意义
```

`_CACHE` 没有任何读写路径，是典型的"计划缓存但从未实现"死代码。

---

### G-10：`_SESSION` 写了但没用

**位置**：L362，`checkout()` L568，`OrderSystem.__init__()` L416

```python
_SESSION = {"current_user": None, "last_region": "cn"}
# checkout 写：_SESSION["current_user"] = user.get("id")
# __init__ 写：_SESSION["last_region"] = region
# 但没有任何代码读 _SESSION 来做逻辑判断
```

`_SESSION` 是全局状态，多并发会互相覆盖，且读取方为零——又是一处死代码。

---

### G-11：BOGO 券"最便宜一件"算法用折后单价

**位置**：`checkout()` L656-658

```python
cheapest = min(cands, key=lambda x: x["line"] / max(x["qty"], 1))
t = t - (cheapest["line"] / max(cheapest["qty"], 1))
```

`x["line"]` 是整行折后总价（`price×qty×rate`），除以 qty 得到"折后单价"。对于同品类多行的情况，折后单价最低的可能并不是原价最低的商品，导致赠送的不是"原价最便宜一件"。

---

### G-12：`country_to_region` 静默兜底（CA→us，NZ→au）

**位置**：`country_to_region()` L910-914，注释 L911

```python
def country_to_region(country, default="cn"):
    """传错就回默认区——静默兜底，是隐藏 bug 的好地方。"""
    return COUNTRY_TO_REGION.get(country.upper(), default)
```

加拿大（CA）→us（GST 税率与 us 8% 不同），新西兰（NZ）→au，未知国家→cn。传入 None 时有判断（返回 default），但传入空字符串或错误字符串会静默回 cn。

---

### G-13：订单状态机未被 checkout 使用

**位置**：`OrderStateMachine` L2610，`checkout()` L719-750

checkout 直接赋 `status = "confirmed"` / `"rejected"` / `"out_of_stock"` 字符串，完全绕过 `OrderStateMachine`。而 `DisputeCenter.resolve()` 直接改 `order["status"]` 也没走状态机。状态机只是摆设，实际系统里非法状态完全可以出现。

---

### G-14：`SubscriptionBilling` 季付有未文档化的 0.95 折扣

**位置**：`SubscriptionBilling.price()` L1974，注释明确说"季付私加的 0.95，文档里没写"

```python
elif period == "quarterly":
    base = monthly * 3 * 0.95   # 季付私加的 0.95，文档里没写
```

---

### G-15：`GiftCardService.apply_to_order` 事后改 total（绕过 breakdown）

**位置**：`GiftCardService.apply_to_order()` L1941-1947

```python
def apply_to_order(self, order, code):
    used = self.redeem(code, order.get("total", 0.0))
    order["total"] = _round2(order.get("total", 0.0) - used)
    order["giftcard_used"] = used
```

直接修改已结算订单的 `total`，不更新 `breakdown`。`PriceExplainer.explain()` 读 breakdown，看不到礼品卡抵扣，解释器与实际金额不一致。

---

## 6. 第一批特征测试

> 原则：**先锁住当前行为（含 bug），不是锁住期望行为**。每条测试都应该在不改任何代码的情况下绿灯通过。

### T-01：checkout happy path

```python
reset_state()
s = OrderSystem(region="cn")
items = [{"sku":"SKU-FRESH-1","price":20,"qty":3,"cat":"fresh","weight":1.0},
         {"sku":"SKU-BOOK-1","price":30,"qty":5,"cat":"book","weight":0.4}]
user = {"id":"u1","vip":True,"vip_level":2,"loyalty_points":500}
o = s.checkout(items, user, coupon="PCT10", use_points=200)
assert o["status"] == "confirmed"
assert o["total"] == 146.77           # 已验证 2026-06-10
assert o["breakdown"]["subtotal_after_cat"] == 174.0
assert o["status"] == "confirmed"
assert o["points_earned"] > 0
```

### T-02：EU electronics 双折（锁住 G-01 遗留行为）

```python
s = OrderSystem(region="eu")
items = [{"sku":"SKU-ELEC-1","price":100,"qty":2,"cat":"electronics","weight":1.0}]
o = s.checkout(items, {"id":"u","loyalty_points":0}, dry_run=True)
# EU + electronics qty>=2：0.95 * 0.95 = 0.9025，非 0.95
line = o["items"][0]["line"]
assert abs(line - 180.5) < 0.01         # 已验证：100×2×0.95×0.95=180.5，非 190
```

### T-03：积分基础 eu 用税前，cn 用税后（锁住 G-03）

```python
# cn: base_for_pts = after_tax
# eu: base_for_pts = sub_after_discounts（税前）
# 跑相同金额的 cn 和 eu 订单，锁住两边 points_earned 的比值
```

### T-04：order_rejected event 在 dry_run 时仍写入（锁住 G-04）

```python
reset_state()
s = OrderSystem(region="cn")
before = len(list(_EVENTS))
s.checkout(items, {"id":"bad","blacklist":True}, dry_run=True)
after = len(list(_EVENTS))
assert after == before + 1   # 锁住现状：dry_run 下仍 emit
assert list(_EVENTS)[-1]["kind"] == "order_rejected"
```

### T-05：风控拒单后库存泄漏（锁住 G-05）

```python
reset_state()
stock_before = _INVENTORY.get("SKU-ELEC-2", 0)
s = OrderSystem(region="cn")
o = s.checkout([{"sku":"SKU-ELEC-2","price":100,"qty":2,...}],
               {"id":"bad","blacklist":True})
assert o["status"] == "rejected"
# 库存已被扣
assert _INVENTORY.get("SKU-ELEC-2", 0) == stock_before - 2
# 预留仍存在
assert "SKU-ELEC-2" in str(_RESERVATIONS)
# reconcile 检测到泄漏
r = InventoryAdmin().reconcile(_ORDERS)
assert r["leak"] == True
```

### T-06：TAX_EXEMPT_CATEGORIES 在 checkout 中无效（锁住 G-06）

```python
# us book 应免税，但 checkout 仍收 8%
reset_state()
s = OrderSystem(region="us")
items = [{"sku":"SKU-BOOK-1","price":100,"qty":1,"cat":"book","weight":0.4}]
o = s.checkout(items, {"id":"u","loyalty_points":0}, dry_run=True)
# 锁住：tax = 100 * 0.08 = 8.0（不是 0）
assert abs(o["breakdown"]["tax"] - 8.0) < 0.01
```

### T-07：calc_v1 percent 券阈值 >= 与 checkout > 不一致（锁住 G-08）

```python
# total 恰好 = threshold = 100，percent 券
items_making_100 = [{"price":100,"qty":1,"cat":"digital"}]
user = {"id":"u"}
v1_result = calc_v1(items_making_100, user, "PCT10", "cn")  # t=100 >= 100 → 触发
s = OrderSystem(region="cn")
checkout_result = s.checkout(items_making_100, user, coupon="PCT10", dry_run=True)["total"]
# 两者不同（v1 打折，checkout 不打折）
assert v1_result != checkout_result
```

### T-08：country_to_region 静默兜底（锁住 G-12）

```python
assert country_to_region("CA") == "us"   # 加拿大→us
assert country_to_region("NZ") == "au"   # 新西兰→au
assert country_to_region("XX") == "cn"   # 未知→cn（静默兜底）
assert country_to_region(None) == "cn"   # None→cn
```

### T-09：SettlementReconciler 七套口径结果不全相同

```python
reset_state()
items = [{"sku":"SKU-BOOK-1","price":30,"qty":5,"cat":"book","weight":0.4}]
user = {"id":"u","vip":True,"vip_level":2,"loyalty_points":0}
r = SettlementReconciler().run(items, user, region="cn", coupon="PCT10")
assert r["all_agree"] == False   # 已验证 2026-06-10
assert r["spread"] == 43.38
assert set(r["distinct_values"]) == {92.0, 102.6, 114.0, 135.38}
```

### T-10：GiftCard apply_to_order 不更新 breakdown（锁住 G-15）

```python
# checkout 后再 apply giftcard，breakdown 的值不变
o = s.checkout(items, user)
total_before = o["total"]
bd_tax_before = o["breakdown"].get("tax")
GiftCardService().apply_to_order(o, "GC-TEST")  # 假设有余额
assert o["total"] < total_before   # total 变了
assert o["breakdown"].get("tax") == bd_tax_before  # breakdown 没变（锁住现状）
```

### T-11：_CACHE 永远是空（锁住 G-09 死代码）

```python
reset_state()
s = OrderSystem(region="cn")
s.checkout(items, user)
assert _CACHE == {}   # 永远空
```

### T-12：VIP 等级差异对比（三套规则均锁住）

```python
# 同一用户 vip_level=3，三套路径结果不同
items = [{"price":100,"qty":1,"cat":"digital"}]
user = {"id":"u","vip":True,"vip_level":3,"loyalty_points":0}
v0 = calc_v0(items, user, "cn")          # 一刀切 0.95 → 95
v1 = calc_v1(items, user, None, "cn")    # 3档，lv>=3 → 0.9 → 90
s = OrderSystem(region="cn")
main = s.checkout(items, user, dry_run=True)["total"]  # 5档，lv3 → 0.9 → 90
assert v0 == 95.0
assert v1 == 90.0
assert main == 90.0   # v1 和 main 这次相同，但仍要锁住
```

---

## 附录：与 advanced_modular_coupling 的结构对比

| 维度 | god_file_order_system | advanced_modular_coupling |
|------|-----------------------|--------------------------|
| 文件数 | 1（3197 行）| 13 个 .py 模块 |
| 结算路径 | 7 套（v0/v1/v2/checkout/v3/Regional/QuoteBuilder）| 2 套（checkout/quote，quote=dry_run）|
| 主要问题 | 多套实现口径不一，death-by-copy | 全局共享状态，线程不安全，循环依赖 |
| 循环依赖 | 无 | pricing ↔ engine |
| 状态隔离 | 差（_CACHE/_SESSION 写了没用）| 差（CTX 全局，engine.REGION 全局）|
| 品类折扣副本 | 6 处 | 2 处（discounts vs loyalty._own_subtotal）|
| 税口径副本 | 3 套 | 1 套（粗口径，未用免税表）|
| import 副作用 | 无 | coupons.py import 时调 register_promo_pack |
| 测试入口 | `configure_db(path)` 可切临时库 | `db.configure(path)` 可切临时库 |

详细的 advanced_modular_coupling 分析见：[02_modular_coupling_analysis.md](./02_modular_coupling_analysis.md)
