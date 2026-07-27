// Pipeline de build (Node): extrai design tokens das ~20 libs e grava snapshots
// normalizados em snapshots/tokens/<slug>.json. Rodar com: `npm run snapshot`.
//
// Cada fonte é isolada: falha de uma (ex.: peer React ausente) vira 'skip' com o
// motivo, sem derrubar o pipeline. Os slugs devem casar com registry.py (Python).

import { mkdir, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { SCHEMA_ID, buildDoc, normalizeTree, countLeaves } from "./normalize.mjs";
import { EXTRACTORS } from "./import-js.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const OUT_DIR = resolve(HERE, "../../snapshots/tokens");

const SLDS = "https://cdn.jsdelivr.net/npm/@salesforce-ux/design-system@2.264.0/design-tokens/dist";
const GESTALT = "https://cdn.jsdelivr.net/npm/gestalt-design-tokens@177.0.12/dist/json/classic";
const SPECTRUM = "https://raw.githubusercontent.com/adobe/spectrum-design-data/main/packages/tokens/src";
const PRIMER = "https://cdn.jsdelivr.net/npm/@primer/primitives@11.9.0/dist/css";
const WORKDAY = "https://cdn.jsdelivr.net/npm/@workday/canvas-tokens-web@4.3.0/css";
const GITLAB = "https://cdn.jsdelivr.net/npm/@gitlab/ui/src/tokens/build/css";

// Tabela de fontes de tokens (build-time). ------------------------------------
const SOURCES = [
  // fetch-json (valores resolvidos, sem npm install)
  { slug: "slds", name: "Salesforce Lightning (SLDS 2)", license: "BSD-3-Clause", method: "fetch-json",
    files: { colors: `${SLDS}/colors.json`, palettes: `${SLDS}/palettes.json`, font: `${SLDS}/font.json` } },
  { slug: "gestalt", name: "Pinterest Gestalt", license: "Apache-2.0", method: "fetch-json",
    files: { light: `${GESTALT}/variables-light.json`, dark: `${GESTALT}/variables-dark.json` } },
  { slug: "spectrum", name: "Adobe Spectrum", license: "Apache-2.0", method: "fetch-json",
    files: {
      "color-palette": `${SPECTRUM}/color-palette.json`,
      "semantic-color-palette": `${SPECTRUM}/semantic-color-palette.json`,
      layout: `${SPECTRUM}/layout.json`,
      typography: `${SPECTRUM}/typography.json`,
    } },

  // parse-css (CSS custom properties resolvidas, sem npm install)
  { slug: "primer", name: "GitHub Primer", license: "MIT", method: "parse-css",
    files: { light: `${PRIMER}/functional/themes/light.css`, dark: `${PRIMER}/functional/themes/dark.css` } },
  { slug: "canvas", name: "Workday Canvas", license: "CC-BY-ND-4.0", method: "parse-css",
    files: {
      base: `${WORKDAY}/base/_variables.css`, system: `${WORKDAY}/system/_variables.css`,
      brand: `${WORKDAY}/brand/_variables.css`, component: `${WORKDAY}/component/_variables.css`,
    } },
  { slug: "pajamas", name: "GitLab Pajamas", license: "MIT", method: "parse-css",
    files: { tokens: `${GITLAB}/tokens.css` } },

  // import-js sem React
  { slug: "radix", name: "Radix UI", license: "MIT", method: "import-js", fn: "radix" },
  { slug: "atlassian", name: "Atlassian Design System", license: "Apache-2.0", method: "import-js", fn: "atlassian" },
  { slug: "carbon", name: "IBM Carbon", license: "Apache-2.0", method: "import-js", fn: "carbon" },
  { slug: "fluent-2", name: "Fluent 2", license: "MIT", method: "import-js", fn: "fluent" },
  { slug: "polaris", name: "Shopify Polaris", license: "MIT", method: "import-js", fn: "polaris" },
  { slug: "paste", name: "Twilio Paste", license: "MIT", method: "import-js", fn: "paste" },
  { slug: "material-3", name: "Material Design 3", license: "Apache-2.0", method: "import-js", fn: "material" },

  // import-js com peer React (podem dar skip sem react/react-dom instalados)
  { slug: "mui", name: "Material UI (MUI)", license: "MIT", method: "import-js", fn: "mui" },
  { slug: "antd", name: "Ant Design", license: "MIT", method: "import-js", fn: "antd" },
  { slug: "mantine", name: "Mantine", license: "MIT", method: "import-js", fn: "mantine" },
  { slug: "chakra", name: "Chakra UI", license: "MIT", method: "import-js", fn: "chakra" },
  { slug: "base", name: "Uber Base", license: "MIT", method: "import-js", fn: "base" },
];

async function fetchJson(url) {
  const r = await fetch(url, { headers: { "User-Agent": "get-design-data-snapshot/0.1" } });
  if (!r.ok) throw new Error(`HTTP ${r.status} em ${url}`);
  return r.json();
}

async function runFetchJson(src) {
  const merged = {};
  const errs = [];
  for (const [group, url] of Object.entries(src.files)) {
    try {
      merged[group] = await fetchJson(url);
    } catch (e) {
      errs.push(e.message);
    }
  }
  if (!Object.keys(merged).length) throw new Error(`nenhum arquivo baixado (${errs.join("; ")})`);
  return { pkg: null, format: "json", tokens: merged, raw: merged, notes: errs.length ? `parcial: ${errs.join("; ")}` : undefined };
}

async function runImportJs(src) {
  const fn = EXTRACTORS[src.fn];
  if (!fn) throw new Error(`extrator '${src.fn}' não encontrado`);
  return fn();
}

async function fetchText(url) {
  const r = await fetch(url, { headers: { "User-Agent": "get-design-data-snapshot/0.1" } });
  if (!r.ok) throw new Error(`HTTP ${r.status} em ${url}`);
  return r.text();
}

function parseCssVars(text) {
  const out = {};
  const re = /--([a-zA-Z0-9-]+)\s*:\s*([^;]+);/g;
  let m;
  while ((m = re.exec(text))) out[m[1]] = m[2].trim();
  return out;
}

async function runParseCss(src) {
  const merged = {};
  const errs = [];
  for (const [group, url] of Object.entries(src.files)) {
    try {
      const vars = parseCssVars(await fetchText(url));
      if (Object.keys(vars).length) merged[group] = vars;
    } catch (e) {
      errs.push(e.message);
    }
  }
  if (!Object.keys(merged).length) throw new Error(`nenhuma var CSS (${errs.join("; ")})`);
  return { pkg: null, format: "css", tokens: merged, raw: merged, notes: errs.length ? `parcial: ${errs.join("; ")}` : undefined };
}

async function processOne(src) {
  let raw;
  if (src.method === "fetch-json") raw = await runFetchJson(src);
  else if (src.method === "parse-css") raw = await runParseCss(src);
  else if (src.method === "import-js") raw = await runImportJs(src);
  else throw new Error(`método desconhecido: ${src.method}`);

  const tokens = normalizeTree(raw.tokens) || {};
  const doc = buildDoc({
    source: src.slug, name: src.name, license: src.license,
    pkg: raw.pkg, format: raw.format, tokens, raw: raw.raw, notes: raw.notes,
  });
  doc.extractedAt = new Date().toISOString();
  const count = countLeaves(tokens);
  await mkdir(OUT_DIR, { recursive: true });
  await writeFile(resolve(OUT_DIR, `${src.slug}.json`), JSON.stringify(doc, null, 2), "utf8");
  return count;
}

async function main() {
  const filter = process.argv.slice(2);
  const selected = filter.length ? SOURCES.filter((s) => filter.includes(s.slug)) : SOURCES;
  console.log(`snapshot: ${selected.length} fonte(s) -> ${OUT_DIR}\n`);
  let ok = 0, skip = 0;
  for (const src of selected) {
    try {
      const n = await processOne(src);
      console.log(`  OK    ${src.slug.padEnd(14)} ${n} tokens`);
      ok += 1;
    } catch (e) {
      console.log(`  SKIP  ${src.slug.padEnd(14)} ${e.message.split("\n")[0].slice(0, 100)}`);
      skip += 1;
    }
  }
  console.log(`\nresumo: ${ok} ok, ${skip} skip. Schema: ${SCHEMA_ID}`);
}

main().catch((e) => { console.error(e); process.exit(1); });
