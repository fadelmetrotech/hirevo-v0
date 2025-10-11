param(
  [Parameter(Mandatory=$false)][ValidateSet("up","down","migrate","seed","run","logs","psql","reset","test")]
  [string]$cmd = "up"
)

$ErrorActionPreference = "Stop"

# Robust repo path: works when run as a file OR pasted
$scriptPath = $MyInvocation.MyCommand.Path
if ([string]::IsNullOrWhiteSpace($scriptPath)) {
  $repo = (Get-Location).Path
} else {
  $repo = Split-Path -Parent $scriptPath | Split-Path -Parent
}
Set-Location $repo

function Ensure-Env {
  if (-not (Test-Path ".env")) {
@"
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=tm
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5433/tm
NEXT_PUBLIC_API_URL=http://localhost:8000
"@ | Set-Content .env -Encoding UTF8
  }
  # Export DATABASE_URL for this session
  $line = (Get-Content .env | Select-String "^DATABASE_URL=").ToString()
  if ($line) { $env:DATABASE_URL = $line.Split("=",2)[1] }
}

function Up {
  if (-not (Test-Path "infra\docker-compose.yml")) { throw "infra/docker-compose.yml not found" }
  if (-not (Test-Path "infra\.env")) {
@"
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=tm
"@ | Set-Content infra\.env -Encoding UTF8
  }
  # Force Postgres to 5433 mapping if needed
  (Get-Content infra\docker-compose.yml) -replace '\"5432:5432\"','"5433:5432"' | Set-Content infra\docker-compose.yml
  docker compose -f infra/docker-compose.yml up -d
  Start-Sleep -Seconds 3
  docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
  Write-Host "`nWaiting for Postgres readiness..." -ForegroundColor Cyan
  1..20 | ForEach-Object {
    $r = docker exec -t infra-postgres-1 pg_isready -U postgres 2>$null
    if ($LASTEXITCODE -eq 0 -and $r -like "*accepting connections*") { Write-Host "Postgres is ready." -ForegroundColor Green; return }
    Start-Sleep -Milliseconds 800
  }
  Write-Warning "Postgres not ready yet; continuing anyway."
}

function Down { docker compose -f infra/docker-compose.yml down }
function Reset { docker compose -f infra/docker-compose.yml down -v }

function Migrate {
  Ensure-Env
  Write-Host "Running alembic upgrade..." -ForegroundColor Cyan
  python -m alembic upgrade head
}

function Seed {
  Ensure-Env
  Write-Host "Seeding..." -ForegroundColor Cyan
  python scripts/seed.py
}

function RunApi {
  Ensure-Env
  Write-Host "Starting API on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
  python -m uvicorn services.api.app.main:app --reload --port 8000
}

function Logs { docker compose -f infra/docker-compose.yml logs -f --tail 200 }
function Psql { docker exec -it infra-postgres-1 psql -U postgres -d tm }

switch ($cmd) {
  "up"      { Up }
  "down"    { Down }
  "reset"   { Reset }
  "migrate" { Migrate }
  "seed"    { Seed }
  "run"     { RunApi }
  "logs"    { Logs }
  "psql"    { Psql }
  "test"    { Ensure-Env; pytest -q }
  default   { Write-Host "Unknown command"; exit 1 }
}
