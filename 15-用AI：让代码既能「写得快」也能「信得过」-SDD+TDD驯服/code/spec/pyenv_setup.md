# Python 环境 · pyenv 安装与使用

> 本课演示后端依赖 **Python 3.10**（见 [演示脚本](../演示脚本.md)）。
> 用 pyenv 在本地维护**独立于系统 Python** 的版本体系，避免与 OS / conda 全局环境混用。

## 快速启动（推荐：本地脚本）

项目已提供加载脚本 [`../backend/activate_pyenv.sh`](../backend/activate_pyenv.sh)，**每个新终端**执行一次即可：

```bash
# 在项目根目录 / From the project root
source code/backend/activate_pyenv.sh

# 或在 code/backend/ 目录下 / Or from the code/backend directory
source ./activate_pyenv.sh
```

预期输出：

```
✓ pyenv 已加载
  项目目录: /path/to/15-用AI：…-SDD+TDD驯服
  当前环境: sdd-tdd-3.10 (set by .../.python-version)
  Python:   Python 3.10.20 (/root/.pyenv/shims/python)
```

> **注意**：必须用 `source` 加载（修改当前 shell 的 PATH）。直接 `bash activate_pyenv.sh` **无效**。
>
> **常见误区**：`source ~/.pyenv` 是错的（那是目录，不是脚本）。

脚本会自动完成：

1. 设置 `PYENV_ROOT` 并将 pyenv 加入 `PATH`
2. 执行 `pyenv init` 与 `pyenv virtualenv-init`
3. `cd` 到项目根目录，读取 `.python-version` 激活 `sdd-tdd-3.10`
4. 打印当前 Python 版本与路径

### 手动加载（无脚本时）

```bash
source ~/.bashrc          # 若 ~/.bashrc 已配置 pyenv
cd "/path/to/15-用AI：…-SDD+TDD驯服"
pyenv version
python --version
```

若仍报 `Command 'pyenv' not found`，可手动执行：

```bash
export PYENV_ROOT="$HOME/.pyenv"
export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init - bash)"
eval "$(pyenv virtualenv-init -)"
source code/backend/activate_pyenv.sh   # 或按上面步骤 cd 到项目根 / Or cd to project root as described above
```

## 当前项目配置（已就绪）

| 项 | 值 |
|---|---|
| pyenv 安装位置 | `~/.pyenv` |
| Python 版本 | `3.10.20`（**已安装，无需再 `pyenv install`**） |
| 虚拟环境名 | `sdd-tdd-3.10` |
| 项目锁定文件 | 仓库根目录 `.python-version` → `sdd-tdd-3.10` |
| 加载脚本 | [../backend/activate_pyenv.sh](../backend/activate_pyenv.sh)（`source` 使用） |
| 依赖清单 | [../backend/requirements.txt](../backend/requirements.txt) |

进入项目根目录后，pyenv 会自动切换到 `sdd-tdd-3.10`：

```bash
cd "/path/to/15-用AI：…-SDD+TDD驯服"
python --version    # Python 版本 / Python version: Python 3.10.20
which python        # Python 路径 / Python path: ~/.pyenv/shims/python
```

---

## 一、安装 pyenv（WSL2 / Ubuntu）

### 1.1 安装编译依赖

pyenv 从源码编译 Python，需先装系统开发库：

```bash
# 若 apt 走代理报 400，可先 unset 再装 / If apt fails with proxy 400, unset proxy vars first
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY

sudo apt-get update
sudo apt-get install -y \
  make build-essential libssl-dev zlib1g-dev \
  libbz2-dev libreadline-dev libsqlite3-dev wget curl llvm \
  libncursesw5-dev xz-utils tk-dev libxml2-dev libxmlsec1-dev \
  libffi-dev liblzma-dev git
```

常见编译失败与缺失库的对应关系：

| 报错 | 需补装的包 |
|---|---|
| `No module named '_ssl'` | `libssl-dev` |
| `No module named '_bz2'` | `libbz2-dev` |
| `No module named 'readline'` | `libreadline-dev` |
| `No module named '_curses'` | `libncursesw5-dev` |

### 1.2 克隆 pyenv 与 virtualenv 插件

```bash
git clone https://github.com/pyenv/pyenv.git ~/.pyenv
git clone https://github.com/pyenv/pyenv-virtualenv.git \
  ~/.pyenv/plugins/pyenv-virtualenv
```

### 1.3 写入 shell 配置（`~/.bashrc` 或 `~/.zshrc`）

```bash
# pyenv：独立管理 Python 版本 / pyenv: independent Python version management
export PYENV_ROOT="$HOME/.pyenv"
[[ -d $PYENV_ROOT/bin ]] && export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init - bash)"
eval "$(pyenv virtualenv-init -)"
```

Zsh 用户将最后一行改为 `eval "$(pyenv init - zsh)"`。

生效：

```bash
source ~/.bashrc   # 或 source ~/.zshrc / Or source ~/.zshrc
pyenv --version
```

### 1.4 安装 Python 3.10 并创建项目虚拟环境

```bash
pyenv install 3.10.20

# 基于 3.10.20 创建命名虚拟环境 / Create a named virtualenv from 3.10.20
pyenv virtualenv 3.10.20 sdd-tdd-3.10

# 在项目根目录绑定本地环境（生成 .python-version） / Bind the local environment at project root
cd "/path/to/15-用AI：…-SDD+TDD驯服"
pyenv local sdd-tdd-3.10

# 安装后端依赖 / Install backend dependencies
pip install -U pip
pip install -r code/backend/requirements.txt
```

验证：

```bash
python --version          # Python 版本 / Python version: Python 3.10.20
pip list | grep fastapi   # 应有 fastapi / uvicorn / pytest / Should include fastapi / uvicorn / pytest
```

---

## 二、日常使用方法

### 2.1 版本与虚拟环境

```bash
pyenv versions              # 已安装的 Python 版本（* 为当前生效） / Installed Python versions (* means active)
pyenv virtualenvs           # 已创建的虚拟环境 / Created virtual environments
pyenv which python          # 当前 python 实际路径 / Current Python path
```

### 2.2 切换环境的作用域

| 命令 | 作用域 | 写入文件 |
|---|---|---|
| `pyenv shell 3.10.20` | 当前 shell 会话 | 无（临时） |
| `pyenv local sdd-tdd-3.10` | 当前目录及子目录 | `.python-version` |
| `pyenv global 3.10.20` | 用户默认（全局） | `~/.pyenv/version` |

**推荐**：本项目用 `pyenv local sdd-tdd-3.10`，只影响本仓库，不改动系统默认 Python。

### 2.3 安装 / 卸载

```bash
# 安装其他版本 / Install another version
pyenv install 3.12.0
pyenv install --list       # 查看可安装版本 / List installable versions

# 删除版本或虚拟环境 / Remove a version or virtual environment
pyenv uninstall sdd-tdd-3.10
pyenv uninstall 3.10.20
```

### 2.4 后端演示常用命令

在 `code/backend/` 下（或项目根目录，已激活 `sdd-tdd-3.10`）：

```bash
pip install -r requirements.txt
python -m pytest ../tests -q           # TDD 红/绿；测试代码统一放在 code/tests/ / Run red-green TDD tests from code/tests/
uvicorn app:app --reload               # 起服务（app.py 为课堂现场生成） / Start the server
# OpenAPI 契约 / OpenAPI contract: http://127.0.0.1:8000/openapi.json
# 交互式文档 / Interactive docs: http://127.0.0.1:8000/docs
```

---

## 三、Jupyter Notebook 内核（可选）

若 `.ipynb` 需使用同一 pyenv 环境，注册 ipykernel：

```bash
cd "/path/to/15-用AI：…-SDD+TDD驯服"
pip install ipykernel
python -m ipykernel install --user \
  --name sdd-tdd-3.10 \
  --display-name "Python 3.10 (SDD+TDD)"
```

在 Jupyter / VS Code / Cursor 中选择内核 **Python 3.10 (SDD+TDD)**。

---

## 四、与 conda 的关系

[../backend/README.md](../backend/README.md) 中保留了 macOS + conda 的示例；**WSL2 / Linux 本机**以 pyenv 为准：

| 场景 | 推荐 |
|---|---|
| WSL2 / Ubuntu 开发 | pyenv + `sdd-tdd-3.10` |
| macOS + Anaconda 已有 3.10 | `conda activate 3.10` 亦可 |
| 课堂演示 | 任选其一，保证 **Python 3.10** + `requirements.txt` 一致即可 |

两者不要混用同一项目目录下的 `pip install`（避免包装进错误的环境）。

---

## 五、故障排查

**新开终端后 `pyenv: command not found` 或 `python: command not found`**

- **首选**：`source code/backend/activate_pyenv.sh`（不依赖 `~/.bashrc` 是否已配置）
- 或检查 `~/.bashrc` 是否含 `PYENV_ROOT` 与 `pyenv init`，再执行 `source ~/.bashrc`
- 不要执行 `source ~/.pyenv`（那是目录）

**直接 `bash activate_pyenv.sh` 无效**

- 必须用 `source`：环境变量只会写入当前 shell，子进程 bash 退出后不会保留

**进入项目目录后仍是 system Python**

- 确认项目根目录存在 `.python-version`，内容为 `sdd-tdd-3.10`
- 执行 `pyenv local sdd-tdd-3.10` 重新绑定

**`pyenv install` 编译失败**

- 对照「1.1 安装编译依赖」补全 dev 包后重试：
  ```bash
  pyenv uninstall -f 3.10.20
  pyenv install 3.10.20
  ```

**pip 包装错环境**

- 用 `pyenv which python` 与 `pyenv which pip` 确认路径均在 `~/.pyenv/versions/.../sdd-tdd-3.10/` 下
