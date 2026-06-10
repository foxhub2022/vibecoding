#!/usr/bin/env bash
# 加载 pyenv 并激活本项目 Python 环境（sdd-tdd-3.10） / Load pyenv and activate the project Python environment.
#
# 用法（必须在当前 shell 中 source，不要直接 bash 执行） / Usage: source this script in the current shell, do not run it with bash.
#   source code/backend/activate_pyenv.sh
#   # 或在 code/backend/ 目录下： / Or from the code/backend directory:
#   source ./activate_pyenv.sh
#
# 说明见 ../spec/pyenv_setup.md / See ../spec/pyenv_setup.md for details.

_activate_pyenv_sourced=0
if [[ "${BASH_SOURCE[0]:-}" != "${0:-}" ]]; then
  _activate_pyenv_sourced=1
fi

_activate_pyenv_fail() {
  echo "错误: $1" >&2
  if [[ $_activate_pyenv_sourced -eq 1 ]]; then
    return 1
  fi
  echo "请用 source 加载本脚本，例如: source code/backend/activate_pyenv.sh" >&2
  exit 1
}

# 定位项目根目录（含 .python-version） / Locate the project root that contains .python-version.
_activate_pyenv_script_dir="$(
  cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd
)"
_activate_pyenv_project_root="$(
  cd "$_activate_pyenv_script_dir/../.." && pwd
)"

# 1. 加载 pyenv / Load pyenv.
export PYENV_ROOT="${PYENV_ROOT:-$HOME/.pyenv}"

if [[ ! -d "$PYENV_ROOT" ]]; then
  _activate_pyenv_fail "未找到 pyenv（$PYENV_ROOT）。请先按 code/spec/pyenv_setup.md 第一节安装。"
fi

export PATH="$PYENV_ROOT/bin:$PATH"

if ! command -v pyenv >/dev/null 2>&1; then
  _activate_pyenv_fail "pyenv 命令不可用。请检查 $PYENV_ROOT/bin 是否在 PATH 中。"
fi

eval "$(pyenv init - bash)"
eval "$(pyenv virtualenv-init -)"

# 2. 进入项目根目录，让 .python-version 生效 / Enter the project root so .python-version takes effect.
cd "$_activate_pyenv_project_root" || _activate_pyenv_fail "无法进入项目根目录: $_activate_pyenv_project_root"

# 3. 校验虚拟环境 / Validate the virtual environment.
_expected_env="sdd-tdd-3.10"
if ! pyenv versions --bare | grep -qx "$_expected_env"; then
  _activate_pyenv_fail "虚拟环境 $_expected_env 不存在。请执行: pyenv virtualenv 3.10.20 $_expected_env"
fi

if [[ "$(pyenv version-name)" != "$_expected_env" ]]; then
  pyenv local "$_expected_env" 2>/dev/null || _activate_pyenv_fail "无法切换到 $_expected_env"
fi

# 4. 输出状态 / Print environment status.
echo "✓ pyenv 已加载"
echo "  项目目录: $_activate_pyenv_project_root"
echo "  当前环境: $(pyenv version)"
echo "  Python:   $(python --version 2>&1) ($(command -v python))"

unset _activate_pyenv_sourced _activate_pyenv_fail
unset _activate_pyenv_script_dir _activate_pyenv_project_root _expected_env
