// Normalização para o schema gdd-tokens/1 (DTCG-like). Compartilhado pelos
// extratores. Um "leaf" vira {$type, $value}; a árvore preserva a hierarquia.

export const SCHEMA_ID = "gdd-tokens/1";

const COLOR_RE = /^(#|rgb|hsl|oklch|lab|color\()/i;
const DIM_RE = /^-?\d*\.?\d+(px|rem|em|%|vh|vw|pt)$/i;

export function guessType(value, hintType) {
  if (hintType && typeof hintType === "string") return hintType;
  if (typeof value === "number") return "number";
  if (typeof value === "boolean") return "boolean";
  if (typeof value === "string") {
    if (COLOR_RE.test(value.trim())) return "color";
    if (DIM_RE.test(value.trim())) return "dimension";
    if (/^\d+ms$|^\d+s$/.test(value.trim())) return "duration";
    return "string";
  }
  return "other";
}

export function wrapLeaf(value, hintType) {
  return { $type: guessType(value, hintType), $value: value };
}

function isPlainObject(x) {
  return x !== null && typeof x === "object" && !Array.isArray(x);
}

// Detecta se `node` é uma folha de token e retorna o leaf normalizado, ou undefined.
function leafOf(node) {
  const t = typeof node;
  if (t === "string" || t === "number" || t === "boolean") return wrapLeaf(node);
  if (isPlainObject(node)) {
    if ("$value" in node && typeof node.$value !== "object") return wrapLeaf(node.$value, node.$type);
    if ("value" in node && (typeof node.value !== "object" || node.value === null)) {
      return wrapLeaf(node.value, node.type || node.$type);
    }
  }
  return undefined;
}

// Converte qualquer JSON numa árvore de folhas DTCG (ignora ramos sem valor).
export function normalizeTree(obj) {
  const leaf = leafOf(obj);
  if (leaf !== undefined) return leaf;
  if (Array.isArray(obj)) {
    const out = {};
    obj.forEach((v, i) => {
      const n = normalizeTree(v);
      if (n !== undefined) out[String(i)] = n;
    });
    return Object.keys(out).length ? out : undefined;
  }
  if (isPlainObject(obj)) {
    const out = {};
    for (const [k, v] of Object.entries(obj)) {
      // pula chaves de metadado comuns
      if (["uuid", "$schema", "filePath", "isSource", "$extensions", "key", "private"].includes(k)) continue;
      const n = normalizeTree(v);
      if (n !== undefined) out[k] = n;
    }
    return Object.keys(out).length ? out : undefined;
  }
  return undefined;
}

export function countLeaves(tree) {
  let n = 0;
  const walk = (node) => {
    if (isPlainObject(node)) {
      if ("$value" in node) { n += 1; return; }
      for (const v of Object.values(node)) walk(v);
    }
  };
  walk(tree);
  return n;
}

export function buildDoc({ source, name, license, pkg, format, tokens, raw, notes }) {
  const doc = {
    $schema: SCHEMA_ID,
    source,
    name: name || source,
    license: license || null,
    package: pkg || null,
    format: format || "json",
    // extractedAt é preenchido pelo runner (para manter buildDoc puro).
    tokens: tokens || {},
  };
  if (raw !== undefined) doc.raw = raw;
  if (notes) doc.notes = notes;
  return doc;
}
