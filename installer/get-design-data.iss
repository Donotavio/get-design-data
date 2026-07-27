; Inno Setup — instalador do get-design-data para Windows.
; Instala em %LOCALAPPDATA% (per-user, sem admin -> diretório gravável, evitando
; o problema de Program Files não-gravável apontado na verificação de empacotamento).
; O cliente dá duplo-clique no atalho criado.
;
; Build (após gerar build/dist/get-design-data via PyInstaller):
;   "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\get-design-data.iss

#define AppName "get-design-data"
; A versão pode ser passada pelo CI a partir da tag: ISCC /DAppVersion=0.2.0 ...
; Sem override, usa o default abaixo.
#ifndef AppVersion
  #define AppVersion "0.2.0"
#endif
#define AppExe "get-design-data.exe"

[Setup]
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={localappdata}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\build\installer-out
OutputBaseFilename=get-design-data-setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
; Assine o setup depois (signtool) para reduzir avisos do SmartScreen/Defender:
;   signtool sign /fd SHA256 /a build\installer-out\get-design-data-setup-{#AppVersion}.exe

[Files]
; Copia a pasta --onedir inteira (inclui Chromium embutido).
Source: "..\build\dist\{#AppName}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
; WorkingDir gravável -> a pasta output/ e o viewer são criados aqui.
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalhos:"

[Run]
Filename: "{app}\{#AppExe}"; Description: "Executar agora"; Flags: postinstall nowait skipifsilent
