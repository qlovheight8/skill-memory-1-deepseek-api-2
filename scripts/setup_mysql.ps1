param(
    [string]$MysqlExe = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe",
    [string]$DatabaseName = "script_copywriter",
    [string]$DatabaseUser = "script_user"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $MysqlExe)) {
    throw "MySQL client not found: $MysqlExe"
}

function ConvertTo-PlainText([Security.SecureString]$SecureValue) {
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecureValue)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    }
}

$rootPassword = ConvertTo-PlainText (Read-Host "MySQL root password" -AsSecureString)
$projectPassword = ConvertTo-PlainText (Read-Host "New password for script_user" -AsSecureString)

if ($projectPassword -match "['\\]") {
    throw "Project password cannot contain a single quote or backslash in this setup script."
}

$sql = @"
CREATE DATABASE IF NOT EXISTS $DatabaseName CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS '$DatabaseUser'@'127.0.0.1' IDENTIFIED BY '$projectPassword';
ALTER USER '$DatabaseUser'@'127.0.0.1' IDENTIFIED BY '$projectPassword';
GRANT ALL PRIVILEGES ON $DatabaseName.* TO '$DatabaseUser'@'127.0.0.1';
FLUSH PRIVILEGES;
"@

$env:MYSQL_PWD = $rootPassword
try {
    & $MysqlExe --protocol=TCP -h 127.0.0.1 -P 3306 -u root --execute=$sql
    if ($LASTEXITCODE -ne 0) {
        throw "MySQL setup failed."
    }
}
finally {
    Remove-Item Env:\MYSQL_PWD -ErrorAction SilentlyContinue
    $rootPassword = $null
}

$encodedPassword = [uri]::EscapeDataString($projectPassword)
$databaseUrl = "mysql+pymysql://${DatabaseUser}:$encodedPassword@127.0.0.1:3306/${DatabaseName}?charset=utf8mb4"
$envPath = Join-Path $PSScriptRoot "..\.env"
$lines = Get-Content -LiteralPath $envPath
$updated = $lines | ForEach-Object {
    if ($_ -match "^DATABASE_URL=") { "DATABASE_URL=$databaseUrl" } else { $_ }
}
Set-Content -LiteralPath $envPath -Value $updated -Encoding utf8
$projectPassword = $null

Write-Host "MySQL project database and user are configured."
Write-Host "Run: .\.venv\Scripts\python.exe -m alembic upgrade head"

