param(
    [string]$EnvFile = ".env",
    [string]$MysqlDumpExe = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe",
    [string]$OutputDir = "backups"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$EnvPath = Join-Path $ProjectRoot $EnvFile
$OutputPath = Join-Path $ProjectRoot $OutputDir

if (-not (Test-Path -LiteralPath $EnvPath)) {
    throw ".env file not found: $EnvPath"
}
if (-not (Test-Path -LiteralPath $MysqlDumpExe)) {
    throw "mysqldump not found: $MysqlDumpExe"
}

function Get-DatabaseUrl([string]$Path) {
    $line = Get-Content -LiteralPath $Path | Where-Object { $_ -match "^DATABASE_URL=" } | Select-Object -First 1
    if (-not $line) {
        throw "DATABASE_URL not found in $Path"
    }
    return $line.Substring("DATABASE_URL=".Length).Trim()
}

function ConvertFrom-MySqlDatabaseUrl([string]$DatabaseUrl) {
    if ($DatabaseUrl -notmatch "^mysql") {
        throw "Backup script requires a mysql DATABASE_URL. Current value starts with: $($DatabaseUrl.Split(':')[0])"
    }
    $uri = [Uri]$DatabaseUrl
    $userInfo = $uri.UserInfo.Split(":", 2)
    if ($userInfo.Length -ne 2) {
        throw "DATABASE_URL must contain username and password."
    }
    return [PSCustomObject]@{
        User = [Uri]::UnescapeDataString($userInfo[0])
        Password = [Uri]::UnescapeDataString($userInfo[1])
        Host = $uri.Host
        Port = if ($uri.Port -gt 0) { $uri.Port } else { 3306 }
        Database = $uri.AbsolutePath.TrimStart("/")
    }
}

$database = ConvertFrom-MySqlDatabaseUrl (Get-DatabaseUrl $EnvPath)
New-Item -ItemType Directory -Force -Path $OutputPath | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupFile = Join-Path $OutputPath "$($database.Database)-$timestamp.sql"

$env:MYSQL_PWD = $database.Password
try {
    & $MysqlDumpExe `
        --protocol=TCP `
        -h $database.Host `
        -P $database.Port `
        -u $database.User `
        --single-transaction `
        --no-tablespaces `
        --default-character-set=utf8mb4 `
        --result-file=$backupFile `
        $database.Database
    if ($LASTEXITCODE -ne 0) {
        throw "Database backup failed."
    }
}
finally {
    Remove-Item Env:\MYSQL_PWD -ErrorAction SilentlyContinue
}

Write-Host "Backup created: $backupFile"
