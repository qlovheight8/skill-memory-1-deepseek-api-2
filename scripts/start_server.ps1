param(
    [string]$HostAddress = "127.0.0.1",
    [int]$Port = 8000,
    [switch]$SkipMigration,
    [switch]$Reload
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $PythonExe)) {
    throw "Python virtual environment not found: $PythonExe"
}

Set-Location $ProjectRoot

if (-not $SkipMigration) {
    & $PythonExe -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) {
        throw "Database migration failed."
    }
}

$uvicornArgs = @("-m", "uvicorn", "app.api.main:app", "--host", $HostAddress, "--port", "$Port")
if ($Reload) {
    $uvicornArgs += "--reload"
}

Write-Host "Starting script-copywriter at http://${HostAddress}:$Port"
Write-Host "Open API docs: http://${HostAddress}:$Port/docs"
& $PythonExe @uvicornArgs
