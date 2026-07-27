"""Schema normalizado de design tokens (DTCG-like) e utilidades.

Tanto o pipeline Node (`tools/snapshot/normalize.mjs`) quanto o runtime Python
produzem/validam este formato. Um arquivo de tokens normalizado tem a forma:

    {
      "$schema": "gdd-tokens/1",
      "source": "carbon",
      "name": "IBM Carbon",
      "license": "Apache-2.0",
      "package": "@carbon/themes@11.77.0",
      "format": "js",              # json | js | ts | css | algorithmic
      "extractedAt": "2026-07-27T12:00:00Z",
      "tokens": { "color": { "background": {"$type":"color","$value":"#fff"} } },
      "notes": "..."
    }

Folhas de token seguem o DTCG (`$type`/`$value`); por tolerância a diferentes
extratores, também aceitamos `type`/`value` sem o cifrão.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

SCHEMA_ID = "gdd-tokens/1"

# JSON Schema (draft 2020-12) para validação do documento de tokens.
TOKENS_JSON_SCHEMA: Dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["$schema", "source", "tokens"],
    "properties": {
        "$schema": {"const": SCHEMA_ID},
        "source": {"type": "string", "minLength": 1},
        "name": {"type": "string"},
        "license": {"type": "string"},
        "package": {"type": ["string", "null"]},
        "format": {"enum": ["json", "js", "ts", "css", "algorithmic", "mixed"]},
        "extractedAt": {"type": "string"},
        "notes": {"type": "string"},
        "tokens": {"type": "object"},
    },
    "additionalProperties": True,
}

_VALUE_KEYS = ("$value", "value")
_TYPE_KEYS = ("$type", "type")


def _leaf_value(node: Dict[str, Any]):
    for k in _VALUE_KEYS:
        if k in node:
            return node[k]
    return None


def _leaf_type(node: Dict[str, Any]) -> Optional[str]:
    for k in _TYPE_KEYS:
        if k in node and isinstance(node[k], str):
            return node[k]
    return None


def _is_leaf(node: Any) -> bool:
    return isinstance(node, dict) and any(k in node for k in _VALUE_KEYS)


def flatten(tokens: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Achata a árvore de tokens numa lista de {path, type, value}."""
    out: List[Dict[str, Any]] = []

    def walk(node: Any, prefix: str) -> None:
        if _is_leaf(node):
            out.append({
                "path": prefix,
                "type": _leaf_type(node),
                "value": _leaf_value(node),
            })
            return
        if isinstance(node, dict):
            for key, child in node.items():
                if key in _VALUE_KEYS or key in _TYPE_KEYS:
                    continue
                child_prefix = f"{prefix}.{key}" if prefix else str(key)
                walk(child, child_prefix)

    walk(tokens, "")
    return out


def summarize(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Contagens úteis para o manifest/viewer."""
    flat = flatten(doc.get("tokens", {}))
    by_type: Dict[str, int] = {}
    for t in flat:
        key = t.get("type") or "unknown"
        by_type[key] = by_type.get(key, 0) + 1
    return {"total": len(flat), "byType": by_type}


def validate(doc: Dict[str, Any]) -> List[str]:
    """Valida `doc` contra o schema. Retorna lista de erros (vazia = ok).

    `jsonschema` é opcional: se não estiver instalado, faz uma checagem mínima.
    """
    try:
        import jsonschema  # type: ignore
    except Exception:
        errs = []
        if doc.get("$schema") != SCHEMA_ID:
            errs.append(f"$schema deve ser {SCHEMA_ID!r}")
        if not doc.get("source"):
            errs.append("campo 'source' ausente")
        if not isinstance(doc.get("tokens"), dict):
            errs.append("campo 'tokens' ausente ou não-objeto")
        return errs

    validator = jsonschema.Draft202012Validator(TOKENS_JSON_SCHEMA)
    return [f"{'/'.join(str(p) for p in e.path)}: {e.message}" for e in validator.iter_errors(doc)]
