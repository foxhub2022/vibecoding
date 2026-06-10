# 01_read_legacy_structure · 目录级总览

> 本目录包含两套**故意设计**的遗留订单结算系统，用于演示 AI 辅助的架构梳理与安全重构工作流。

---

## 两套输入对比

| 维度 | 上帝文件 `god_file_order_system` | 结构耦合 `advanced_modular_coupling` |
|------|----------------------------------|--------------------------------------|
| 体量 | 1 文件 · 3197 行 | 13 个 `.py` 模块 |
| 主要痛点 | **多套实现口径不一**（7 条结算路径） | **全局共享状态 + 循环依赖** |
| 主入口 | `dispatch_checkout()` → `OrderSystem.checkout()` | `order_engine.checkout()` |
| 结算路径数 | 7（v0/v1/v2/checkout/v3/Regional/QuoteBuilder） | 2（checkout / quote=dry_run） |
| 共享状态 | `_SESSION`、`_CACHE`（死代码）、模块级 dict 表 | `context.CTX`、`engine.REGION` |
| 循环依赖 | 无（全在一个文件里） | `pricing ↔ engine` |
| import 副作用 | 无 | `coupons.py` import 时调 `register_promo_pack()` |
| 测试隔离 | `configure_db(path)` 切临时 SQLite | `db.configure(path)` 切临时 SQLite |

---

## 1. Public API 汇总（下游依赖面）

### 上帝文件 — 极高风险入口

| 符号 | 风险 | 说明 |
|------|------|------|
| `dispatch_checkout` | **极高** | 统一入口，`FEATURE_FLAGS["use_legacy_v1"]` 分流 v1 / OrderSystem |
| `OrderSystem.checkout` | 高 | 12 步完整结算，返回 dict 含 `breakdown` |
| `OrderSystem.quote` | 高 | 报价口径与 checkout 不同（税前免运 vs 税后免运） |
| `CheckoutFacade.place_order` | 高 | 校验→支付→通知全链路，通知走 `NotificationDispatcher`（与 checkout 不同） |
| `calc_v0/v1/v2` | 中 | 遗留函数，仍被 BatchProcessor / SettlementReconciler 调用 |
| `reset_state()` | 中 | 测试/重跑必调 |

完整清单见 [01_god_file_analysis.md §1](./01_god_file_analysis.md#1-public-api--入口清单)。

### 结构耦合 — 极高风险入口

| 符号 | 风险 | 说明 |
|------|------|------|
| `checkout` | **极高** | 核心业务入口 |
| `quote` | 高 | `checkout(..., dry_run=True)` 的薄包装 |
| `config` / `store` / `inventory` / `context` | 高 | **直接暴露**全局模块，下游可读写 FLAGS、COUPONS、CTX |

完整清单见 [02_modular_coupling_analysis.md §1](./02_modular_coupling_analysis.md#1-public-api--入口清单)。

---

## 2. 职责板块（跨系统）

两套系统业务域相同，但散落方式不同：

| 职责 | 上帝文件散落位置 | 结构耦合散落位置 |
|------|-----------------|-----------------|
| 结算编排 | `OrderSystem.checkout()` L562–760 | `engine.checkout()` |
| 品类折扣 | checkout 内联 + `price_item()` + 6 处副本 | `discounts.category_discount()` + `loyalty._own_subtotal()` **两套** |
| VIP 折扣 | checkout 内联 5 档 + `vip_discount()` | `discounts.apply_vip()` |
| 优惠券 | checkout L631–661（5 种类型） | `coupons.apply_coupon()`（3 种） |
| 税费 | checkout 粗口径 `t×rate` | `taxship.apply_tax()` 粗口径 |
| 运费 | checkout 用**税后** t 判免运 | `taxship.apply_shipping()` 用**subtotal** 判免运 |
| 风控 | `OrderSystem.risk_score()` + `ExtRiskEngine` | `risk.score()` |
| 库存 | `OrderSystem.reserve()` | `inventory.reserve()` |
| 积分 | checkout 内 + `LoyaltyManager` 两套 | `loyalty.earn/burn()` |
| 持久化 | `_OrderTable` + `OrderRepository` | `store.save()` |
| 通知 | `OrderSystem.notify()` + `NotificationDispatcher` 两套 | `notify.send()` |

---

## 3. 状态地图（合并）

### 数据库

| 系统 | 文件 | 表 |
|------|------|-----|
| 上帝文件 | `order_system.db` | orders, inventory, reservations, audit, events, gift_cards, payments, seq |
| 结构耦合 | `order_engine.db` | orders, inventory, reservations, audit, events, seq |

### 进程级全局（均非线程安全）

| 上帝文件 | 结构耦合 |
|----------|----------|
| `FEATURE_FLAGS`, `TAX_TABLE`, `COUPON_CATALOG` | `config.FLAGS`, `config.COUPONS` |
| `_CACHE`（死代码）, `_SESSION`（写了未读） | `context.CTX`, `engine.REGION` |
| `_db_state` | `db._state` |

### 事件类型（写入 events 表）

| 事件 | 上帝文件 | 结构耦合 |
|------|----------|----------|
| `order_confirmed` | ✓ notify | ✓ notify.send |
| `order_rejected` | ✓ **dry_run 仍 emit** | ✓ **dry_run 仍 emit** |
| `order_refunded` | ✓ RefundEngine | — |
| `points_earned` | — | ✓ loyalty.earn |

---

## 4. 多套实现并存（核心风险）

### 上帝文件：7 条结算路径

`SettlementReconciler.run()` 实测（book×5 + VIP lv2 + PCT10 + cn）：

```
checkout=102.6  calc_v0=135.38  calc_v1=102.6  calc_v2=102.6
regional=114.0  v3_exp=92.0     quote_builder=92.0
spread=43.38  all_agree=False
```

### 结构耦合：品类折扣双实现

- `discounts.category_discount()`：book qty≥5 → 0.8
- `loyalty._own_subtotal()`：book qty≥2 → 0.95（缺 0.8 档）→ 积分基础偏高

---

## 5. 可疑行为速查（重构前必锁）

### 两套系统共有

| ID | 行为 |
|----|------|
| 共有-01 | 库存预留**先于**风控拒绝 → rejected 订单占用库存（`reconcile()["leak"]=True`） |
| 共有-02 | `order_rejected` event **不受 dry_run 保护** |
| 共有-03 | 运费免运阈值与报价/小计口径不一致 |

### 上帝文件独有（G-01 ~ G-15）

见 [01_god_file_analysis.md §5](./01_god_file_analysis.md#5-可疑行为清单)。

### 结构耦合独有（B-01 ~ B-09）

见 [02_modular_coupling_analysis.md §5](./02_modular_coupling_analysis.md#5-可疑行为清单)。

---

## 6. 第一批特征测试优先级

> 原则：**先锁当前行为（含 bug），不是锁期望行为**。

| 优先级 | 测试 | 系统 | 锁住 |
|--------|------|------|------|
| P0 | happy path 完整金额 | 两套 | 主链路回归基线 |
| P0 | 风控拒单 + 库存泄漏 | 两套 | 共有-01 |
| P0 | dry_run + order_rejected emit | 两套 | 共有-02 |
| P1 | 优惠券阈值边界 fixed≥ vs percent> | 两套 | 边界不对称 |
| P1 | EU electronics 双折 0.9025 | 上帝文件 | G-01 |
| P1 | book 积分基础偏高 | 结构耦合 | B-06 |
| P1 | SettlementReconciler 七套不一致 | 上帝文件 | spread>0 |
| P2 | TAX_EXEMPT 主链路未用 | 上帝文件 | G-06 |
| P2 | pricing↔engine 循环 import | 结构耦合 | B-07 |

完整用例与断言值见 [03_characterization_tests.md](./03_characterization_tests.md)。

---

## 7. 架构图

- [architecture_overview.html](./architecture_overview.html) — 两套系统并列总览
- [god_file_architecture.html](./god_file_architecture.html) — 上帝文件详情
- [order_engine 模块图](../advanced_modular_coupling/spec/architecture.html) — 结构耦合详情
