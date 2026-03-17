$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path

# Prefer native Windows execution via uv when available.
# The legacy path used WSL + run-cli.sh, which requires WSL and a Linux-style venv.
Set-Location $root

$hasUv = Get-Command uv -ErrorAction SilentlyContinue
if ($hasUv) {
    $env:PYTHONIOENCODING = "utf-8:backslashreplace"
    Write-Host "[graph-cli] using: uv run python -m src.main"
    uv run python -m src.main
    exit $LASTEXITCODE
}

# Fallback: run via WSL if uv is not installed on Windows.
$wslPath = (& wsl.exe wslpath -a ($root -replace '\\', '/')).Trim()
if (-not $wslPath) { throw "Failed to resolve WSL path for $root" }
wsl.exe bash -lc "cd '$wslPath' && ./run-cli.sh"
