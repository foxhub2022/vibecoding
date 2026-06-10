# 01_read_legacy_structure · 架构梳理 spec

> 分析时间：2026-06-10  
> 用途：演示「读懂遗留代码 → 写 spec → 特征测试 → 小步重构」全流程的输入材料。

## 目录结构

| 输入 | 路径 | 说明 |
|------|------|------|
| 上帝文件 | [`god_file_order_system/order_system.py`](../god_file_order_system/order_system.py) | 3197 行单文件，7 套结算路径并存 |
| 结构耦合 | [`advanced_modular_coupling/`](../advanced_modular_coupling/) | 13 模块，全局 CTX + 循环依赖 |

## 文档索引

| 文档 | 内容 |
|------|------|
| [00_overview.md](./00_overview.md) | **目录级总览**：两套系统对比、统一状态地图、第一批测试优先级 |
| [01_god_file_analysis.md](./01_god_file_analysis.md) | 上帝文件完整梳理（§1–§6） |
| [02_modular_coupling_analysis.md](./02_modular_coupling_analysis.md) | 结构耦合系统完整梳理（§1–§6） |
| [03_characterization_tests.md](./03_characterization_tests.md) | 特征测试清单（设计稿 + 断言值） |
| [04_test_registry.md](./04_test_registry.md) | **已实现测试注册表**：34 条 pytest 与可疑行为对照 |
| [05_change_log.md](./05_change_log.md) | **改动记录**：每次 spec / 测试 / 重构的边界、验收与建议 commit |

## 架构图（浏览器打开）

| 文件 | 说明 |
|------|------|
| [architecture_overview.html](./architecture_overview.html) | **总览图**：两套遗留系统并列对比 |
| [god_file_architecture.html](./god_file_architecture.html) | 上帝文件内部：God Class + 7 条结算路径 + 全局状态 |
| [../advanced_modular_coupling/spec/architecture.html](../advanced_modular_coupling/spec/architecture.html) | order_engine 模块依赖与数据流 |

## 快速运行

```bash
# 上帝文件
python god_file_order_system/order_system.py

# 结构耦合
cd advanced_modular_coupling && python runner.py
```
