# 特征测试注册表

> 运行方式（在 `code/01_read_legacy_structure/` 下）：
>
> ```bash
> python3 -m venv .venv && .venv/bin/pip install pytest
> .venv/bin/pytest tests/ -v
> ```
>
> 原则：锁住**现状**，不判断是否合理。可疑行为在测试名或 docstring 中标注「现状」+ G/B 编号。

---

## 隔离策略（conftest.py）

| Fixture | 作用 |
|---------|------|
| `god_isolated` | `configure_db(临时 SQLite)` + `reset_state()`，关闭连接防泄漏 |
| `mod_isolated` | `db.configure(临时 SQLite)` + `reset_all()` |
| `sample_cart` / `sample_vip_user` / `elec_item` / `blacklist_user` | 与 runner.py、spec 一致的演示数据 |

每个测试函数独立临时库，不共享 `order_system.db` / `order_engine.db`。

---

## 测试目录结构

```
tests/
├── conftest.py
├── god_file/
│   ├── test_god_public_api.py
│   ├── test_god_rejection_paths.py
│   ├── test_god_dry_run_events_audit.py
│   ├── test_god_pricing_suspicious.py
│   └── test_god_multi_impl_global.py
└── modular_coupling/
    ├── test_mod_public_api.py
    ├── test_mod_rejection_paths.py
    ├── test_mod_dry_run_events_audit.py
    ├── test_mod_pricing_suspicious.py
    └── test_mod_global_state_suspicious.py
```

---

## 上帝文件 · `tests/god_file/`（21 条）

| 测试函数 | 锁住现状 | 行为面 |
|----------|----------|--------|
| `test_checkout_happy_path_confirmed_total` | GF-T01 主链路 total=146.77、subtotal=174.0 | public API / 返回结构 |
| `test_checkout_return_structure_keys` | checkout 返回 10 个字段的集合 | 返回结构 |
| `test_dispatch_checkout_public_api` | `dispatch_checkout` 走 OrderSystem 返回完整订单 | public API |
| `test_quote_public_api_returns_float` | quote 含运费 total=59.0（sub=50 未免运） | public API |
| `test_vip_level_0_no_discount_现状` | VIP lv=0 → after_vip=100（不打折） | VIP 边界 |
| `test_vip_level_6_fallback_to_tier_5_现状` | VIP lv=6 → after_vip=85, total=94 | VIP 边界 |
| `test_risk_reject_status_and_inventory_leak_现状_G05` | **G-05** 拒单后库存 5→3，reconcile leak=True | 拒绝路径 / 库存 |
| `test_out_of_stock_status` | qty=6 超库存 → out_of_stock，库存不变 | 拒绝路径 |
| `test_dry_run_confirmed_no_persist` | dry_run confirmed 不写 orders/events | dry_run |
| `test_dry_run_rejected_still_emits_order_rejected_现状_G04` | **G-04** dry_run 仍 emit order_rejected | 事件 |
| `test_confirmed_emits_order_confirmed_and_audit` | confirmed 写 order_confirmed + audit notify | 事件 / 审计 |
| `test_eu_electronics_double_discount_现状_G01` | **G-01** EU elec line=180.5（0.95²） | 计价口径 |
| `test_quote_vs_checkout_shipping_threshold_现状_G02` | **G-02** quote=235 vs checkout=216，免运口径不同 | 计价口径 |
| `test_points_base_us_after_tax_eu_pre_tax_现状_G03` | **G-03** us pts=112，eu pts=104 | 积分口径 |
| `test_tax_exempt_categories_unused_in_checkout_现状_G06` | **G-06** us book tax=8.0 非 0 | 税口径 |
| `test_freeship_coupon_zero_shipping_现状` | FREESHIP sub=50 未达门槛仍 shipping=0 | 券 / 运费 |
| `test_bogo_cheapest_by_discounted_unit_现状_G11` | **G-11** BOGO 按折后单价选件，after_coupon=57 | 券口径 |
| `test_calc_v1_percent_ge_vs_checkout_gt_现状_G08` | **G-08** v1=90 vs checkout=100 | 多套实现 |
| `test_country_to_region_silent_fallback_现状_G12` | **G-12** CA→us、XX→cn | 工具函数 |
| `test_cache_always_empty_现状_G09` | **G-09** _CACHE 永远 {} | 全局变量死代码 |
| `test_settlement_reconciler_seven_paths_differ_现状` | 七套 spread=43.38，all_agree=False | 多套实现 |

---

## 结构耦合 · `tests/modular_coupling/`（17 条）

| 测试函数 | 锁住现状 | 行为面 |
|----------|----------|--------|
| `test_checkout_happy_path_confirmed_total` | MC-T01 total=148.77、points=196 | public API |
| `test_checkout_return_structure_keys` | 返回 11 个字段（含 risk） | 返回结构 |
| `test_quote_public_api_is_dry_run_checkout` | quote == checkout(dry_run).total，不落库 | public API |
| `test_reset_all_public_api_clears_orders` | reset_all 后 orders=0 | public API |
| `test_risk_reject_inventory_leak_现状_B05` | **B-05** 拒单库存泄漏 leak=True | 拒绝路径 |
| `test_out_of_stock_status` | out_of_stock，库存仍为 5 | 拒绝路径 |
| `test_dry_run_confirmed_no_order_saved` | dry_run 不写 orders | dry_run |
| `test_dry_run_rejected_still_emits_order_rejected_现状_B04` | **B-04** dry_run 仍 emit rejected | 事件 |
| `test_confirmed_emits_order_confirmed_points_and_audit` | order_confirmed + points_earned + audit | 事件 / 审计 |
| `test_coupon_fixed_ge_vs_percent_gt_现状_B08` | **B-08** FIX10→90，PCT10→100 | 券阈值 |
| `test_loyalty_own_subtotal_book_points_现状_B06` | **B-06** book pts=47 非 40 | 积分暗算 |
| `test_burn_points_during_dry_run_现状_B03` | **B-03** dry_run+use_points 扣积分 100→50 | 积分 / dry_run |
| `test_user_dict_mutated_by_loyalty_earn_现状_B09` | **B-09** earn 就地改 user dict | 隐式副作用 |
| `test_eu_region_round_per_item_line_现状` | EU line=0.3（round 到分） | 区域规则 |
| `test_sequential_order_ids_increment` | ORD-1001 < ORD-1002，2 单落库 | 序列号 / 持久化 |
| `test_context_isolation_between_sequential_checkouts_现状_B02` | **B-02** 第二次 breakdown.subtotal=99 | 全局 CTX |
| `test_pricing_engine_circular_import_reload_现状_B07` | **B-07** reload 后 checkout 仍 callable | 循环依赖 |

---

## 与 spec 可疑行为清单对照

| 编号 | 是否有测试 | 测试函数 |
|------|-----------|----------|
| G-01 | ✓ | `test_eu_electronics_double_discount_现状_G01` |
| G-02 | ✓ | `test_quote_vs_checkout_shipping_threshold_现状_G02` |
| G-03 | ✓ | `test_points_base_us_after_tax_eu_pre_tax_现状_G03` |
| G-04 | ✓ | `test_dry_run_rejected_still_emits_order_rejected_现状_G04` |
| G-05 | ✓ | `test_risk_reject_status_and_inventory_leak_现状_G05` |
| G-06 | ✓ | `test_tax_exempt_categories_unused_in_checkout_现状_G06` |
| G-07 | — | ConfigManager 半生效（需多实例，留待第二批） |
| G-08 | ✓ | `test_calc_v1_percent_ge_vs_checkout_gt_现状_G08` |
| G-09 | ✓ | `test_cache_always_empty_现状_G09` |
| G-10 | — | _SESSION 写了未读（低优先级） |
| G-11 | ✓ | `test_bogo_cheapest_by_discounted_unit_现状_G11` |
| G-12~G-15 | — | 留待第二批（GiftCard 等） |
| B-01 | — | REGION 线程不安全（需并发，单线程不测） |
| B-02 | ✓ | `test_context_isolation_between_sequential_checkouts_现状_B02` |
| B-03 | ✓ | `test_burn_points_during_dry_run_现状_B03` |
| B-04 | ✓ | `test_dry_run_rejected_still_emits_order_rejected_现状_B04` |
| B-05 | ✓ | `test_risk_reject_inventory_leak_现状_B05` |
| B-06 | ✓ | `test_loyalty_own_subtotal_book_points_现状_B06` |
| B-07 | ✓ | `test_pricing_engine_circular_import_reload_现状_B07` |
| B-08 | ✓ | `test_coupon_fixed_ge_vs_percent_gt_现状_B08` |
| B-09 | ✓ | `test_user_dict_mutated_by_loyalty_earn_现状_B09` |

---

## 故意改坏验证（课堂演示）

重构或「修 bug」后，以下测试**应该变红**：

- 修复 G-05 / B-05 库存泄漏 → 拒单测试失败
- 修复 G-04 / B-04 dry_run emit → 事件测试失败
- 修复 G-01 EU 双折 → line 断言失败
- 统一七套结算口径 → reconciler spread 测试失败

这正是特征测试的价值：**先红后绿证明行为变化**。
