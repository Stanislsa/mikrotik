param([Parameter(Mandatory=$true)][string]$File, [switch]$Clean)
$ErrorActionPreference = "Stop"
if (-not (Test-Path -LiteralPath ".env")) { throw "Fichier .env absent." }
if (-not (Test-Path -LiteralPath $File)) { throw "Sauvegarde introuvable." }
$dbLine = Get-Content -LiteralPath ".env" | Where-Object { $_ -match '^DATABASE_URL=' } | Select-Object -First 1
$url = $dbLine.Substring("DATABASE_URL=".Length)
if ($url -notmatch '^postgresql\+psycopg://([^:]+):([^@]+)@([^:/]+)(?::(\d+))?/([^?]+)') { throw "Cette restauration attend PostgreSQL dans DATABASE_URL." }
$userName = $Matches[1]; $password = $Matches[2]; $server = $Matches[3]; $port = if ($Matches[4]) { $Matches[4] } else { "5432" }; $database = $Matches[5]
Write-Warning "La restauration écrase les tables portant le même nom dans la base $database."
$env:PGPASSWORD = $password
try { $restoreArgs = @('--host',$server,'--port',$port,'--username',$userName,'--dbname',$database,'--no-owner'); if ($Clean) { $restoreArgs += '--clean' }; $restoreArgs += $File; & pg_restore @restoreArgs; if ($LASTEXITCODE -ne 0) { throw "pg_restore a échoué." } }
finally { Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue }
Write-Output "Restauration terminée dans $database."
