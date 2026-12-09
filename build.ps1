# 在這個工具自己的 .venv 打包免安裝 EXE。不修改系統 Python。
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    python -m venv (Join-Path $Root ".venv")
}

& $Python -m pip install --upgrade pip pyinstaller
& $Python -m PyInstaller `
    --noconfirm `
    --windowed `
    --onefile `
    --name PathAlias `
    --icon "assets\PathAlias.ico" `
    --add-data "assets\PathAlias.ico;assets" `
    main.py

Write-Output "EXE: $(Join-Path $Root 'dist\PathAlias.exe')"
