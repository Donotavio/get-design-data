# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec — build --onedir do coletor com Chromium embutido.
#
# Pré-requisitos (rodar ANTES do pyinstaller, ver build/build-windows.ps1):
#   set PLAYWRIGHT_BROWSERS_PATH=0
#   playwright install chromium
# Isso instala o Chromium DENTRO do pacote playwright para ser varrido pelo
# collect_all abaixo (config validada como a mais robusta na pesquisa).
#
# Build:
#   pyinstaller build/get-design-data.spec --noconfirm
# Saída: build/dist/get-design-data/  (pasta -> empacotada pelo Inno Setup)

from PyInstaller.utils.hooks import collect_all
from pathlib import Path

block_cipher = None
ROOT = Path(SPECPATH).parent  # SPECPATH = pasta do .spec (build/)

# Coleta o pacote playwright inteiro (driver Node + Chromium embutido em PLAYWRIGHT_BROWSERS_PATH=0)
pw_datas, pw_binaries, pw_hidden = collect_all("playwright")

datas = [
    (str(ROOT / "snapshots"), "snapshots"),
] + pw_datas

hiddenimports = [
    "bs4", "lxml", "lxml.etree", "httpx", "jsonschema",
    "get_design_data.viewer.build_viewer",
] + pw_hidden

a = Analysis(
    [str(ROOT / "run_gdd.py")],
    pathex=[str(ROOT)],
    binaries=pw_binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter"],
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="get-design-data",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,   # console para o cliente ver o progresso
    icon=None,
)
# Obs.: `distpath` NÃO é parâmetro do COLLECT (é opção de linha de comando).
# O build passa `--distpath build/dist --workpath build/work` (ver workflow/ps1),
# o que faz a saída cair em build/dist/get-design-data (esperado pelo .iss).
coll = COLLECT(
    exe, a.binaries, a.zipfiles, a.datas,
    strip=False, upx=False, name="get-design-data",
)
