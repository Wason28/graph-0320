$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path $PSScriptRoot).Path
Set-Location $RepoRoot

Write-Host "[graph-mcp] starting MCP stdio server: python -m src.graph.mcp"
Write-Host "[graph-mcp] ensure venv deps installed (mcp>=1.13.0) and env vars set:"
Write-Host "  NOCOBASE_BASE_URL / NOCOBASE_TOKEN"
Write-Host "  OPENAI_BASE_URL / OPENAI_API_KEY / OPENAI_MODEL"

$hasUv = Get-Command uv -ErrorAction SilentlyContinue
if ($hasUv) {
  Write-Host "[graph-mcp] using: uv run python -m src.graph.mcp"
  uv run python -m src.graph.mcp
} else {
  Write-Host "[graph-mcp] uv not found, using: python -m src.graph.mcp"
  python -m src.graph.mcp
}

Write-Host "[graph-mcp] server exited. exit_code=$LASTEXITCODE"
