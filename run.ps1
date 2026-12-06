# Launches Ancillia on this computer.
#
#   .\run.ps1            Open the app at http://localhost:8501 (only this computer can reach it)
#   .\run.ps1 -Lan       Also let other devices on your network open it (for testing on a phone)
#   .\run.ps1 -Dev       Show full error details in the browser while you work on the code
#   .\run.ps1 -Port 8600 Use another port
#
# Double-click run.bat to do the same without opening PowerShell first.

param(
    [switch]$Lan,
    [switch]$Dev,
    [int]$Port = 8501
)

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

# Prefer a project virtual environment when there is one; otherwise use the Python on PATH.
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $found = Get-Command python -ErrorAction SilentlyContinue
    if ($null -eq $found) {
        Write-Host "Python isn't installed or isn't on PATH. Install Python 3.11+ from https://www.python.org/downloads/" -ForegroundColor Red
        exit 1
    }
    $python = $found.Source
}

# Install the app's packages the first time (or if any are missing).
& $python -c "import streamlit, qiskit, sklearn, scipy, plotly, matplotlib, pandas, numpy, pylatexenc" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing Ancillia's packages (first run only, this takes a few minutes)..." -ForegroundColor Cyan
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Package install failed; see the messages above." -ForegroundColor Red
        exit 1
    }
}

# Streamlit listens on every network interface by default, which lets anyone on the same Wi-Fi open the app.
# Listen on this computer only, unless -Lan asks otherwise.
$address = if ($Lan) { "0.0.0.0" } else { "127.0.0.1" }
$streamlitArgs = @("-m", "streamlit", "run", "app.py", "--server.address", $address, "--server.port", "$Port")
if ($Dev) {
    $streamlitArgs += @("--client.showErrorDetails", "full", "--client.toolbarMode", "developer")
}

if ($Lan) {
    Write-Host "Other devices on your network can open this app. Close this window to stop sharing it." -ForegroundColor Yellow
}
Write-Host "Starting Ancillia at http://localhost:$Port  (press Ctrl+C to stop)" -ForegroundColor Green
& $python @streamlitArgs
