# Assina binário(s) com signtool SE houver certificado (via env do workflow).
# Sem certificado, apenas avisa e sai 0 (assinatura é opcional).
#
# Env esperados (mapeados de GitHub Secrets no workflow):
#   CERT_PFX_B64   - certificado .pfx em base64 (secret WINDOWS_CERT_PFX_BASE64)
#   CERT_PASSWORD  - senha do .pfx (secret WINDOWS_CERT_PASSWORD)
param([Parameter(Mandatory = $true)][string]$Path)
$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($env:CERT_PFX_B64)) {
    Write-Host "Sem certificado (WINDOWS_CERT_PFX_BASE64 ausente) - pulando assinatura de '$Path'."
    exit 0
}

$pfx = Join-Path $env:RUNNER_TEMP "gdd-cert.pfx"
[IO.File]::WriteAllBytes($pfx, [Convert]::FromBase64String($env:CERT_PFX_B64))

$signtool = Get-ChildItem "C:\Program Files (x86)\Windows Kits\10\bin\*\x64\signtool.exe" -ErrorAction SilentlyContinue |
    Sort-Object FullName -Descending | Select-Object -First 1
if (-not $signtool) { throw "signtool.exe nao encontrado (Windows SDK)." }

$targets = Get-ChildItem $Path -ErrorAction Stop
foreach ($t in $targets) {
    Write-Host "Assinando $($t.FullName)"
    & $signtool.FullName sign /f $pfx /p $env:CERT_PASSWORD /fd SHA256 `
        /tr http://timestamp.digicert.com /td SHA256 $t.FullName
    if ($LASTEXITCODE -ne 0) { throw "signtool falhou em $($t.FullName)" }
}
Remove-Item $pfx -Force
