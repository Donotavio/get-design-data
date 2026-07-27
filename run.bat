@echo off
REM ============================================================================
REM  get-design-data - execucao a partir do codigo-fonte (alternativa ao .exe).
REM  Requer Python 3.11+ instalado (python.org). Os tokens ja vem no repo
REM  (snapshots/), entao NAO precisa de Node aqui. Duplo-clique para rodar.
REM ============================================================================
setlocal
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
  echo [ERRO] Python nao encontrado. Instale o Python 3.11+ de https://www.python.org/downloads/
  echo        e marque "Add Python to PATH" no instalador.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo == Criando ambiente virtual ==
  python -m venv .venv
)
call ".venv\Scripts\activate.bat"

echo == Instalando dependencias ==
python -m pip install --upgrade pip >nul
pip install -r requirements.txt

echo == Instalando navegador headless (download unico ~150MB) ==
python -m playwright install chromium

echo == Coletando dados de design ==
python -m get_design_data %*

echo.
echo Pronto. Veja a pasta output\ (o viewer abre no navegador).
pause
endlocal
