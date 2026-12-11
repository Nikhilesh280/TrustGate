$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    python scripts/configure.py
    if ($LASTEXITCODE -ne 0) { throw 'Python 3 is required to generate the local configuration.' }
    docker compose up --build -d --wait
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose startup failed.' }
    Write-Host 'Open http://localhost:8000. Local reviewer credentials are in .env.'
} finally { Pop-Location }
