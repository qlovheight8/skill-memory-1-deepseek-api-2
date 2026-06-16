param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFile,
    [string]$EnvFile = ".env",
    [string]$MysqlExe = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe",
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$EnvPath = Join-Path $ProjectRoot $EnvFile
$ResolvedBackupFile = Resolve-Path $BackupFile

if (-not $Force) {
    throw "Restore is destructive. Re-run with -Force after confirming the backup file is correct."
}
if (-not (Test-Path -LiteralPath $EnvPath)) {
    throw ".env file not found: $EnvPath"
}
if (-not (Test-Path -LiteralPath $MysqlExe)) {
    throw "mysql client not found: $MysqlExe"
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
        throw "Restore script requires a mysql DATABASE_URL. Current value starts with: $($DatabaseUrl.Split(':')[0])"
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
$sourceFile = $ResolvedBackupFile.Path.Replace("\", "/")
$env:MYSQL_PWD = $database.Password
try {
    & $MysqlExe `
        --protocol=TCP `
        -h $database.Host `
        -P $database.Port `
        -u $database.User `
        --default-character-set=utf8mb4 `
        $database.Database `
        --execute="SOURCE $sourceFile"
    if ($LASTEXITCODE -ne 0) {
        throw "Database restore failed."
    }
}
finally {
    Remove-Item Env:\MYSQL_PWD -ErrorAction SilentlyContinue
}

Write-Host "Restore completed from: $($ResolvedBackupFile.Path)"
