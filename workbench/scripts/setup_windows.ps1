param(
    [string]$QtRoot = "D:\Qt",
    [string]$QtVersion = "6.8.3",
    [string]$QtKit = "msvc2022_64",
    [string]$QtArch = "win64_msvc2022_64",
    [switch]$SkipCheck
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Write-Host "Repo: $RepoRoot"
Set-Location $RepoRoot

Write-Host ""
Write-Host "[1/4] Python venv and dependencies"
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        py -3 -m venv .venv
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        python -m venv .venv
    } else {
        Write-Host "Python 3.11+ not found. Install Python and re-run this script." -ForegroundColor Red
        exit 1
    }
}
if (-not (Test-Path $VenvPython)) {
    Write-Host "Failed to create .venv\Scripts\python.exe" -ForegroundColor Red
    exit 1
}
& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $VenvPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host ""
Write-Host "[2/4] Visual Studio C++ toolchain"
$Pf86 = ${env:ProgramFiles(x86)}
if (-not $Pf86) { $Pf86 = "C:\Program Files (x86)" }
$VsWhere = Join-Path $Pf86 "Microsoft Visual Studio\Installer\vswhere.exe"
$VsPath = $null
if (Test-Path $VsWhere) {
    $VsPath = & $VsWhere -latest -products * `
        -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 `
        -property installationPath | Select-Object -First 1
}
if (-not $VsPath) {
    Write-Host "未找到带 C++ 工具链的 Visual Studio。" -ForegroundColor Yellow
    Write-Host "请安装 Visual Studio Build Tools（Desktop development with C++）或运行："
    Write-Host "  winget install Microsoft.VisualStudio.2022.BuildTools"
    Write-Host "安装后再执行本脚本。"
    exit 1
}
Write-Host "Visual Studio: $VsPath"

Write-Host ""
Write-Host "[3/4] Qt $QtVersion ($QtArch)"
$QtPath = Join-Path $QtRoot (Join-Path $QtVersion $QtKit)
$QtConfig = Join-Path $QtPath "lib\cmake\Qt6\Qt6Config.cmake"
if (-not (Test-Path $QtConfig)) {
    Write-Host "Qt not found at $QtPath - installing with aqtinstall (about 400 MB)..."
    & $VenvPython -m pip install aqtinstall
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $VenvPython -m aqt install-qt windows desktop $QtVersion $QtArch -O $QtRoot --archives qtbase qttools
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
if (-not (Test-Path $QtConfig)) {
    Write-Host "Qt config not found after install: $QtConfig" -ForegroundColor Red
    exit 1
}
Write-Host "Qt: $QtPath"

Write-Host ""
Write-Host "[4/4] Environment check"
if ($SkipCheck) {
    Write-Host "Skipped (-SkipCheck)."
    exit 0
}
& $VenvPython (Join-Path $RepoRoot "workbench\scripts\check_env.py") --qt-root $QtPath --smoke --client-build
exit $LASTEXITCODE
