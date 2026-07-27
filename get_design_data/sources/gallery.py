"""Coletor de galerias: http-static (com paginação), API (One Page Love), headless."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urljoin, urlparse

from ..context import Context
from ..manifest import (
    STATUS_ERROR, STATUS_OK, STATUS_PARTIAL, STATUS_SKIPPED, SourceResult,
)
from ..registry import Gallery
from . import extract
from . import headless


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def _page_urls(g: Gallery, max_pages: int) -> List[str]:
    if g.pagination == "single":
        return [g.list_url]
    if g.pagination == "query:page":
        return [g.list_url if n == 1 else f"{g.list_url}?page={n}" for n in range(1, max_pages + 1)]
    if g.pagination.startswith("path:"):
        template = g.pagination[len("path:"):]
        urls = [g.list_url]
        for n in range(2, max_pages + 1):
            urls.append(urljoin(g.homepage, template.format(n=n)))
        return urls
    return [g.list_url]


def _dedupe(entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    out = []
    for e in entries:
        key = e.get("thumbnail") or e.get("url")
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(e)
    return out


def _download_thumbs(entries: List[Dict[str, Any]], out: Path, ctx: Context, delay: float) -> int:
    thumbs_dir = out / "thumbnails"
    got = 0
    for i, e in enumerate(entries[: ctx.max_thumbnails]):
        url = e.get("thumbnail")
        if not url:
            continue
        ext = Path(urlparse(url).path).suffix.lower() or ".jpg"
        if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif"):
            ext = ".jpg"
        fname = f"{i:03d}-{hashlib.sha1(url.encode()).hexdigest()[:10]}{ext}"
        try:
            ctx.http.download(url, thumbs_dir / fname, delay=delay)
            e["thumbnailLocal"] = f"thumbnails/{fname}"
            got += 1
        except Exception:
            continue
    return got


def _collect_static(g: Gallery, ctx: Context, res: SourceResult) -> List[Dict[str, Any]]:
    max_pages = ctx.max_pages_override or g.max_pages
    entries: List[Dict[str, Any]] = []
    for url in _page_urls(g, max_pages):
        try:
            html = ctx.http.get(url, delay=g.crawl_delay)
            entries.extend(extract.gallery_entries(html, base_url=url))
        except Exception as exc:
            res.warnings.append(f"página {url}: {exc}")
    return entries


def _collect_api_onepagelove(g: Gallery, ctx: Context, res: SourceResult) -> List[Dict[str, Any]]:
    if ctx.onepagelove_key:
        try:
            data = ctx.http.get(
                f"{g.list_url}/v1/websites?limit=60",
                expect="json",
            )
            items = data.get("data") if isinstance(data, dict) else data
            out = []
            for it in items or []:
                out.append({
                    "name": it.get("title") or it.get("name"),
                    "url": it.get("url") or it.get("link"),
                    "thumbnail": it.get("screenshot") or it.get("thumbnail"),
                    "tags": it.get("tags"),
                })
            if out:
                return out
            res.warnings.append("API retornou vazio; caindo para fallback SSR")
        except Exception as exc:
            res.warnings.append(f"API falhou ({exc}); caindo para fallback SSR")
    else:
        res.warnings.append("sem API key (beta privado) -> usando fallback SSR")
    # Fallback SSR
    try:
        html = ctx.http.get(g.fallback_url or g.homepage, delay=g.crawl_delay)
        return extract.gallery_entries(html, base_url=g.fallback_url or g.homepage)
    except Exception as exc:
        res.warnings.append(f"fallback SSR falhou: {exc}")
        return []


def _collect_headless(g: Gallery, ctx: Context, res: SourceResult) -> List[Dict[str, Any]]:
    if not ctx.use_headless:
        res.warnings.append("headless desativado (--no-headless); galeria pulada")
        return []
    try:
        html = headless.render_scrolled(g.list_url)
        return extract.gallery_entries(html, base_url=g.list_url)
    except headless.HeadlessUnavailable as exc:
        res.warnings.append(f"headless indisponível: {exc}")
        return []
    except Exception as exc:
        res.warnings.append(f"render headless falhou: {exc}")
        return []


def collect(g: Gallery, ctx: Context) -> SourceResult:
    res = SourceResult(
        slug=g.slug, kind="gallery", name=g.name, redistribute=g.redistribute,
    )
    if ctx.dry_run:
        res.status = STATUS_SKIPPED
        res.warnings.append(f"[dry-run] método={g.method}, paginação={g.pagination}, delay={g.crawl_delay}s")
        return res

    out = ctx.gallery_dir(g.slug)
    out.mkdir(parents=True, exist_ok=True)
    _write_json(out / "meta.json", {
        "slug": g.slug, "name": g.name, "homepage": g.homepage, "method": g.method,
        "redistribute": g.redistribute, "notes": g.notes, "collectedAt": _now(),
    })

    if g.method == "http-static":
        entries = _collect_static(g, ctx, res)
    elif g.method == "api":
        entries = _collect_api_onepagelove(g, ctx, res)
    elif g.method == "headless":
        entries = _collect_headless(g, ctx, res)
    else:
        entries = []
        res.warnings.append(f"método desconhecido: {g.method}")

    entries = _dedupe(entries)
    if entries:
        got = _download_thumbs(entries, out, ctx, g.crawl_delay)
        res.counts["entries"] = len(entries)
        res.counts["thumbnails"] = got
        _write_json(out / "entries.json", entries)

    produced = res.counts.get("entries", 0)
    if produced == 0:
        res.status = STATUS_ERROR
        if not res.error:
            res.error = "nenhuma entrada coletada"
    elif res.warnings:
        res.status = STATUS_PARTIAL
    else:
        res.status = STATUS_OK
    return res
