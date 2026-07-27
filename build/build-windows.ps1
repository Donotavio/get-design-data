# Build do executável Windows (rodar numa máquina/VM Windows com Python 3.11+ e Node 18+).
# Produz: build/dist/get-design-data/  e  build/installer-out/get-design-data-setup-*.exe
#
# Uso:  powershell -ExecutionPolicy Bypass -File build\build-windows.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "== 1/5 venv + dependências Python ==" -ForegroundColor Cyan
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt pyinstaller

Write-Host "== 2/5 snapshot de tokens (Node) ==" -ForegroundColor Cyan
Push-Location tools\snapshot
npm install --no-audit --no-fund --legacy-peer-deps
npm run snapshot
Pop-Location

Write-Host "== 3/5 Chromium embutido (PLAYWRIGHT_BROWSERS_PATH=0) ==" -ForegroundColor Cyan
$env:PLAYWRIGHT_BROWSERS_PATH = "0"   # instala o Chromium DENTRO do pacote playwright
playwright install chromium

Write-Host "== 4/5 PyInstaller (--onedir) ==" -ForegroundColor Cyan
pyinstaller build\get-design-data.spec --noconfirm --distpath build\dist --workpath build\work

Write-Host "== 5/5 Instalador (Inno Setup) ==" -ForegroundColor Cyan
$iscc = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if (Test-Path $iscc) {
    & $iscc installer\get-design-data.iss
    Write-Host "Instalador em build\installer-out\" -ForegroundColor Green
} else {
    Write-Host "Inno Setup não encontrado; pulei o instalador. Pasta pronta em build\dist\get-design-data\" -ForegroundColor Yellow
}

Write-Host "`nDICA: assine o .exe e o setup com signtool para evitar avisos do SmartScreen/Defender." -ForegroundColor Yellow
