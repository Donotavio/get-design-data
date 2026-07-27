# Plano — Coletor de Dados de Design (`get-design-data`)

> **Este plano foi validado adversarialmente contra fontes oficiais** (npm registry,
> árvore de arquivos do GitHub/GitLab, docs oficiais, robots.txt e as próprias
> páginas). A seção "O que a verificação mudou" resume as correções aplicadas.

## Context

O usuário (otavio) precisa de uma ferramenta que **colete "informações de design"**
de duas categorias de fonte e entregue tudo num pacote consumível. O consumidor
final roda em **Windows** e deve **rodar por duplo-clique**, sem instalar
runtime/dependências. O dado servirá de base de referência de design (tokens,
guidelines, componentes) e de inspiração (galerias), possivelmente para depois
alimentar processos de IA.

**Descoberta central (validada):** os design systems **quase nunca publicam um JSON
de tokens pronto**. A maioria entrega tokens como **módulos JS/TS** ou **CSS custom
properties**; só uns poucos têm JSON de fato. Extrair de forma confiável a maioria
exige **importar a biblioteca com Node e serializar o tema** — algo que só dá para
fazer em *build time* (o cliente não terá Node). Scraping com navegador headless
fica restrito a 4 design systems SPA e às galerias protegidas.

### Decisões confirmadas com o usuário
- **Coletar:** tokens + guidelines em texto + inventário de componentes (design
  systems) + listagens/screenshots (galerias).
- **Escopo v1:** ambos, **faseado** — design systems primeiro, galerias depois.
- **Saída:** pasta de dados estruturados **+ viewer HTML local**.
- **Stack:** **Python + PyInstaller** (Windows). Node é usado **só em build time**.
- **Modelo:** leve + snapshot — tokens vêm de snapshot pré-extraído (build-time
  Node); guidelines/componentes/galerias são buscados **ao vivo** pelo cliente.
- **Headless no v1:** sim (Playwright) — para 4 design systems SPA e galerias Cloudflare.
- **Legal:** coletar tudo integral (usuário valida ToS). Ver "Licenças e riscos".

## O que a verificação mudou (correções aplicadas)

- **Headless encolheu:** Fluent 2 e Pinterest Gestalt **NÃO são SPA** (são SSR) —
  `fetch` simples serve. Headless só para **Material 3, Apple HIG, Adobe Spectrum,
  Uber Base**.
- **Tokens raramente são JSON:** só SLDS, Adobe Spectrum, Primer, Gestalt e o
  registry do AI Elements. Carbon/Atlassian/Workday/Polaris/Base/Chakra/Mantine/
  MUI/Ant = **JS/TS** (precisam de Node). GitLab e Radix-themes = **CSS vars**.
  → O extrator Node em build time deixa de ser "só 5 libs" e vira o **mecanismo
  principal**.
- **Caminhos de tokens corrigidos:** Polaris **não** tem `dist/*.json` (repo
  standalone é legacy → usar monorepo `Shopify/polaris`); Primer **não** tem
  `dist/json` (JSON em `dist/figma`/`dist/fallbacks`, DTCG em `src/tokens`); Radix
  themes em `packages/radix-ui-themes/src/styles/tokens/`.
- **Workday:** versão **v4.3.0** (não 3.x) e licença **CC-BY-ND-4.0** (NoDerivatives),
  não Apache-2.0 → risco de redistribuição.
- **Repos arquivados:** `material-foundation/material-tokens`, `gitlab-org/gitlab-ui`
  (dev migrou p/ o projeto design.gitlab.com), `Shopify/polaris-tokens` (legacy).
- **Fluent tokens** só existem em **alpha/nightly** → fixar versão exata.
- **Empacotamento:** "provisionar Chromium no 1º uso via onefile" é **frágil**
  (`sys.executable` não é Python no frozen; temp efêmero; `Program Files` não-gravável)
  → trocar por **Chromium embutido + `--onedir` + instalador + assinatura**.
- **Galerias:** OnePageLove API existe mas é **beta privado (precisa e-mail p/ key)**;
  SiteInspire pagina por **caminho** `/websites/page/N`; Awwwards `/websites/` base é
  fetchável e o **ToS não proíbe scraping explicitamente** (mas restringe uso comercial/
  reprodução); recent.design/land-book/lapa retornam **403** (o mecanismo Cloudflare/
  scroll é plausível, não comprovado).

## Matriz de extração — Design systems (validada)

| # | Sistema | Formato dos tokens | Método de extração | Fonte verificada | Licença | Docs |
|---|---|---|---|---|---|---|
| 1 | Material 3 | algorítmico | Node: `@material/material-color-utilities` (gera de seed) + `@material/web` | npm (Apache-2.0); `material-tokens` **arquivado** | Apache-2.0 | SPA→headless |
| 2 | Fluent 2 | JS/TS | Node import + serialize | `@fluentui/tokens` (alpha), `@fluentui/semantic-tokens` (nightly) | MIT | **SSR** |
| 3 | Apple HIG | — (sem tokens) | só guidelines (headless) | site `developer.apple.com` | proprietária | SPA→headless |
| 4 | IBM Carbon | Sass + JS | Node import `@carbon/themes`,`@carbon/colors`,`@carbon/type`,`@carbon/layout`,`@carbon/motion` | npm v11.77.0 | Apache-2.0 | SSR |
| 5 | Atlassian | JS módulos | Node import `@atlaskit/tokens` (`token-default-values.js`, `tokens-raw/*.js`) | npm v16.3.0 | Apache-2.0 | SSR* |
| 6 | Salesforce SLDS | **JSON** | fetch direto `design-tokens/dist/*.json` | `@salesforce-ux/design-system` v2.264 | BSD-3-Clause | SSR |
| 7 | Adobe Spectrum | **JSON** | fetch raw GitHub `packages/tokens/src/*.json` | `adobe/spectrum-design-data` | Apache-2.0 (repo) | SPA→headless |
| 8 | GitLab Pajamas | CSS vars | parse CSS vars de `@gitlab/ui` | npm v135.1 (`gitlab-ui` **arquivado**) | MIT | SSR* |
| 9 | Workday Canvas | CSS/SCSS/JS | Node import `@workday/canvas-tokens-web` v4.3 | npm v4.3.0 | **CC-BY-ND-4.0 ⚠️** | SSR |
| 10 | Twilio Paste | JSON/JS | fetch/Node `@twilio-paste/design-tokens` v10.15 | npm | MIT | SSR (site sai 31/jul/2026→GitHub) |
| 11 | Shopify Polaris | JS/CSS/SCSS | Node import `@shopify/polaris-tokens` v9.4.2 | monorepo `Shopify/polaris` | MIT | SSR (301→polaris-react) |
| 12 | GitHub Primer | **JSON**+CSS | fetch `dist/figma`/`dist/fallbacks` + DTCG `src/tokens` | `@primer/primitives` v11.9 | MIT | SSR |
| 13 | Pinterest Gestalt | **JSON**/CSS | fetch (Style Dictionary) `packages/gestalt-design-tokens` | npm v177 | Apache-2.0 | **SSR** |
| 14 | Radix UI | JS/CSS vars | `@radix-ui/colors` + parse `packages/radix-ui-themes/src/styles/tokens/*.css` | npm (colors v3, themes v3.3) | MIT | SSR* |
| 15 | Uber Base | TS | Node import `baseui` (`src/themes/light-theme/*`) | `baseui` v18.2 | MIT | SPA→headless |
| 16 | Chakra UI v3 | JS (runtime) | Node: serializar `defaultSystem` de `@chakra-ui/react` | repo `chakra-ui/chakra-ui` | MIT | SSR* |
| 17 | Mantine | JS (runtime) | Node: `DEFAULT_THEME` de `@mantine/core` | `default-theme.ts` | MIT | SSR* |
| 18 | MUI | JS (runtime) | Node: `createTheme()` de `@mui/material` | `packages/mui-material/src/styles/` | MIT | SSR |
| 19 | Ant Design | JS (runtime) | Node: `theme.getDesignToken()` de `antd` | `components/theme` | MIT | SSR |
| 20 | Vercel AI Elements | — (usa shadcn) | fetch registry JSON | `elements.ai-sdk.dev/api/registry/all.json` | Apache-2.0 | SSR |

`SSR*` = fortemente provável mas **não re-verificado** nesta rodada (Atlassian, GitLab,
Radix, Chakra, Mantine) — confirmar na implementação da Fase 2.

## Matriz de extração — Galerias (validada)

| Galeria | Método | Paginação verificada | robots/anti-bot | Licença/ToS |
|---|---|---|---|---|
| Brutalist Websites | httpx (página única) | — | `Crawl-delay: 3` | respeitar delay |
| CSS Design Awards | httpx (SSR) | `?page=N` (até ~959) | só bloqueia DotBot | ToS padrão |
| SiteInspire | httpx (SSR) + sitemaps | **`/websites/page/N`** (caminho) | bloqueia UA **Scrapy**; libera Claude-User em `/api/mcp` | evitar `/api/`,`/collections` |
| One Page Love | **API oficial** (fallback SSR) | via API | permissivo | **beta privado → precisa de key (e-mail)** |
| recent.design | Playwright | via `sitemap.xml` | **403** ao fetch | bloqueia bots de IA |
| Land-book | Playwright | filtros bloqueados no robots | **403** ao fetch | — |
| Lapa Ninja | Playwright (+stealth) | `/category/<x>/`, RSS `/post/index.xml` | **403** ao fetch | — |
| Awwwards | httpx (base) — só página base | `/websites/?` é robots-**disallow** | base OK; `?query` bloqueado | ToS: sem proibição explícita, mas "no uso comercial não autorizado" |

## Arquitetura

Duas camadas, refletindo a realidade verificada:

### Camada 1 — Pipeline de build (desenvolvedor/CI; tem Node + Playwright)
Gera o **dataset de tokens versionado** (`snapshots/tokens/*.json`), pois a extração
confiável da maioria exige Node. Um extrator por formato:
- **`import-js`**: importa a lib npm e serializa o tema (Material, Fluent, Carbon,
  Atlassian, Workday, Polaris, Base, Chakra, Mantine, MUI, Ant).
- **`fetch-json`**: baixa JSON direto (SLDS, Spectrum, Primer, Gestalt, AI Elements).
- **`parse-css`**: extrai CSS custom properties (GitLab, Radix themes).
- **`material-gen`**: gera roles M3 algoritmicamente via color-utilities.
Saída **normalizada** para um schema único DTCG-like (`{type,value}`), preservando o
raw. Rodado por `npm run snapshot`; snapshots commitados e embutidos no `.exe`.

### Camada 2 — Runtime do cliente (o executável Python + Chromium embutido)
1. **Tokens:** carrega os snapshots embutidos (Camada 1).
2. **Guidelines + componentes (ao vivo):**
   - **httpx + BeautifulSoup** para docs SSR (todos menos os 4 SPA) e para o registry
     JSON (AI Elements).
   - **Playwright** só para os 4 SPA: Material 3, Apple HIG, Adobe Spectrum, Uber Base.
3. **Galerias (ao vivo):**
   - **httpx**: Brutalist, CSS Design Awards, SiteInspire, Awwwards (só página base).
   - **API**: One Page Love (com key; fallback SSR sem key).
   - **Playwright**: recent.design, Land-book, Lapa Ninja.
4. **Assets:** baixa thumbnails/screenshots das galerias.
5. **Viewer:** gera `data.js` (dados inline) + template e abre no navegador.

Orquestrador **resiliente**: cada fonte isolada; falha de uma registra status no
`manifest.json` e não aborta a execução.

### Estrutura de código

```
get-design-data/
  tools/snapshot/                 # BUILD TIME (Node)
    import-js.mjs  fetch-json.mjs  parse-css.mjs  material-gen.mjs
    normalize.mjs  package.json    # importa as ~20 libs; gera snapshots/tokens/*.json
  snapshots/tokens/*.json          # tokens normalizados (versionados, embutidos)
  get_design_data/                 # RUNTIME (Python)
    __main__.py                    # CLI + progresso no console + orquestração + --only/--dry-run
    registry.py                    # definição de cada fonte (matriz acima)
    http_client.py                 # httpx: crawl-delay por domínio, UA identificável, retries
    browser.py                     # Playwright: contexto, stealth leve, scroll incremental
    sources/
      ds_tokens.py                 # carrega snapshots
      ds_guidelines_static.py      # docs SSR (httpx+bs4)
      ds_guidelines_headless.py    # 4 SPA (Playwright)
      ds_components.py             # inventário (SSR/registry/GitHub API)
      gallery_static.py            # Brutalist/CSSDA/SiteInspire/Awwwards
      gallery_onepagelove.py       # API + fallback SSR
      gallery_headless.py          # recent.design/Land-book/Lapa
    assets.py  manifest.py  normalize.py
    viewer/build_viewer.py  viewer/template/
  installer/get-design-data.iss    # Inno Setup
  build/get-design-data.spec       # PyInstaller (--onedir, --collect-all playwright)
  requirements.txt                 # httpx, beautifulsoup4, lxml, playwright, jsonschema
```

### Saída (o que o cliente recebe)

```
output/
  manifest.json                    # fontes, status, contagens, versões, timestamp
  design-systems/<slug>/
    tokens.json  tokens.raw.json  guidelines.json  components.json  meta.json
  galleries/<slug>/
    entries.json  thumbnails/  meta.json
  viewer/  index.html  data.js  assets/   # abre no navegador (dados inline, sem CORS/file://)
```

## Empacotamento (corrigido pela verificação)

- **PyInstaller `--onedir`** (não `--onefile`): sem re-extração para temp, browsers
  persistentes, menos falso-positivo de AV.
- **Chromium embutido**: `PLAYWRIGHT_BROWSERS_PATH=0 playwright install chromium`
  antes do build + `--collect-all playwright`. Elimina dependência de rede/proxy e de
  pasta gravável no cliente. (Tamanho final ~150–350 MB — trade-off assumido por
  causa do headless no v1.)
- **Instalador Inno Setup** que instala em `%LOCALAPPDATA%` e cria atalho — o cliente
  dá **duplo-clique no atalho** (mantém a UX de duplo-clique sem os problemas do onefile).
- **Assinatura `signtool`** (idealmente cert EV) para SmartScreen/Defender.
- **Node não é dependência do cliente** — só build time (`npm run snapshot`).
- *Alternativa mais leve, se o headless for cortado depois:* `--onefile` assinado
  (~30–50 MB) só com as fontes httpx/API. Não é o v1 (headless foi pedido).

## Plano faseado

- **Fase 0 — scaffolding:** pacote Python, `registry.py` (matriz), `http_client.py`,
  `manifest.py`, `__main__.py` com `--only/--dry-run`, esqueleto do viewer, `.spec` e
  `.iss`. *Entrega: exe que roda vazio e escreve manifest.*
- **Fase 1 — tokens (núcleo de valor):** `tools/snapshot/*` (Node, 4 extratores por
  formato) + `normalize` + `ds_tokens.py`. *Entrega: 20 `tokens.json` normalizados.*
- **Fase 2 — guidelines + componentes:** `ds_guidelines_static.py` (SSR),
  `ds_guidelines_headless.py` (4 SPA), `ds_components.py`. Confirmar os `SSR*` não
  testados (Atlassian/GitLab/Radix/Chakra/Mantine).
- **Fase 3 — galerias:** `gallery_static.py`, `gallery_onepagelove.py` (key),
  `gallery_headless.py` (Cloudflare), `assets.py`.
- **Fase 4 — viewer + empacotamento:** `build_viewer.py`, build `--onedir` com Chromium,
  instalador Inno Setup, assinatura, smoke test em Windows limpo.

## Licenças e riscos (usuário optou por "coletar tudo")

- **⚠️ Workday Canvas — CC-BY-ND-4.0 (NoDerivatives):** normalizar tokens para o schema
  interno é um **derivado** → redistribuir é juridicamente arriscado. Recomendação:
  guardar Workday **em raw + atribuição** e marcar como "não redistribuir derivado"
  no manifest (ou excluir da distribuição). Decisão final do usuário.
- **Apple HIG / Awwwards:** conteúdo proprietário/copyright; Awwwards restringe uso
  comercial. Coletar guidelines/thumbnails e **redistribuir** é responsabilidade do usuário.
- Demais fontes: MIT/Apache-2.0/BSD-3 — coleta OK; manter atribuição de licença no `meta.json`.
- **Boas práticas obrigatórias:** respeitar `Crawl-delay` (Brutalist=3s), **User-Agent
  identificável**, **não** usar UA "Scrapy" no SiteInspire, respeitar os `Disallow` do
  Awwwards (não paginar `/websites/?`), validar tarball npm por `dist.integrity`.
- **One Page Love:** precisa registrar e-mail para a **API key** (beta privado) — sem
  ela, cai no fallback SSR. Possível `needs input` na Fase 3.

## Verificação

- **Snapshot (Fase 1):** `cd tools/snapshot && npm i && npm run snapshot` deve gerar 20
  `snapshots/tokens/*.json` não-vazios; validar contra `jsonschema` do schema normalizado;
  conferir que Workday sai marcado com a licença ND.
- **Por fonte:** `python -m get_design_data --only <slug> --dry-run` e depois execução
  real; conferir contagens de tokens/componentes/guidelines/entradas no `manifest.json`.
- **SSR vs headless:** rodar `--only apple-hig` e `--only material-3` (Playwright deve
  retornar texto de guidelines, não shell vazio) e `--only fluent-2` (httpx deve bastar).
- **Galerias:** `--only brutalist` (respeita 3s), `--only land-book` (Playwright contorna 403).
- **End-to-end (o teste que importa):** instalar via Inno Setup numa **VM Windows limpa**,
  dar duplo-clique no atalho → cria `output/`, abre o viewer no navegador com dados
  navegáveis (paletas de cor renderizadas dos tokens, guidelines por sistema, galeria de
  thumbnails). Conferir `manifest.json`: todas as fontes com `ok` ou motivo de falha; a
  execução nunca aborta por falha isolada. Confirmar que o `.exe` assinado não é sinalizado
  pelo Defender/SmartScreen.

## Itens em aberto (known-unknowns)
- Confirmar `SSR*` (Atlassian/GitLab/Radix/Chakra/Mantine) na Fase 2.
- Mecanismo exato de bloqueio das 3 galerias 403 (assumido Cloudflare+scroll; ajustar
  stealth/scroll na Fase 3 conforme observado).
- Decisão do usuário sobre incluir/excluir Workday dada a licença ND.
