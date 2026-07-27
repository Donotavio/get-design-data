"""Coletor de design systems: tokens (snapshot) + guidelines + componentes."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from ..context import Context
from ..manifest import (
    STATUS_ERROR, STATUS_OK, STATUS_PARTIAL, STATUS_SKIPPED, SourceResult,
)
from ..registry import COMP_HTML, COMP_NONE, COMP_REGISTRY, SPA, DesignSystem
from .. import normalize
from . import extract
from . import headless


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def _get_html(url: str, ds: DesignSystem, ctx: Context) -> str:
    """Busca HTML: httpx para SSR, headless para SPA."""
    if ds.docs_render == SPA:
        if not ctx.use_headless:
            raise headless.HeadlessUnavailable("docs em SPA e headless desativado (--no-headless)")
        return headless.render_html(url)
    return ctx.http.get(url)


def collect(ds: DesignSystem, ctx: Context) -> SourceResult:
    res = SourceResult(
        slug=ds.slug, kind="design-system", name=ds.name,
        license=ds.license, redistribute=ds.redistribute,
    )
    if ctx.dry_run:
        res.status = STATUS_SKIPPED
        res.warnings.append(
            f"[dry-run] tokens={'snapshot' if ds.has_tokens else 'n/a'}, "
            f"guidelines={len(ds.guidelines_urls)} url(s) via {'headless' if ds.docs_render == SPA else 'httpx'}, "
            f"components={ds.components_method}"
        )
        return res

    out = ctx.ds_dir(ds.slug)
    out.mkdir(parents=True, exist_ok=True)

    _write_json(out / "meta.json", {
        "slug": ds.slug, "name": ds.name, "homepage": ds.homepage,
        "license": ds.license, "redistribute": ds.redistribute,
        "docsRender": ds.docs_render, "notes": ds.notes, "collectedAt": _now(),
    })

    # 1) Tokens (do snapshot pré-extraído em build time) --------------------
    if ds.has_tokens:
        snap = ctx.snapshots_dir / "tokens" / f"{ds.slug}.json"
        if snap.exists():
            try:
                doc = json.loads(snap.read_text(encoding="utf-8"))
                errs = normalize.validate(doc)
                if errs:
                    res.warnings.append(f"tokens: schema inválido ({'; '.join(errs[:3])})")
                _write_json(out / "tokens.json", doc)
                if "raw" in doc:
                    _write_json(out / "tokens.raw.json", doc["raw"])
                res.counts["tokens"] = normalize.summarize(doc)["total"]
            except Exception as exc:
                res.warnings.append(f"tokens: falha ao ler snapshot ({exc})")
        else:
            res.warnings.append(
                f"tokens: snapshot ausente ({snap.name}). Rode o pipeline Node (tools/snapshot)."
            )

    # 2) Guidelines (texto) --------------------------------------------------
    guidelines: List[Dict[str, str]] = []
    for url in ds.guidelines_urls:
        try:
            html = _get_html(url, ds, ctx)
            guidelines.append({
                "title": extract.page_title(html) or ds.name,
                "url": url,
                "text": extract.page_text(html),
            })
        except headless.HeadlessUnavailable as exc:
            res.warnings.append(f"guidelines {url}: headless indisponível ({exc})")
        except Exception as exc:
            res.warnings.append(f"guidelines {url}: {exc}")
    if guidelines:
        _write_json(out / "guidelines.json", guidelines)
        res.counts["guidelines"] = len(guidelines)

    # 3) Inventário de componentes ------------------------------------------
    if ds.components_method != COMP_NONE and ds.components_url:
        try:
            if ds.components_method == COMP_REGISTRY:
                data = ctx.http.get(ds.components_url, expect="json")
                comps = extract.registry_components(data)
            else:  # COMP_HTML
                html = _get_html(ds.components_url, ds, ctx)
                comps = extract.component_names(html, base_url=ds.components_url)
            if comps:
                _write_json(out / "components.json", comps)
                res.counts["components"] = len(comps)
            else:
                res.warnings.append("components: nenhum item extraído (heurística)")
        except headless.HeadlessUnavailable as exc:
            res.warnings.append(f"components: headless indisponível ({exc})")
        except Exception as exc:
            res.warnings.append(f"components: {exc}")

    # Status final -----------------------------------------------------------
    produced = sum(res.counts.values())
    if produced == 0:
        res.status = STATUS_ERROR
        if not res.error:
            res.error = "nenhum artefato coletado"
    elif res.warnings:
        res.status = STATUS_PARTIAL
    else:
        res.status = STATUS_OK
    return res
