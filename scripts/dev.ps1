# Start AuraVibe backend (uv FastAPI dev on :8000) and frontend (Vite on :5173)
$ErrorActionPreference = "Stop"

Write-Host "Starting AuraVibe backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$backend = Start-Process -FilePath "uv" -ArgumentList "run", "fastapi", "dev" -WorkingDirectory "$PSScriptRoot\..\backend" -PassThru

Write-Host "Starting AuraVibe frontend on http://127.0.0.1:5173 ..." -ForegroundColor Cyan
try {
    Push-Location "$PSScriptRoot\..\frontend"
    pnpm run dev
} finally {
    Pop-Location
    if ($backend -and -not $backend.HasExited) {
        Stop-Process -Id $backend.Id -Force
    }
}
