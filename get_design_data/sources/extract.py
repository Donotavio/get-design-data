"""Utilitários de extração de HTML (guidelines em texto, componentes, galerias).

Usa BeautifulSoup (lxml). Import sob demanda para não quebrar o CLI sem deps.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse


def _soup(html: str):
    from bs4 import BeautifulSoup  # type: ignore

    try:
        return BeautifulSoup(html, "lxml")
    except Exception:
        return BeautifulSoup(html, "html.parser")


def page_title(html: str) -> str:
    soup = _soup(html)
    if soup.title and soup.title.string:
        return soup.title.string.strip()
    h1 = soup.find("h1")
    return h1.get_text(strip=True) if h1 else ""


def page_text(html: str, max_chars: int = 20000) -> str:
    """Texto principal da página, sem scripts/estilos/navegação."""
    soup = _soup(html)
    for tag in soup(["script", "style", "noscript", "svg", "nav", "header", "footer"]):
        tag.decompose()
    main = soup.find("main") or soup.find("article") or soup.body or soup
    text = main.get_text(separator="\n", strip=True)
    # colapsa linhas em branco repetidas
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text[:max_chars]


# --- Inventário de componentes (heurístico) --------------------------------

_COMPONENT_RE = re.compile(r"^[A-Z][A-Za-z0-9]+(?: [A-Z][A-Za-z0-9]+){0,3}$")
_HREF_MARKERS = ("component", "/web/", "/react", "/page/", "/primitives/")
# Segmentos de URL que são seção/framework, não o nome do componente.
_SKIP_SEG = {
    "components", "component", "web", "react", "vue", "angular", "core", "page",
    "usage", "code", "accessibility", "overview", "design", "guidelines", "spec",
    "specs", "examples", "example", "api", "props", "docs", "ios", "android", "css",
    "figma", "dev", "main", "index", "primitives", "utilities", "utility", "get-started",
    "getting-started", "content", "behavior", "tokens", "foundations", "patterns",
}
_NAME_SKIP = {
    "Get Started", "Getting Started", "Sign In", "Log In", "Learn More", "Read More",
    "Github", "GitHub", "Figma", "Overview", "Home", "Docs", "Documentation", "Blog",
    "Components", "Foundations", "Patterns", "Guidelines", "Design", "Resources",
    "Usage", "Code", "Accessibility", "Introduction", "Changelog", "Roadmap",
    "All Components", "Components Overview", "Component Status", "Component Index",
    "Development", "Migration Guides", "Feature Flags", "Accessibility Status",
    "Rails", "Product", "Linting", "Icon",
}


def _name_from_href(href: str) -> Optional[str]:
    """Deriva o nome do componente a partir do slug da URL.

    Ex.: `/components/web/react/core/accordion/usage` -> "Accordion";
         `/material-ui/react-button/` -> "Button".
    """
    path = urlparse(href).path.strip("/")
    if not path:
        return None
    segs = [s for s in path.split("/") if s and s.lower() not in _SKIP_SEG]
    if not segs:
        return None
    slug = re.sub(r"^(react|vue|web|ng|ios|android)[-_]", "", segs[-1], flags=re.I)
    slug = slug.replace("_", "-")
    if not re.match(r"^[a-z0-9][a-z0-9-]{1,39}$", slug, re.I):
        return None
    name = " ".join(w.capitalize() for w in slug.split("-") if w)
    return name or None


def component_names(html: str, base_url: str = "") -> List[Dict[str, str]]:
    """Coleta nomes de componentes a partir de links de rota de componente.

    Para cada `<a>` cujo href aponta para uma página de componente, prefere o
    texto do link quando limpo (ex.: MUI/Ant) e cai no slug da URL quando o texto
    é ruidoso (ex.: Fluent, cujo link concatena preview+nome+descrição). Não
    pretende ser exaustivo — é um inventário aproximado por design system.
    """
    soup = _soup(html)
    seen: Dict[str, Dict[str, str]] = {}
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if not any(m in href.lower() for m in _HREF_MARKERS):
            continue
        text = a.get_text(strip=True)
        if text and len(text) <= 40 and text not in _NAME_SKIP and _COMPONENT_RE.match(text):
            name = text
        else:
            name = _name_from_href(href)
        if not name or name in _NAME_SKIP:
            continue
        url = urljoin(base_url, href) if base_url else href
        seen.setdefault(name, {"name": name, "url": url})

    # fallback: headings h2/h3 em Title Case
    if len(seen) < 5:
        for h in soup.find_all(["h2", "h3"]):
            name = h.get_text(strip=True)
            if name and _COMPONENT_RE.match(name) and name not in _NAME_SKIP and len(name) <= 40:
                seen.setdefault(name, {"name": name, "url": base_url})
    return list(seen.values())


def registry_components(registry: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Parseia um registry shadcn (`registry:*` / lista de itens)."""
    items = registry.get("items") if isinstance(registry, dict) else None
    if items is None and isinstance(registry, list):
        items = registry
    out: List[Dict[str, Any]] = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        out.append({
            "name": it.get("name") or it.get("title"),
            "type": it.get("type"),
            "files": [f.get("path") for f in it.get("files", []) if isinstance(f, dict)],
            "dependencies": it.get("dependencies", []),
        })
    return out


# --- Galerias (grade de imagens) -------------------------------------------

# Fragmentos de URL que indicam imagem de navegação/asset (não é um projeto).
_NON_CONTENT_IMG = (
    "logo", "icon", "avatar", "sprite", "placeholder", "spacer", "blank",
    "/categories/", "/category/", "/flags/", "/icons/", "og-image", "/emoji", "/badge",
)


def _entry_name(img, anchor, link: Optional[str], base_host: str) -> Optional[str]:
    """Cadeia de fallback para o nome da entrada."""
    name = (
        (img.get("alt") or "").strip()
        or (img.get("title") or "").strip()
        or ((anchor.get("title") or "").strip() if anchor else "")
    )
    if not name and anchor:
        name = anchor.get_text(strip=True)[:80]
    if not name and link:
        # Ex.: Brutalist -> o link é o próprio site externo; usa o hostname.
        host = urlparse(link).netloc.replace("www.", "")
        if host and host != base_host:
            name = host
    return name or None


def gallery_entries(html: str, base_url: str, limit: int = 60) -> List[Dict[str, Optional[str]]]:
    """Extrai entradas de uma galeria em grade: {name, url, thumbnail}.

    Estratégia genérica robusta: para cada <img> de conteúdo (descartando
    navegação/ícones/categorias), encontra o <a> ancestral (link do projeto ou
    da página de detalhe) e monta o nome via cadeia de fallback (alt/title/texto/
    hostname externo). Dedupe por link (ou thumbnail).
    """
    soup = _soup(html)
    base_host = urlparse(base_url).netloc.replace("www.", "")
    out: List[Dict[str, Optional[str]]] = []
    seen = set()

    for img in soup.find_all("img"):
        thumb = (
            img.get("src") or img.get("data-src")
            or img.get("data-lazy-src") or img.get("data-original")
        )
        srcset = img.get("srcset") or img.get("data-srcset")
        if not thumb and srcset:
            thumb = srcset.split(",")[0].strip().split(" ")[0]
        if not thumb or thumb.startswith("data:"):
            continue
        low = thumb.lower()
        if low.endswith(".svg") or any(x in low for x in _NON_CONTENT_IMG):
            continue

        thumb_abs = urljoin(base_url, thumb)
        anchor = img.find_parent("a", href=True)
        link = urljoin(base_url, anchor["href"]) if anchor else None
        key = link or thumb_abs
        if key in seen:
            continue

        seen.add(key)
        out.append({
            "name": _entry_name(img, anchor, link, base_host),
            "url": link,
            "thumbnail": thumb_abs,
        })
        if len(out) >= limit:
            break
    return out


def same_host(url: str, host: str) -> bool:
    try:
        return urlparse(url).netloc.endswith(host)
    except Exception:
        return False
