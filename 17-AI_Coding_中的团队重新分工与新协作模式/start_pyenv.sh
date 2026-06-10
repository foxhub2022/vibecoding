#!/usr/bin/env bash
set -euo pipefail

COURSE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_NAME="$(<"$COURSE_DIR/.python-version")"

cd "$COURSE_DIR"

if ! command -v pyenv >/dev/null 2>&1; then
  echo "pyenv is not available in PATH. Please install pyenv first." >&2
  exit 1
fi

export PYENV_ROOT="${PYENV_ROOT:-$HOME/.pyenv}"
eval "$(pyenv init -)"

if pyenv commands | awk '{print $1}' | grep -qx "virtualenv-init"; then
  eval "$(pyenv virtualenv-init -)"
fi

if ! pyenv prefix "$ENV_NAME" >/dev/null 2>&1; then
  echo "pyenv environment '$ENV_NAME' does not exist." >&2
  echo "Create it with: pyenv virtualenv 3.10.20 $ENV_NAME" >&2
  exit 1
fi

pyenv shell "$ENV_NAME"

echo "Activated pyenv environment: $(pyenv version-name)"
echo "Python: $(python --version)"
echo "pip: $(python -m pip --version)"
echo "Course directory: $COURSE_DIR"

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  echo
  echo "Opening a subshell with this environment. Type 'exit' to leave it."
  exec "${SHELL:-/bin/bash}"
fi
