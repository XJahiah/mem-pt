# Launch from any directory with the local Codex Python, or Python 3.11+ on PATH.
$ErrorActionPreference = "Stop"
$runtime = Join-Path $HOME ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if (-not (Test-Path -LiteralPath $runtime)) { $runtime = "python" }
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    & $runtime -B -X utf8 main.py @args
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $code
