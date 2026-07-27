# Uso no Windows

Há três caminhos, do mais recomendado ao mais simples.

---

## A) Gerar o instalador `.exe` SEM ter uma máquina Windows (GitHub Actions)

O PyInstaller **não** faz cross-compile (não dá para gerar um `.exe` Windows a
partir de macOS/Linux). A solução é deixar o **GitHub Actions** compilar num runner
Windows na nuvem — você não precisa de Windows nenhum.

**Rodar sob demanda:**
1. No GitHub, abra a aba **Actions** → workflow **build-windows** → **Run workflow**.
2. Ao terminar (~5–10 min), baixe o artefato **`get-design-data-windows`**, que contém:
   - `get-design-data-setup-<versão>.exe` — o instalador para o cliente
     (em build manual sem tag a versão sai como `0.0.0-dev`);
   - `get-design-data-portable.zip` — a pasta portátil (alternativa sem instalar).

**Gerar um Release (recomendado para distribuir):**
```bash
git tag vX.Y.Z        # ex.: v0.2.0 — a versão do instalador vem daqui
git push origin vX.Y.Z
```
A tag dispara o workflow e publica um **Release** com o instalador e o zip anexados
— é só mandar o link do Release para o cliente.

### Assinatura de código (opcional, recomendado)

O workflow **assina automaticamente** o `.exe` e o instalador **se** você
configurar dois GitHub Secrets (Settings → Secrets and variables → Actions):

- `WINDOWS_CERT_PFX_BASE64` — seu certificado `.pfx` em base64
  (`base64 -i cert.pfx` no macOS/Linux, ou `certutil -encode` no Windows).
- `WINDOWS_CERT_PASSWORD` — a senha do `.pfx`.

Sem esses secrets, o build roda normalmente e **pula** a assinatura (o `.exe` sai
não assinado e o cliente verá o aviso do SmartScreen — *Mais informações →
Executar assim mesmo*). Um certificado **EV** dá reputação imediata no SmartScreen;
OV/standard acumula reputação com o tempo. A lógica está em `build/sign.ps1`.

---

## B) O cliente instala e usa (fluxo do usuário final)

1. Recebe o **`get-design-data-setup-<versão>.exe`** e dá **duplo-clique**.
   - Instala em `%LOCALAPPDATA%\get-design-data` (não precisa de admin) e cria
     atalhos no Menu Iniciar e na Área de trabalho.
   - Se aparecer o aviso azul do **SmartScreen** (quando o `.exe` não está assinado):
     *Mais informações → Executar assim mesmo*.
2. Dá **duplo-clique no atalho "get-design-data"**.
   - Abre uma **janela de console** com o progresso fonte a fonte (`OK / PARTIAL`).
   - Ao terminar, o **viewer abre sozinho no navegador**.
3. Resultado em `%LOCALAPPDATA%\get-design-data\output\`:
   `manifest.json`, `design-systems/…`, `galleries/…` e `viewer\index.html`
   (dê duplo-clique nele para reabrir depois).

**Requisitos do cliente:** apenas **conexão com a internet** (guidelines e galerias
são buscadas ao vivo). Tokens e o navegador Chromium **já vêm embutidos** — sem
download extra no primeiro uso.

**Coletar um subconjunto / usar a API do One Page Love:** crie um atalho ou `.bat`
apontando para o exe com argumentos, por exemplo:
```bat
"%LOCALAPPDATA%\get-design-data\get-design-data.exe" --only carbon,mui,brutalist --onepagelove-key SUACHAVE
```
Sem argumentos, coleta todas as 28 fontes.

---

## C) Rodar do código-fonte, sem gerar `.exe` (requer Python)

Para quem tem (ou aceita instalar) **Python 3.11+** — útil para testar rápido. Os
tokens já vêm versionados no repositório (`snapshots/`), então **não** precisa de Node.

1. Baixe o repositório (ZIP pelo GitHub ou `git clone`).
2. Dê **duplo-clique em `run.bat`** (na raiz). Ele cria o ambiente, instala as
   dependências, baixa o Chromium (uma vez, ~150 MB) e roda o coletor.

Alternativa portátil: baixe o `get-design-data-portable.zip` do Actions/Release,
extraia numa pasta **gravável** (ex.: Documentos ou Área de trabalho — evite
`Arquivos de Programas`) e rode `get-design-data.exe` de dentro dela.

---

## Solução de problemas

- **SmartScreen/antivírus bloqueia:** o `.exe` não assinado é sinalizado por
  heurística. Assine com `signtool` para distribuir sem atrito, ou oriente o cliente
  a usar *Executar assim mesmo*.
- **"Chromium não encontrado":** só ocorre no modo C sem `playwright install chromium`.
  No instalador/portátil o Chromium está embutido.
- **Pasta não-gravável:** rode a versão portátil a partir de uma pasta do usuário
  (o instalador já usa `%LOCALAPPDATA%`, que é gravável).
