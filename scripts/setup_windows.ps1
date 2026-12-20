# Kahless local training — Windows-side setup.
# Run in an ADMIN PowerShell:
#   powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1
# Installs WSL2 + Ubuntu if missing, verifies the NVIDIA driver.
# After it finishes (and any reboot), open Ubuntu and run:
#   bash <(curl -s https://raw.githubusercontent.com/zolyfarkas/kahless/main/scripts/setup_wsl.sh)
# or clone the repo in Ubuntu and run scripts/setup_wsl.sh from there.

$ErrorActionPreference = "Continue"
$env:WSL_UTF8 = "1"  # wsl.exe list output is UTF-16LE by default; force UTF-8 for string matching

Write-Host "== NVIDIA driver check =="
$nvidia = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if ($nvidia) {
    nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
} else {
    Write-Warning "nvidia-smi not found. Install the latest GeForce driver from nvidia.com, reboot, rerun."
}

Write-Host "`n== WSL check =="
$wsl = Get-Command wsl -ErrorAction SilentlyContinue
if (-not $wsl) {
    Write-Warning "wsl.exe not found. Enable WSL: dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart"
    exit 1
}

wsl --update
$distros = wsl -l -q 2>$null
if ($distros -match "Ubuntu") {
    Write-Host "Ubuntu already installed."
    wsl -l -v
} else {
    Write-Host "Installing WSL2 + Ubuntu (reboot may be required)..."
    wsl --install -d Ubuntu
    Write-Host "If prompted, reboot, then launch Ubuntu once to create your Linux user."
    Write-Host "Then rerun this script or go straight to the WSL setup script."
    exit 0
}

# Ensure Ubuntu is on WSL2
$version = (wsl -l -v | Select-String "Ubuntu") -join ""
if ($version -match "\s1\s*$") {
    Write-Host "Converting Ubuntu to WSL2..."
    wsl --set-version Ubuntu 2
}

Write-Host "`n== GPU visibility inside WSL =="
wsl -d Ubuntu -- nvidia-smi --query-gpu=name,memory.total --format=csv
if ($LASTEXITCODE -ne 0) {
    Write-Warning "GPU not visible in WSL. Update the Windows NVIDIA driver, run 'wsl --shutdown', retry."
} else {
    Write-Host "`nWindows side OK. Next, inside Ubuntu:"
    Write-Host "  git clone https://github.com/zolyfarkas/kahless.git ~/kahless"
    Write-Host "  cd ~/kahless && bash scripts/setup_wsl.sh"
}
