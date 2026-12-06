param(
    [string] $Python = 'python',
    [int] $Port = 8080
)

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $sentinelRuntime = './.venv/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $sentinelRuntime)) {
        & $Python -m venv --without-pip .venv
        if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
    }
    & $sentinelRuntime -m sentinel serve --demo --port $Port
    if ($LASTEXITCODE -ne 0) { throw 'SentinelAI exited with an error.' }
} finally {
    Pop-Location
}
