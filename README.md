# get-design-data

Coletor de **dados de design** de duas categorias de fonte, empacotável como um
executável Windows de duplo-clique:

- **Design systems (20):** design *tokens* (cores, tipografia, espaçamento…),
  *guidelines* em texto e inventário de componentes.
- **Galerias de inspiração (8):** listagens (nome, URL, thumbnail) dos sites em destaque.

Ao rodar, gera uma pasta `output/` com JSON estruturado + um **viewer HTML local**
que abre no navegador.

> Plano de arquitetura e decisões (validadas contra fontes oficiais): [`docs/PLANO.md`](docs/PLANO.md).

## Por que duas camadas

A pesquisa mostrou que **a maioria dos design systems não publica um JSON de tokens
pronto** — entrega módulos JS/TS ou CSS custom properties. Extrair de forma
confiável exige *importar a biblioteca com Node e serializar o tema*, o que só dá
para fazer em **build time** (o cliente Windows não terá Node). Por isso:

| Camada | Onde roda | O que faz |
|---|---|---|
| **1. Snapshot** (`tools/snapshot/`, Node) | build (dev/CI) | extrai os tokens das ~14 libs e grava `snapshots/tokens/<slug>.json` normalizados. Versionados e embutidos no `.exe`. |
| **2. Runtime** (`get_design_data/`, Python) | cliente (o `.exe`) | carrega os tokens do snapshot; busca **ao vivo** guidelines/componentes (httpx p/ SSR, Playwright p/ SPAs) e galerias; monta o viewer. |

## Uso (desenvolvimento, macOS/Linux/Windows)

```bash
# 1) tokens (Node 18+): gera snapshots/tokens/*.json
cd tools/snapshot && npm install --legacy-peer-deps && npm run snapshot && cd ../..

# 2) runtime (Python 3.9+)
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
playwright install chromium            # opcional: só para SPAs/galerias Cloudflare

# 3) coletar
python -m get_design_data                       # todas as fontes
python -m get_design_data --only carbon,mui,brutalist --no-open
python -m get_design_data --list                # lista as 28 fontes
python -m get_design_data --dry-run --only slds  # mostra o plano sem gravar
```

Principais flags: `--only <slugs>`, `--dry-run`, `--no-headless` (pula SPAs/Cloudflare),
`--onepagelove-key <key>`, `--max-pages N`, `--max-thumbnails N`, `--output DIR`,
`--snapshots DIR`, `--no-open`.

## Saída

```
output/
  manifest.json                       # status por fonte, contagens, versões, timestamps
  design-systems/<slug>/
    tokens.json  tokens.raw.json  guidelines.json  components.json  meta.json
  galleries/<slug>/
    entries.json  thumbnails/  meta.json
  viewer/index.html + data.js         # abre no navegador (dados inline)
```

Formato dos tokens: schema `gdd-tokens/1` (DTCG-like, folhas `{$type,$value}`) —
ver [`get_design_data/normalize.py`](get_design_data/normalize.py).

## Build do executável Windows

Guia completo (build sem ter Windows + uso do cliente): [`docs/USO-WINDOWS.md`](docs/USO-WINDOWS.md).

**Você não precisa de uma máquina Windows.** O PyInstaller não faz cross-compile,
então o build roda no **GitHub Actions** (runner `windows-latest`):

- Manual: aba **Actions → build-windows → Run workflow** → baixe o artefato
  (instalador `.exe` + zip portátil).
- Release: `git tag vX.Y.Z && git push origin vX.Y.Z` → publica um Release com os
  binários (a versão do instalador vem da tag).

O workflow ([`.github/workflows/build-windows.yml`](.github/workflows/build-windows.yml))
faz: deps → snapshot de tokens → **Chromium embutido** (`PLAYWRIGHT_BROWSERS_PATH=0`
+ `--collect-all playwright`) → PyInstaller **`--onedir`** → instalador **Inno Setup**
(`%LOCALAPPDATA%`, cria atalho). A justificativa dessas escolhas está em `docs/PLANO.md`
(onefile / "provisionar Chromium no 1º uso" foi descartada por ser frágil).

Numa máquina Windows local, o mesmo build sai de: `build\build-windows.ps1`.
Sem gerar `.exe`, o cliente com Python pode rodar do código com **`run.bat`**.

> **Assine** o `.exe`/setup com `signtool` (idealmente cert EV) para evitar
> falso-positivo do SmartScreen/Defender.

## Estado atual (verificado com dados reais)

- ✅ **18 snapshots de tokens** reais e válidos contra o schema — todos os design
  systems que têm tokens: `slds, gestalt, spectrum, radix, carbon, fluent-2, polaris,
  paste, material-3, antd, base, mui, mantine, chakra, primer, canvas, pajamas,
  atlassian` (ex.: radix 6048, spectrum 2419, carbon 2020, primer 1918 tokens).
  Formatos: JSON direto, `import-js` (Node), `parse-css` (CSS custom properties) e
  geração algorítmica (Material 3). `apple-hig` e `ai-elements` não têm tokens próprios.
- ✅ **Guidelines + componentes** via httpx (SSR): carbon, mui (94), antd (85),
  gestalt (80), fluent-2…
- ✅ **Guidelines SPA via headless**: material-3 (foundations renderizadas).
- ✅ **Galerias estáticas** (brutalist, cssda) com thumbnails; **Cloudflare via
  headless** (land-book: 403 no fetch simples → 27 entradas via Playwright).
- ✅ Viewer HTML, manifesto resiliente, degradação graciosa sem Chromium.
- ⏳ Seletores específicos para melhorar o parsing de algumas galerias (land-book/
  lapa) e nomes das entradas do brutalist (hoje heurística genérica).
- ⏳ Assinatura do `.exe` com `signtool` (requer certificado) e teste de *runtime* do
  instalador num Windows real (o CI compila e empacota, mas não executa o app).

## Licenças e riscos

- **⚠️ Workday Canvas — CC-BY-ND-4.0 (NoDerivatives):** marcado com
  `redistribute=false` no registro; normalizar/redistribuir derivados é restrito.
- **Apple HIG / Awwwards:** conteúdo proprietário (`redistribute=false`); coleta e
  **redistribuição** por conta do usuário.
- Demais fontes: MIT / Apache-2.0 / BSD-3 — a licença fica registrada em cada `meta.json`.
- O cliente HTTP usa User-Agent identificável e respeita `Crawl-delay`; **não** usar
  UA "Scrapy" no SiteInspire; Awwwards limitado à página base (robots).
- **One Page Love:** API oficial em beta privado — passe `--onepagelove-key`; sem
  chave, cai no fallback SSR.

## Layout do repositório

```
get_design_data/        runtime Python (registry, http_client, sources/, viewer/)
tools/snapshot/         pipeline Node (normalize/import-js/run + package.json)
snapshots/tokens/       snapshots de tokens versionados
build/                  spec do PyInstaller + build-windows.ps1
installer/              script Inno Setup
docs/PLANO.md           plano e decisões validadas
```
