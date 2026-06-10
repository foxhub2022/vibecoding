# 待办事项 API · 后端（课1 命题演示）

> **代码不在这里——它在课堂上从 [spec](../spec/todo_api_spec.md) 现场生成。**
> 这个目录只放：环境依赖 + 运行说明。规格与行为规范统一维护在 `../spec/`；`app.py / openapi.json` 与 `../tests/` 下的测试都是现场长出来的产物。

## 这个演示在演什么

从一份人能审完的 spec，用 SDD + TDD 现场长出可信代码：
`spec 探讨（人确认）→ AI 按 spec 写测试（红）→ AI 补实现（绿）→ 产出 OpenAPI 契约 → 契约约束前端`。
完整编排见 [../演示脚本.md](../演示脚本.md)。

## 环境

**WSL2 / Linux（pyenv，推荐）** — 安装步骤见 [../spec/pyenv_setup.md](../spec/pyenv_setup.md)。

```bash
# 每个新终端先加载 pyenv 环境（在项目根目录） / Load pyenv first in each new terminal from project root
source code/backend/activate_pyenv.sh
pip install -r requirements.txt
```

**macOS（conda）**

```bash
source /opt/homebrew/anaconda3/etc/profile.d/conda.sh
conda activate 3.10
pip install -r requirements.txt
```

## 现场会用到的命令（代码现场生成后）

```bash
python -m pytest ../tests -q # TDD 的红/绿；测试代码统一放在 code/tests/ / Run red-green TDD tests from code/tests/
uvicorn app:app --reload     # 起服务 / Start the server
# http://127.0.0.1:8000/openapi.json  —— 机器可读契约 = 前端的 spec / Machine-readable contract for the frontend
# http://127.0.0.1:8000/docs          —— 交互式文档 / Interactive API docs
```

## 文件

| 文件 | 作用 | 谁产生 |
|---|---|---|
| `../spec/agent_rules.md` | SDD + TDD 行为规范 | 预置 |
| `../spec/todo_api_spec.md` | SDD 产物：人确认的规格 | **你带去（驱动）** |
| `../spec/pyenv_setup.md` | pyenv 安装与 Python 3.10 环境说明 | 预置 |
| `activate_pyenv.sh` | 一键加载 pyenv + 激活 `sdd-tdd-3.10`（`source` 使用） | 预置 |
| `requirements.txt` | 运行环境 | 预置 |
| `app.py` / `openapi.json` / `../tests/test_*.py` | 实现 / 契约 / 测试 | **课堂现场生成** |

> 课前请用同一套 spec 自己现场跑一遍，把产物存进 `_backup_现场产物/`（git 忽略）当断网后备——后备也是过程生成的，不是手写的。
