#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ ! -x ".venv/bin/python" ]]; then
  if command -v uv >/dev/null 2>&1; then
    echo "[graph-cli] using: uv run python -m src.main"
    exec uv run python -m src.main
  fi
  echo "Missing virtualenv: $ROOT_DIR/.venv"
  echo "Run dependency setup first (uv sync)."
  exit 1
fi

if [[ -f ".env" ]]; then
  set -a
  # shellcheck disable=SC1090
  source <(tr -d '\r' < ".env")
  set +a
fi

export PYTHONIOENCODING="${PYTHONIOENCODING:-utf-8:backslashreplace}"

exec ".venv/bin/python" -m src.main
