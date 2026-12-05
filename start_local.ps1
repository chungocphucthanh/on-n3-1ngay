<#
.SYNOPSIS
    1-Click Launcher for N3 Mazii Local Exam Hub (PowerShell 5.1 Compatible)
#>

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$UvicornExe = Join-Path $ProjectRoot ".venv\Scripts\uvicorn.exe"
$FrontendDir = Join-Path $ProjectRoot "frontend"
$FrontendDistIndex = Join-Path $FrontendDir "dist\index.html"
$FfmpegFallbackBin = "D:\ffmpeg-2025-12-31-git-38e89fe502-full_build\bin"
$TargetUrl = "http://127.0.0.1:8000"

if (-not (Test-Path -LiteralPath $PythonExe)) {
    Write-Host "[ERROR] Virtual environment not found at: $PythonExe" -ForegroundColor Red
    Write-Host "Please create .venv and install backend dependencies first." -ForegroundColor Yellow
    exit 1
}

if (-not (Test-Path -LiteralPath $UvicornExe)) {
    Write-Host "[ERROR] uvicorn.exe not found at: $UvicornExe" -ForegroundColor Red
    exit 1
}

# Build frontend/dist automatically if missing
if (-not (Test-Path -LiteralPath $FrontendDistIndex)) {
    Write-Host "[INFO] frontend/dist/index.html not found. Building production frontend..." -ForegroundColor Cyan
    if (-not (Get-Command "npm" -ErrorAction SilentlyContinue)) {
        Write-Host "[ERROR] npm is not available on PATH to build frontend/dist." -ForegroundColor Red
        exit 1
    }
    Push-Location $FrontendDir
    try {
        npm run build
        if ($LASTEXITCODE -ne 0) {
            Write-Host "[ERROR] Frontend build failed with exit code $LASTEXITCODE." -ForegroundColor Red
            exit $LASTEXITCODE
        }
    }
    finally {
        Pop-Location
    }
}

# Enforce UTF-8 for Python subprocesses and stdio
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

# Ensure ffmpeg is available on PATH
if (-not (Get-Command "ffmpeg" -ErrorAction SilentlyContinue)) {
    if (Test-Path -LiteralPath (Join-Path $FfmpegFallbackBin "ffmpeg.exe")) {
        $env:PATH = "$FfmpegFallbackBin;$env:PATH"
        Write-Host "[INFO] Added ffmpeg fallback directory to PATH: $FfmpegFallbackBin" -ForegroundColor Cyan
    }
    else {
        Write-Host "[WARN] ffmpeg not found on PATH or at $FfmpegFallbackBin. Speaking evaluation may be unavailable." -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "==============================================================" -ForegroundColor Cyan
Write-Host "   N3 Mazii Local Exam Hub - Offline JLPT N3 Studio" -ForegroundColor White
Write-Host "   URL: $TargetUrl" -ForegroundColor Green
Write-Host "   Press Ctrl+C in this window to stop the server." -ForegroundColor DarkGray
Write-Host "==============================================================" -ForegroundColor Cyan
Write-Host ""

# Background waiter to open the browser once FastAPI /api/health responds
$browserJob = Start-Job -ScriptBlock {
    param($url)
    $healthUrl = "$url/api/health"
    for ($i = 0; $i -lt 60; $i++) {
        try {
            $resp = Invoke-WebRequest -Uri $healthUrl -UseBasicParsing -TimeoutSec 2
            if ($resp.StatusCode -eq 200) {
                Start-Process $url
                break
            }
        }
        catch {
            Start-Sleep -Milliseconds 500
        }
    }
} -ArgumentList $TargetUrl

try {
    & $UvicornExe backend.main:app --host 127.0.0.1 --port 8000
}
finally {
    if ($null -ne $browserJob) {
        Stop-Job -Job $browserJob -ErrorAction SilentlyContinue
        Remove-Job -Job $browserJob -Force -ErrorAction SilentlyContinue
    }
}
