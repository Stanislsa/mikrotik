param([string]$OutputDirectory = ".\backups")
$ErrorActionPreference = "Stop"
if (-not (Test-Path -LiteralPath ".env")) { throw "Fichier .env absent." }
$envLines = Get-Content -LiteralPath ".env"
$dbLine = $envLines | Where-Object { $_ -match '^DATABASE_URL=' } | Select-Object -First 1
if (-not $dbLine) { throw "DATABASE_URL manquant." }
$url = $dbLine.Substring("DATABASE_URL=".Length)
if ($url -notmatch '^postgresql\+psycopg://([^:]+):([^@]+)@([^:/]+)(?::(\d+))?/([^?]+)') { throw "Cette sauvegarde attend PostgreSQL dans DATABASE_URL." }
$userName = $Matches[1]; $password = $Matches[2]; $server = $Matches[3]; $port = if ($Matches[4]) { $Matches[4] } else { "5432" }; $database = $Matches[5]
New-Item -ItemType Directory -Path $OutputDirectory -Force | Out-Null
$target = Join-Path $OutputDirectory ("access_control_{0}.dump" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
$env:PGPASSWORD = $password
try { & pg_dump --host $server --port $port --username $userName --format custom --file $target $database; if ($LASTEXITCODE -ne 0) { throw "pg_dump a échoué." } }
finally { Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue }
Write-Output "Sauvegarde créée : $target"
