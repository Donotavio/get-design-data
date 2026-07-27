"""Ponto de entrada / CLI do coletor de dados de design.

Uso típico (o executável Windows chama isto sem argumentos):
    python -m get_design_data
    python -m get_design_data --only slds,brutalist --dry-run
    python -m get_design_data --list
"""

from __future__ import annotations

import argparse
import sys
import traceback
import webbrowser
from pathlib import Path

from . import __version__, registry
from .context import Context
from .http_client import HttpClient
from .manifest import STATUS_ERROR, Manifest, SourceResult
from .registry import DesignSystem, Gallery
from .sources import design_system, gallery


def _default_snapshots_dir() -> Path:
    # PyInstaller: os dados embutidos ficam em sys._MEIPASS
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        cand = Path(meipass) / "snapshots"
        if cand.exists():
            return cand
    # Dev: repo_root/snapshots (este arquivo é get_design_data/__main__.py)
    repo_root = Path(__file__).resolve().parent.parent
    return repo_root / "snapshots"


def _parse_args(argv):
    p = argparse.ArgumentParser(
        prog="get-design-data",
        description="Coleta tokens, guidelines, componentes (design systems) e listagens (galerias).",
    )
    p.add_argument("--only", help="lista de slugs separados por vírgula (default: todas as fontes)")
    p.add_argument("--list", action="store_true", help="lista as fontes registradas e sai")
    p.add_argument("--dry-run", action="store_true", help="mostra o plano sem buscar/gravar nada")
    p.add_argument("--output", default="output", help="diretório de saída (default: ./output)")
    p.add_argument("--snapshots", default=None, help="diretório de snapshots de tokens")
    p.add_argument("--no-headless", action="store_true", help="desativa Playwright (pula SPAs/galerias Cloudflare)")
    p.add_argument("--onepagelove-key", default=None, help="API key do One Page Love (beta)")
    p.add_argument("--max-pages", type=int, default=None, help="override de páginas por galeria paginada")
    p.add_argument("--max-thumbnails", type=int, default=24, help="máx. thumbnails por galeria (default 24)")
    p.add_argument("--no-open", action="store_true", help="não abrir o viewer no navegador ao final")
    p.add_argument("--version", action="version", version=f"get-design-data {__version__}")
    return p.parse_args(argv)


def _print_list() -> None:
    print("Design systems:")
    for ds in registry.DESIGN_SYSTEMS:
        flag = "" if ds.has_tokens else " (sem tokens)"
        print(f"  {ds.slug:14s} {ds.name}{flag}  [{ds.license}]")
    print("\nGalerias:")
    for g in registry.GALLERIES:
        print(f"  {g.slug:14s} {g.name}  [{g.method}]")


def run(argv=None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)

    if args.list:
        _print_list()
        return 0

    try:
        sources = registry.resolve(args.only.split(",") if args.only else None)
    except KeyError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2

    output_dir = Path(args.output).resolve()
    snapshots_dir = Path(args.snapshots).resolve() if args.snapshots else _default_snapshots_dir()

    manifest = Manifest(
        tool_version=__version__,
        settings={
            "only": args.only,
            "dryRun": args.dry_run,
            "useHeadless": not args.no_headless,
            "maxPages": args.max_pages,
            "maxThumbnails": args.max_thumbnails,
            "output": str(output_dir),
            "snapshots": str(snapshots_dir),
        },
    )

    http = HttpClient()
    ctx = Context(
        output_dir=output_dir,
        snapshots_dir=snapshots_dir,
        http=http,
        dry_run=args.dry_run,
        use_headless=not args.no_headless,
        onepagelove_key=args.onepagelove_key,
        max_pages_override=args.max_pages,
        max_thumbnails=args.max_thumbnails,
    )

    print(f"get-design-data {__version__} — {len(sources)} fonte(s)")
    print(f"  saída:     {output_dir}")
    print(f"  snapshots: {snapshots_dir}  ({'existe' if snapshots_dir.exists() else 'AUSENTE'})")
    print(f"  headless:  {'ligado' if ctx.use_headless else 'desligado'}")
    print("")

    try:
        for src in sources:
            label = f"[{src.kind}] {src.slug}"
            try:
                if isinstance(src, DesignSystem):
                    res = design_system.collect(src, ctx)
                elif isinstance(src, Gallery):
                    res = gallery.collect(src, ctx)
                else:  # defensivo
                    res = SourceResult(slug=src.slug, kind="?", name=getattr(src, "name", "?"),
                                       status=STATUS_ERROR, error="tipo de fonte desconhecido")
            except Exception as exc:  # nenhuma fonte pode derrubar a execução
                res = SourceResult(slug=src.slug, kind=src.kind, name=src.name,
                                   status=STATUS_ERROR, error=f"exceção: {exc}")
                traceback.print_exc()

            manifest.add(res)
            counts = " ".join(f"{k}={v}" for k, v in res.counts.items()) or "-"
            print(f"  {res.status.upper():8s} {label:28s} {counts}")
            for w in res.warnings[:3]:
                print(f"           · {w}")
    finally:
        http.close()

    manifest_path = output_dir / "manifest.json"
    if not args.dry_run:
        manifest.write(manifest_path)
        # Viewer
        try:
            from .viewer import build_viewer
            index = build_viewer.build(output_dir)
            print(f"\nviewer: {index}")
            if not args.no_open:
                webbrowser.open(index.as_uri())
        except Exception as exc:
            print(f"\naviso: falha ao gerar o viewer ({exc})")
        print(f"manifest: {manifest_path}")
    else:
        print("\n[dry-run] nada foi gravado.")

    n_error = sum(1 for r in manifest.results if r.status == STATUS_ERROR)
    return 0 if n_error == 0 else 1


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()
