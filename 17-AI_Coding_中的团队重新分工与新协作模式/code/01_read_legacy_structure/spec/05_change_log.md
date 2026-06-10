# 改动记录（Change Log）

> 记录 `01_read_legacy_structure/` 下每次 spec / 测试 / 重构的边界与验收结果。  
> 原则：一次改动一条记录；行为不变由特征测试证明；不修 bug、不加功能。

---

## 记录模板

| 字段 | 说明 |
|------|------|
| **ID** | `CHG-YYYYMMDD-NN` |
| **类型** | spec / test / refactor / docs |
| **范围** | 动哪些文件 |
| **目的** | 为什么做 |
| **未动** | public API、行为面、故意不碰的可疑行为 |
| **验收** | `pytest tests/ -q` 结果 |
| **建议 commit** | 单行 commit message |

---

## CHG-20260610-01 · 架构梳理 spec

| 项 | 内容 |
|----|------|
| **类型** | spec |
| **范围** | `spec/00_overview.md`、`01_god_file_analysis.md`、`02_modular_coupling_analysis.md`、`architecture_overview.html`、`god_file_architecture.html`；`advanced_modular_coupling/spec/` |
| **目的** | 读懂遗留代码：public API、职责散落、状态地图、可疑行为、第一批测试建议 |
| **未动** | 业务代码 |
| **验收** | 文档审阅 |
| **建议 commit** | `docs(01): add legacy structure analysis spec and architecture diagrams` |

---

## CHG-20260610-02 · 特征测试设计与注册表

| 项 | 内容 |
|----|------|
| **类型** | spec |
| **范围** | `spec/03_characterization_tests.md`、`spec/04_test_registry.md` |
| **目的** | 把要锁住的现状写成可执行断言清单；建立测试 ↔ G/B 编号对照 |
| **未动** | 业务代码 |
| **验收** | 文档审阅 |
| **建议 commit** | `docs(01): add characterization test plan and registry` |

---

## CHG-20260610-03 · 特征测试实现（34 条）

| 项 | 内容 |
|----|------|
| **类型** | test |
| **范围** | `tests/conftest.py`、`tests/god_file/test_god_*.py`（5 文件）、`tests/modular_coupling/test_mod_*.py`（5 文件）、`pytest.ini` |
| **目的** | 用 pytest + 临时 SQLite 隔离锁住当前行为（含 G-01~G-09、B-02~B-09） |
| **未动** | 业务代码 |
| **隔离** | `god_isolated` / `mod_isolated` fixture；排除 `.venv/`、`*.db`、`.pytest_cache/` |
| **验收** | **34 passed** |
| **建议 commit** | `test(01): add characterization tests for god file and modular coupling` |

### 测试目录（按功能拆分）

```
tests/
├── conftest.py
├── god_file/
│   ├── test_god_public_api.py
│   ├── test_god_rejection_paths.py
│   ├── test_god_dry_run_events_audit.py
│   ├── test_god_pricing_suspicious.py      ← G-01~G-03, G-06
│   └── test_god_multi_impl_global.py       ← G-08~G-09, G-12, 七套结算
└── modular_coupling/
    ├── test_mod_public_api.py
    ├── test_mod_rejection_paths.py
    ├── test_mod_dry_run_events_audit.py
    ├── test_mod_pricing_suspicious.py      ← B-06, B-08
    └── test_mod_global_state_suspicious.py ← B-02~B-03, B-07, B-09
```

---

## CHG-20260610-04 · 测试文件按功能拆分

| 项 | 内容 |
|----|------|
| **类型** | test（结构） |
| **范围** | 自 `test_god_file_char.py` / `test_modular_coupling_char.py` 拆为上述 10 文件；更新 `04_test_registry.md` |
| **目的** | 按 public API / 拒绝路径 / 事件审计 / 计价可疑 / 全局状态 分文件，便于 review |
| **注意** | 子目录间测试模块名不可重复，采用 `test_god_*` / `test_mod_*` 前缀 |
| **未动** | 断言与业务代码 |
| **验收** | **34 passed** |
| **建议 commit** | `test(01): split characterization tests by functional area` |

---

## CHG-20260610-05 · 安全重构 Step 1：抽出 checkout 品类折扣

| 项 | 内容 |
|----|------|
| **类型** | refactor |
| **范围** | `god_file_order_system/order_system.py` — `OrderSystem` |
| **目的** | 小步重构：`checkout()` 第 1 步内联逻辑 → 私有方法，diff 可 review |
| **改动** | 新增 `_price_line_in_checkout(item)`、`_build_line_items(items)`；`checkout()` 改为 `t, line_items = self._build_line_items(items)` |
| **未动** | public API；`price_item()`（与 checkout 口径 intentionally 不同）；VIP / 券 / 税 / 库存 / 风控 / 事件顺序；**G-01 EU 双折保留在 `_price_line_in_checkout` 内** |
| **锁住的测试** | `test_god_public_api`、`test_god_pricing_suspicious`（尤其 G-01 line=180.5）、`test_god_multi_impl_global` |
| **验收** | **34 passed** |
| **建议 commit** | `refactor(god-file): extract checkout category discount into private methods` |

### 若测试变红，优先怀疑

| 失败测试 | 可能说明的行为变化 |
|----------|-------------------|
| `test_eu_electronics_double_discount_现状_G01` | EU electronics 双折 0.9025 被合并或删除 |
| `test_checkout_happy_path_confirmed_total` | 品类折或小计汇总逻辑改变 |
| `test_settlement_reconciler_seven_paths_differ_现状` | checkout 主链路 total 改变 |

---

## CHG-20260610-06 · 安全重构 Step 2：checkout 调用 vip_discount()

| 项 | 内容 |
|----|------|
| **类型** | refactor + test |
| **范围** | `order_system.py` — `checkout()` VIP 段；`tests/god_file/test_god_public_api.py` 新增 2 条边界测试 |
| **目的** | 消除 checkout 与 quote 的 VIP 双实现；内联 if/elif → `self.vip_discount(t, user)` |
| **未动** | `vip_discount()` 实现；`VIP_TIERS`；券 / 税 / 运费及后续步骤 |
| **新增测试** | `test_vip_level_0_no_discount_现状`（lv=0 不打折）；`test_vip_level_6_fallback_to_tier_5_现状`（lv=6 → 0.85） |
| **锁住的测试** | `test_god_public_api`（含 happy path）、`test_god_pricing_suspicious`（G-03）、`test_god_multi_impl_global` |
| **验收** | **36 passed** |
| **建议 commit** | `refactor(god-file): use vip_discount() in checkout step 2` |

---

## CHG-20260610-07 · 安全重构 Step 3：抽出 checkout 优惠券

| 项 | 内容 |
|----|------|
| **类型** | refactor + test |
| **范围** | `order_system.py` — 新增 `_resolve_coupon()`、`_apply_coupon_in_checkout()`；`tests/god_file/test_god_pricing_suspicious.py` 新增 2 条 |
| **目的** | checkout 第 3 步内联券逻辑 → 私有方法，保留 fixed / percent / firstorder / freeship / bogo 五类 |
| **未动** | 券阈值口径（percent `>` vs calc_v1 `>=`）；`force_freeship` 副作用；税 / 运费 / 积分及后续步骤 |
| **新增测试** | `test_freeship_coupon_zero_shipping_现状`（FREESHIP sub=50 shipping=0）；`test_bogo_cheapest_by_discounted_unit_现状_G11`（**G-11** after_coupon=57） |
| **锁住的测试** | `test_god_pricing_suspicious`（G-02 freeship 交互、G-11 BOGO 选件）、`test_god_public_api` |
| **验收** | **38 passed** |
| **建议 commit** | `refactor(god-file): extract checkout coupon logic into private methods` |

---

## CHG-20260610-08 · 安全重构 Step 4：抽出 checkout 税 / 运费

| 项 | 内容 |
|----|------|
| **类型** | refactor |
| **范围** | `order_system.py` — 新增 `_apply_tax()`、`_apply_shipping()` |
| **目的** | checkout 第 5~6 步内联逻辑 → 私有方法 |
| **未动** | 税 = `t * self.tax`（**G-06** TAX_EXEMPT 仍不用）；免运门槛仍用**税后** t（**G-02**）；`force_freeship` 仍读 `self._tmp` |
| **锁住的测试** | `test_god_pricing_suspicious`（G-02、G-03、G-06、FREESHIP）、`test_god_public_api` |
| **验收** | **38 passed** |
| **建议 commit** | `refactor(god-file): extract checkout tax and shipping into private methods` |

---

## CHG-20260610-09 · 安全重构 Step 5：抽出 checkout 积分

| 项 | 内容 |
|----|------|
| **类型** | refactor |
| **范围** | `order_system.py` — 新增 `_apply_points_burn()`、`_compute_points_earned()` |
| **目的** | checkout 第 8~9 步 → 私有方法，继续复用 `burn_points()` / `earn_points()` |
| **未动** | 100 积分 = 1 元；eu/uk 税前 vs 其它税后基数（**G-03**）；user 写回仍在 confirmed 落库段 |
| **锁住的测试** | `test_god_public_api`（happy path use_points=200）、`test_god_pricing_suspicious`（G-03） |
| **验收** | **38 passed** |
| **建议 commit** | `refactor(god-file): extract checkout points burn and earn into private methods` |

---

## CHG-20260610-10 · 安全重构 Step 6：抽出 checkout 风控 / 库存

| 项 | 内容 |
|----|------|
| **类型** | refactor |
| **范围** | `order_system.py` — 新增 `_score_risk()`、`_reserve_inventory()` |
| **目的** | checkout 第 10~11 步 → 私有方法，保留「先 reserve 再判风控拒单」顺序 |
| **未动** | **G-05** 拒单后库存不释放；dry_run 仍 emit order_rejected（**G-04**）；out_of_stock 判定 |
| **锁住的测试** | `test_god_rejection_paths`（G-05、out_of_stock）、`test_god_dry_run_events_audit`（G-04） |
| **验收** | **38 passed** |
| **建议 commit** | `refactor(god-file): extract checkout risk scoring and inventory reserve` |

---

## 待办（未执行）

| 计划 ID | 内容 | 前置 |
|---------|------|------|
| REF-04 | 抽出税 / 运费块 | ✅ CHG-20260610-08 |
| REF-05 | 积分 burn/earn 调用现有方法 | ✅ CHG-20260610-09 |
| REF-06 | 风控 + 库存顺序（G-05 顺序不变） | ✅ CHG-20260610-10 |
| REF-mod | 结构耦合 `loyalty._own_subtotal` 对齐 | **高风险**：会改 B-06，需单独决策 |

---

## Git 提交顺序建议

按时间线拆 commit，便于课堂演示「红绿不变」：

```text
1. docs(01): add legacy structure analysis spec and architecture diagrams
2. docs(01): add characterization test plan and registry
3. test(01): add characterization tests for god file and modular coupling
4. test(01): split characterization tests by functional area
5. refactor(god-file): extract checkout category discount into private methods
6. refactor(god-file): use vip_discount() in checkout step 2
7. refactor(god-file): extract checkout coupon logic into private methods
8. refactor(god-file): extract checkout tax and shipping into private methods
9. refactor(god-file): extract checkout points burn and earn into private methods
10. refactor(god-file): extract checkout risk scoring and inventory reserve
```

每步后执行：

```bash
cd code/01_read_legacy_structure
.venv/bin/pytest tests/ -q
```

---

## 更新说明

新增改动时：

1. 在本文件末尾追加一条 `CHG-YYYYMMDD-NN` 记录  
2. 同步更新 [04_test_registry.md](./04_test_registry.md)（若涉及新测试）  
3. 在 [README.md](./README.md) 索引中保持本文件可见
