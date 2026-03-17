#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_ROOT"

echo "[graph-mcp] starting MCP stdio server: python -m src.graph.mcp"
echo "[graph-mcp] ensure deps installed (mcp>=1.13.0) and env vars set:"
echo "  NOCOBASE_BASE_URL / NOCOBASE_TOKEN"
echo "  OPENAI_BASE_URL / OPENAI_API_KEY / OPENAI_MODEL"

if command -v uv >/dev/null 2>&1; then
  echo "[graph-mcp] using: uv run python -m src.graph.mcp"
  uv run python -m src.graph.mcp
else
  echo "[graph-mcp] uv not found, using: python -m src.graph.mcp"
  python -m src.graph.mcp
fi
