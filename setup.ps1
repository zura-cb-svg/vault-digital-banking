$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path .env)) {
    $db = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
    $jwt = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
    @("POSTGRES_PASSWORD=$db", "JWT_SECRET=$jwt", "VAULT_PORT=8000") | Set-Content -Encoding ascii .env
    Write-Host "Created local .env (keep it private)."
} else { Write-Host "Existing .env preserved." }
docker compose up -d --build --wait
if ($LASTEXITCODE -ne 0) { throw "Docker Compose failed. Check Docker Desktop and the logs." }
Write-Host "Open http://localhost:8000 after the backend is healthy."
