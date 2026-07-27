"""Registro central das fontes de dados de design.

Este módulo é a *fonte de verdade* de runtime: descreve, para cada design system
e cada galeria, como o coletor deve buscar guidelines/componentes/listagens ao
vivo e onde carregar os tokens (do snapshot gerado em build time).

Os dados aqui foram validados adversarialmente contra as fontes oficiais
(npm registry, árvore do GitHub/GitLab, docs e robots.txt). Ver o plano em
`docs/PLANO.md` para o histórico das correções.

O pipeline Node (`tools/snapshot/`) mantém a sua própria tabela de pacotes porque
a extração de tokens exige lógica JS específica por biblioteca; os *slugs* devem
ser mantidos em sincronia com os `DesignSystem.slug` abaixo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# Render das docs: 'ssr' => HTML já vem no fetch simples; 'spa' => exige headless.
SSR = "ssr"
SPA = "spa"

# Método de inventário de componentes.
COMP_HTML = "html"            # raspar a página de componentes (SSR)
COMP_REGISTRY = "registry-json"  # consumir um registry JSON (AI Elements)
COMP_NONE = "none"


@dataclass(frozen=True)
class DesignSystem:
    slug: str
    name: str
    homepage: str
    license: str
    docs_render: str = SSR
    has_tokens: bool = True
    # `redistribute=False` sinaliza conteúdo cuja *redistribuição* é restrita
    # (Apple = copyright; Workday Canvas = CC-BY-ND / NoDerivatives).
    redistribute: bool = True
    guidelines_urls: Tuple[str, ...] = ()
    components_url: Optional[str] = None
    components_method: str = COMP_HTML
    notes: str = ""

    @property
    def kind(self) -> str:
        return "design-system"


@dataclass(frozen=True)
class Gallery:
    slug: str
    name: str
    homepage: str
    method: str  # 'http-static' | 'headless' | 'api'
    list_url: str
    # 'single' | 'query:page' | 'path:/websites/page/{n}' | 'api' | 'sitemap'
    pagination: str = "single"
    max_pages: int = 1
    crawl_delay: float = 1.5
    redistribute: bool = True
    fallback_url: Optional[str] = None
    notes: str = ""

    @property
    def kind(self) -> str:
        return "gallery"


DESIGN_SYSTEMS: List[DesignSystem] = [
    DesignSystem(
        slug="material-3", name="Material Design 3", homepage="https://m3.material.io",
        license="Apache-2.0", docs_render=SPA,
        guidelines_urls=("https://m3.material.io/foundations",),
        components_url="https://m3.material.io/components",
        notes="Tokens gerados algoritmicamente (color-utilities). Docs em SPA (Angular) -> headless.",
    ),
    DesignSystem(
        slug="fluent-2", name="Fluent 2", homepage="https://fluent2.microsoft.design",
        license="MIT", docs_render=SSR,
        guidelines_urls=("https://fluent2.microsoft.design/",),
        components_url="https://fluent2.microsoft.design/components/web/react",
        notes="SSR (verificado). Tokens em @fluentui/tokens (alpha) e @fluentui/semantic-tokens (nightly).",
    ),
    DesignSystem(
        slug="apple-hig", name="Apple Human Interface Guidelines",
        homepage="https://developer.apple.com/design/human-interface-guidelines",
        license="Proprietary", docs_render=SPA, has_tokens=False, redistribute=False,
        guidelines_urls=("https://developer.apple.com/design/human-interface-guidelines/foundations",),
        components_url="https://developer.apple.com/design/human-interface-guidelines/components",
        notes="Sem tokens oficiais. Conteúdo proprietário -> só metadados/links; não redistribuir.",
    ),
    DesignSystem(
        slug="carbon", name="IBM Carbon", homepage="https://carbondesignsystem.com",
        license="Apache-2.0", docs_render=SSR,
        guidelines_urls=("https://carbondesignsystem.com/all-about-carbon/what-is-carbon/",),
        components_url="https://carbondesignsystem.com/components/overview/components/",
        notes="Tokens como Sass+JS (sem JSON no pacote) -> import-js no snapshot.",
    ),
    DesignSystem(
        slug="atlassian", name="Atlassian Design System", homepage="https://atlassian.design",
        license="Apache-2.0", docs_render=SSR,
        guidelines_urls=("https://atlassian.design/foundations",),
        components_url="https://atlassian.design/components",
        notes="@atlaskit/tokens entrega módulos JS -> import-js. Docs SSR* (a confirmar).",
    ),
    DesignSystem(
        slug="slds", name="Salesforce Lightning (SLDS 2)",
        homepage="https://www.lightningdesignsystem.com", license="BSD-3-Clause", docs_render=SSR,
        guidelines_urls=("https://www.lightningdesignsystem.com/guidelines/overview/",),
        components_url="https://www.lightningdesignsystem.com/components/overview/",
        notes="Tokens JSON de fato em design-tokens/dist/*.json -> fetch-json.",
    ),
    DesignSystem(
        slug="spectrum", name="Adobe Spectrum", homepage="https://spectrum.adobe.com",
        license="Apache-2.0", docs_render=SPA,
        guidelines_urls=("https://spectrum.adobe.com/page/design-principles/",),
        components_url="https://spectrum.adobe.com/page/components/",
        notes="Tokens JSON em adobe/spectrum-design-data -> fetch-json. Docs SPA -> headless.",
    ),
    DesignSystem(
        slug="pajamas", name="GitLab Pajamas", homepage="https://design.gitlab.com",
        license="MIT", docs_render=SSR,
        guidelines_urls=("https://design.gitlab.com/product-foundations/design-principles/",),
        components_url="https://design.gitlab.com/components/overview",
        notes="Tokens como CSS custom properties (@gitlab/ui) -> parse-css. Repo gitlab-ui arquivado.",
    ),
    DesignSystem(
        slug="canvas", name="Workday Canvas", homepage="https://canvas.workday.com",
        license="CC-BY-ND-4.0", docs_render=SSR, redistribute=False,
        guidelines_urls=("https://canvas.workday.com/get-started/for-designers",),
        components_url="https://canvas.workday.com/components/overview",
        notes="LICENCA CC-BY-ND (NoDerivatives): guardar raw + atribuicao; nao redistribuir derivado.",
    ),
    DesignSystem(
        slug="paste", name="Twilio Paste", homepage="https://paste.twilio.design",
        license="MIT", docs_render=SSR,
        guidelines_urls=("https://paste.twilio.design/foundations",),
        components_url="https://paste.twilio.design/components",
        notes="@twilio-paste/design-tokens (MIT). Site de docs encerra 31/jul/2026 -> migra p/ GitHub.",
    ),
    DesignSystem(
        slug="polaris", name="Shopify Polaris", homepage="https://polaris.shopify.com",
        license="MIT", docs_render=SSR,
        guidelines_urls=("https://polaris.shopify.com/foundations",),
        components_url="https://polaris.shopify.com/components",
        notes="Tokens JS/CSS/SCSS (sem JSON) -> import-js. /components faz 301 p/ polaris-react.",
    ),
    DesignSystem(
        slug="primer", name="GitHub Primer", homepage="https://primer.style",
        license="MIT", docs_render=SSR,
        guidelines_urls=("https://primer.style/foundations",),
        components_url="https://primer.style/components",
        notes="JSON em @primer/primitives dist/figma|dist/fallbacks + DTCG src/tokens -> fetch-json.",
    ),
    DesignSystem(
        slug="gestalt", name="Pinterest Gestalt", homepage="https://gestalt.pinterest.systems",
        license="Apache-2.0", docs_render=SSR,
        guidelines_urls=("https://gestalt.pinterest.systems/foundations/overview/principles",),
        components_url="https://gestalt.pinterest.systems/web/overview",
        notes="SSR (verificado). gestalt-design-tokens via Style Dictionary -> fetch-json.",
    ),
    DesignSystem(
        slug="radix", name="Radix UI", homepage="https://www.radix-ui.com",
        license="MIT", docs_render=SSR,
        guidelines_urls=("https://www.radix-ui.com/themes/docs/overview/getting-started",),
        components_url="https://www.radix-ui.com/themes/docs/components/",
        notes="@radix-ui/colors (JS/CSS) + themes tokens em packages/radix-ui-themes/src/styles/tokens (CSS).",
    ),
    DesignSystem(
        slug="base", name="Uber Base", homepage="https://base.uber.com",
        license="MIT", docs_render=SPA,
        guidelines_urls=("https://base.uber.com/6d2425e9f/p/295af7-getting-started",),
        components_url=None, components_method=COMP_NONE,
        notes="Tokens em baseui src/themes/light-theme/*.ts -> import-js. Site SPA -> headless.",
    ),
    DesignSystem(
        slug="chakra", name="Chakra UI", homepage="https://chakra-ui.com",
        license="MIT", docs_render=SSR,
        guidelines_urls=("https://chakra-ui.com/docs/get-started/overview",),
        components_url="https://chakra-ui.com/docs/components/concepts/overview",
        notes="v3: serializar defaultSystem de @chakra-ui/react -> import-js.",
    ),
    DesignSystem(
        slug="mantine", name="Mantine", homepage="https://mantine.dev",
        license="MIT", docs_render=SSR,
        guidelines_urls=("https://mantine.dev/getting-started/",),
        components_url="https://mantine.dev/core/package/",
        notes="DEFAULT_THEME de @mantine/core -> import-js.",
    ),
    DesignSystem(
        slug="mui", name="Material UI (MUI)", homepage="https://mui.com",
        license="MIT", docs_render=SSR,
        guidelines_urls=("https://mui.com/material-ui/getting-started/",),
        components_url="https://mui.com/material-ui/all-components/",
        notes="createTheme() de @mui/material -> import-js.",
    ),
    DesignSystem(
        slug="antd", name="Ant Design", homepage="https://ant.design",
        license="MIT", docs_render=SSR,
        guidelines_urls=("https://ant.design/docs/spec/introduce",),
        components_url="https://ant.design/components/overview/",
        notes="theme.getDesignToken() de antd -> import-js.",
    ),
    DesignSystem(
        slug="ai-elements", name="Vercel AI Elements", homepage="https://ai-sdk.dev",
        license="Apache-2.0", docs_render=SSR, has_tokens=False,
        guidelines_urls=("https://ai-sdk.dev/elements/overview",),
        components_url="https://elements.ai-sdk.dev/api/registry/all.json",
        components_method=COMP_REGISTRY,
        notes="Sem tokens proprios (usa shadcn/Tailwind). Componentes via registry JSON.",
    ),
]


GALLERIES: List[Gallery] = [
    Gallery(
        slug="brutalist", name="Brutalist Websites", homepage="https://brutalistwebsites.com",
        method="http-static", list_url="https://brutalistwebsites.com/",
        pagination="single", max_pages=1, crawl_delay=3.0,
        notes="Pagina unica estatica. robots: Crawl-delay 3.",
    ),
    Gallery(
        slug="cssda", name="CSS Design Awards", homepage="https://www.cssdesignawards.com",
        method="http-static", list_url="https://www.cssdesignawards.com/website-gallery",
        pagination="query:page", max_pages=3, crawl_delay=2.0,
        notes="SSR. ?page=N. robots so bloqueia DotBot.",
    ),
    Gallery(
        slug="siteinspire", name="SiteInspire", homepage="https://www.siteinspire.com",
        method="http-static", list_url="https://www.siteinspire.com/websites",
        pagination="path:/websites/page/{n}", max_pages=3, crawl_delay=2.0,
        notes="SSR. Paginacao por caminho /websites/page/N. NAO usar UA 'Scrapy'.",
    ),
    Gallery(
        slug="onepagelove", name="One Page Love", homepage="https://onepagelove.com",
        method="api", list_url="https://api.onepagelove.com",
        pagination="api", crawl_delay=2.0,
        fallback_url="https://onepagelove.com/inspiration",
        notes="API oficial em beta privado (precisa de key por e-mail). Sem key -> fallback SSR.",
    ),
    Gallery(
        slug="recent-design", name="recent.design", homepage="https://recent.design",
        method="headless", list_url="https://recent.design/",
        pagination="sitemap", crawl_delay=2.0,
        notes="403 no fetch simples -> headless. Enumerar via sitemap.xml.",
    ),
    Gallery(
        slug="land-book", name="Land-book", homepage="https://land-book.com",
        method="headless", list_url="https://land-book.com/",
        pagination="single", crawl_delay=2.0,
        notes="403 no fetch simples -> headless. Scroll infinito.",
    ),
    Gallery(
        slug="lapa-ninja", name="Lapa Ninja", homepage="https://www.lapa.ninja",
        method="headless", list_url="https://www.lapa.ninja/",
        pagination="single", crawl_delay=2.0,
        notes="403 no fetch simples -> headless (+stealth). Categorias em /category/<x>/.",
    ),
    Gallery(
        slug="awwwards", name="Awwwards", homepage="https://www.awwwards.com",
        method="http-static", list_url="https://www.awwwards.com/websites/",
        pagination="single", max_pages=1, crawl_delay=3.0, redistribute=False,
        notes="So a pagina base /websites/ (robots bloqueia /websites/?query). ToS: sem uso comercial.",
    ),
]


# Índices por slug -----------------------------------------------------------
_BY_SLUG: Dict[str, object] = {}
for _ds in DESIGN_SYSTEMS:
    _BY_SLUG[_ds.slug] = _ds
for _g in GALLERIES:
    _BY_SLUG[_g.slug] = _g


def all_sources() -> List[object]:
    return list(DESIGN_SYSTEMS) + list(GALLERIES)


def all_slugs() -> List[str]:
    return [s.slug for s in all_sources()]


def get(slug: str):
    return _BY_SLUG.get(slug)


def resolve(slugs: Optional[List[str]]) -> List[object]:
    """Resolve uma lista de slugs (ou None => todas as fontes)."""
    if not slugs:
        return all_sources()
    out = []
    for slug in slugs:
        src = _BY_SLUG.get(slug)
        if src is None:
            raise KeyError(f"fonte desconhecida: {slug!r} (use --list para ver as validas)")
        out.append(src)
    return out


if __name__ == "__main__":
    # Diagnóstico rápido: lista as fontes registradas.
    for s in all_sources():
        print(f"{s.kind:14s} {s.slug:16s} {s.name}")
