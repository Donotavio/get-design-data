// Extratores que importam a biblioteca npm e serializam o tema para JSON.
// Cada função retorna { pkg, format, tokens, raw?, notes? } com `tokens` ainda
// "cru" (será passado por normalizeTree no runner). Todas são chamadas dentro de
// try/catch pelo runner: falha de import vira status 'skip' com o motivo.

// Remove funções/valores não-serializáveis (deep clone via JSON).
function plain(x) {
  return JSON.parse(JSON.stringify(x, (_k, v) => (typeof v === "function" ? undefined : v)));
}

async function pkgVersion(name) {
  try {
    const { createRequire } = await import("node:module");
    const require = createRequire(import.meta.url);
    return require(`${name}/package.json`).version;
  } catch {
    return null;
  }
}

// --- Sem React (import limpo em Node) --------------------------------------

export async function radix() {
  const c = await import("@radix-ui/colors");
  const out = {};
  for (const [k, v] of Object.entries(c)) {
    if (k === "default") continue;
    if (v && typeof v === "object") out[k] = v;
  }
  return { pkg: `@radix-ui/colors@${await pkgVersion("@radix-ui/colors")}`, format: "js", tokens: out };
}

export async function carbon() {
  const t = await import("@carbon/themes");
  const out = {};
  for (const name of ["white", "g10", "g90", "g100"]) {
    if (t[name]) out[name] = t[name];
  }
  return { pkg: `@carbon/themes@${await pkgVersion("@carbon/themes")}`, format: "js", tokens: out };
}

export async function fluent() {
  const mod = await import("@fluentui/tokens");
  const f = mod.default || mod; // pacote CJS -> exports em .default
  const theme = f.webLightTheme || f.teamsLightTheme || f.webDarkTheme;
  return { pkg: `@fluentui/tokens@${await pkgVersion("@fluentui/tokens")}`, format: "js", tokens: plain(theme || {}) };
}

export async function polaris() {
  const m = await import("@shopify/polaris-tokens");
  const theme = m.themes?.light || m.themeDefault || m.metaThemeDefault || {};
  return { pkg: `@shopify/polaris-tokens@${await pkgVersion("@shopify/polaris-tokens")}`, format: "js", tokens: plain(theme) };
}

export async function paste() {
  // @twilio-paste/design-tokens expõe os tokens genéricos como JSON.
  const mod = await import("@twilio-paste/design-tokens/dist/tokens.common.js").catch(() => null);
  const tokens = mod?.default || mod;
  return { pkg: `@twilio-paste/design-tokens@${await pkgVersion("@twilio-paste/design-tokens")}`, format: "js", tokens: plain(tokens || {}) };
}

export async function material() {
  const mcu = await import("@material/material-color-utilities");
  const { argbFromHex, hexFromArgb, themeFromSourceColor } = mcu;
  const SEED = "#6750A4"; // roxo padrão do M3
  const theme = themeFromSourceColor(argbFromHex(SEED));
  const tones = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 99, 100];
  const out = { palettes: {}, schemes: {} };
  for (const [name, pal] of Object.entries(theme.palettes || {})) {
    const t = {};
    for (const tone of tones) t[String(tone)] = hexFromArgb(pal.tone(tone));
    out.palettes[name] = t;
  }
  for (const [name, scheme] of Object.entries(theme.schemes || {})) {
    const props = typeof scheme.toJSON === "function" ? scheme.toJSON() : scheme.props || scheme;
    const roles = {};
    for (const [rk, rv] of Object.entries(props)) roles[rk] = typeof rv === "number" ? hexFromArgb(rv) : rv;
    out.schemes[name] = roles;
  }
  return {
    pkg: `@material/material-color-utilities@${await pkgVersion("@material/material-color-utilities")}`,
    format: "algorithmic", tokens: out, notes: `Gerado algoritmicamente da seed ${SEED}.`,
  };
}

// --- Precisam do React como peer (podem falhar sem react instalado) --------

export async function mui() {
  // @mui/material é CJS; import ESM de subpasta falha -> usar require.
  const { createRequire } = await import("node:module");
  const require = createRequire(import.meta.url);
  const { createTheme } = require("@mui/material/styles");
  const t = createTheme();
  const out = {
    palette: t.palette,
    typography: t.typography,
    shape: t.shape,
    shadows: t.shadows,
    spacing: { base: t.spacing(1) },
    zIndex: t.zIndex,
  };
  return { pkg: `@mui/material@${await pkgVersion("@mui/material")}`, format: "js", tokens: plain(out) };
}

export async function antd() {
  const antd = await import("antd");
  const theme = antd.theme || antd.default?.theme;
  const tok = theme.getDesignToken();
  return { pkg: `antd@${await pkgVersion("antd")}`, format: "js", tokens: plain(tok) };
}

export async function mantine() {
  const core = await import("@mantine/core");
  const th = core.DEFAULT_THEME;
  const { colors, spacing, radius, fontSizes, lineHeights, shadows, fontFamily } = th;
  return {
    pkg: `@mantine/core@${await pkgVersion("@mantine/core")}`, format: "js",
    tokens: plain({ colors, spacing, radius, fontSizes, lineHeights, shadows, fontFamily }),
  };
}

export async function chakra() {
  const ck = await import("@chakra-ui/react");
  const cfg = ck.defaultConfig || ck.defaultSystem?._config;
  const tokens = cfg?.theme?.tokens || {};
  const semantic = cfg?.theme?.semanticTokens || {};
  return { pkg: `@chakra-ui/react@${await pkgVersion("@chakra-ui/react")}`, format: "js", tokens: plain({ tokens, semanticTokens: semantic }) };
}

export async function base() {
  const b = await import("baseui");
  const theme = b.LightTheme || {};
  const { colors, typography, sizing, borders, lighting } = theme;
  return { pkg: `baseui@${await pkgVersion("baseui")}`, format: "js", tokens: plain({ colors, typography, sizing, borders, lighting }) };
}

export async function atlassian() {
  const { createRequire } = await import("node:module");
  const require = createRequire(import.meta.url);
  // @atlaskit/tokens distribui os valores como módulos JS (não JSON). Os valores
  // padrão (tema claro) ficam em token-default-values; tentamos alguns caminhos.
  const candidates = [
    "@atlaskit/tokens/token-default-values",
    "@atlaskit/tokens/dist/cjs/artifacts/token-default-values.js",
    "@atlaskit/tokens/dist/cjs/entry-points/token-default-values.js",
  ];
  let mod = null, used = null;
  for (const c of candidates) {
    try { mod = require(c); used = c; break; } catch { /* tenta o próximo */ }
  }
  if (!mod) throw new Error("token-default-values não importável de @atlaskit/tokens");
  const vals = mod.default || mod;
  return {
    pkg: `@atlaskit/tokens@${await pkgVersion("@atlaskit/tokens")}`,
    format: "js", tokens: vals, notes: `valores padrão via ${used}`,
  };
}

export const EXTRACTORS = {
  radix, carbon, fluent, polaris, paste, material,
  mui, antd, mantine, chakra, base, atlassian,
};
