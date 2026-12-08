<#
.SYNOPSIS
    One-Click Installer for ZMR Chart Automation Studio (v1.2.5)
    Owner: Zion Market Research (ZMR) | Developed by Vipin
.DESCRIPTION
    Downloads the app, installs Python (if missing), sets up a virtual
    environment with all required libraries + Playwright Chromium, creates
    ZMR_IMAGE_AUTO.xlsx on the Desktop, and places a Desktop shortcut.
#>

param(
    [string]$GitHubUser = "Narayanwagh",
    [string]$RepoName   = "zmr-chart-studio",
    [string]$Branch     = "main",
    [string]$InstallDir = "$env:USERPROFILE\ZMR_Chart_Studio"
)

$ErrorActionPreference = "Stop"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  ZMR CHART AUTOMATION STUDIO v1.2.5 - AUTO INSTALLER" -ForegroundColor Cyan
Write-Host "  Owner: Zion Market Research (ZMR) | Developed by Vipin" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Check for Python 3.10+ (install via winget if missing)
function Get-PythonCmd {
    foreach ($cmd in @("python", "py")) {
        try {
            $ver = & $cmd --version 2>&1
            if ($ver -match "Python 3\.(\d+)") {
                if ([int]$Matches[1] -ge 10) { return $cmd }
            }
        } catch {}
    }
    return $null
}

$pyCmd = Get-PythonCmd
if (-not $pyCmd) {
    Write-Host "[1/6] Python 3.10+ not found. Installing Python 3.12 via winget..." -ForegroundColor Yellow
    winget install --id Python.Python.3.12 -e --source winget --accept-package-agreements --accept-source-agreements --silent
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
    $pyCmd = Get-PythonCmd
    if (-not $pyCmd) {
        Write-Host "[!] Python installed, but PATH refresh failed. Please close and reopen PowerShell, then re-run this command." -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "[1/6] Python found: $(& $pyCmd --version)" -ForegroundColor Green
}

# 2. Download repository ZIP from GitHub (works even without Git installed)
$zipUrl  = "https://github.com/$GitHubUser/$RepoName/archive/refs/heads/$Branch.zip"
$tempZip = Join-Path $env:TEMP "$RepoName.zip"
$tempExt = Join-Path $env:TEMP "$RepoName-extract"

Write-Host "[2/6] Downloading ZMR Chart Studio..." -ForegroundColor Yellow
if (Test-Path $tempZip) { Remove-Item $tempZip -Force }
if (Test-Path $tempExt) { Remove-Item $tempExt -Recurse -Force }

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Invoke-WebRequest -Uri $zipUrl -OutFile $tempZip -UseBasicParsing
Expand-Archive -Path $tempZip -DestinationPath $tempExt -Force

$extractedRoot = Get-ChildItem -Path $tempExt -Directory | Select-Object -First 1
if (-not (Test-Path $InstallDir)) {
    New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
}
Copy-Item -Path "$($extractedRoot.FullName)\*" -Destination $InstallDir -Recurse -Force
Remove-Item $tempZip -Force
Remove-Item $tempExt -Recurse -Force
Write-Host "      Installed files to: $InstallDir" -ForegroundColor Green

# 3. Create virtual environment and install dependencies
Write-Host "[3/6] Setting up Python environment & installing libraries..." -ForegroundColor Yellow
$venvDir = Join-Path $InstallDir ".venv"
if (-not (Test-Path $venvDir)) {
    & $pyCmd -m venv $venvDir
}
$venvPython  = Join-Path $venvDir "Scripts\python.exe"
$venvPythonW = Join-Path $venvDir "Scripts\pythonw.exe"

& $venvPython -m pip install --upgrade pip --quiet
& $venvPython -m pip install -r (Join-Path $InstallDir "requirements.txt") --quiet

# 4. Install Playwright Chromium
Write-Host "[4/6] Installing Playwright Chromium browser..." -ForegroundColor Yellow
& $venvPython -m playwright install chromium

# 5. Create Desktop template Excel file (ZMR_IMAGE_AUTO.xlsx) if not present
$desktopDir = [Environment]::GetFolderPath("Desktop")
$excelPath  = Join-Path $desktopDir "ZMR_IMAGE_AUTO.xlsx"
if (-not (Test-Path $excelPath)) {
    Write-Host "[5/6] Creating ZMR_IMAGE_AUTO.xlsx on Desktop..." -ForegroundColor Yellow
    & $venvPython -c "import openpyxl; wb=openpyxl.Workbook(); ws=wb.active; ws.title='Reports'; ws.append(['Market Name','Report Link']); wb.save(r'$excelPath')"
} else {
    Write-Host "[5/6] Desktop\ZMR_IMAGE_AUTO.xlsx already exists (kept intact)." -ForegroundColor Green
}

# 6. Create Desktop Shortcut with ZMR Icon
Write-Host "[6/6] Creating Desktop shortcut 'ZMR Chart Studio'..." -ForegroundColor Yellow
$shortcutPath = Join-Path $desktopDir "ZMR Chart Studio.lnk"
$scriptPath   = Join-Path $InstallDir "bulk_market_chart_generator.py"
$iconPath     = Join-Path $InstallDir "assets\zmr_badge_icon.ico"

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($shortcutPath)
$Shortcut.TargetPath = $venvPythonW
$Shortcut.Arguments = "`"$scriptPath`" --gui"
$Shortcut.WorkingDirectory = $InstallDir
$Shortcut.Description = "ZMR Chart Automation Studio v1.2.5 - Owner: Zion Market Research (ZMR) | Developed by Vipin"
if (Test-Path $iconPath) {
    $Shortcut.IconLocation = "$iconPath, 0"
}
$Shortcut.Save()
try {
    Add-Type -TypeDefinition 'using System; using System.Runtime.InteropServices; public class ShellUtil { [DllImport("shell32.dll")] public static extern void SHChangeNotify(int wEventId, int uFlags, IntPtr dwItem1, IntPtr dwItem2); }' -ErrorAction SilentlyContinue
    [ShellUtil]::SHChangeNotify(0x08000000, 0, [IntPtr]::Zero, [IntPtr]::Zero)
} catch {}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  INSTALLATION COMPLETE!" -ForegroundColor Green
Write-Host "  - App Folder : $InstallDir" -ForegroundColor Green
Write-Host "  - Excel File : $excelPath" -ForegroundColor Green
Write-Host "  - Shortcut   : Desktop -> ZMR Chart Studio" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
