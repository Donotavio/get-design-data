"""Contexto de execução compartilhado pelos coletores."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from .http_client import HttpClient


@dataclass
class Context:
    output_dir: Path
    snapshots_dir: Path
    http: HttpClient
    dry_run: bool = False
    use_headless: bool = True
    onepagelove_key: Optional[str] = None
    max_pages_override: Optional[int] = None
    max_thumbnails: int = 24
    log: Callable[[str], None] = print

    def ds_dir(self, slug: str) -> Path:
        return self.output_dir / "design-systems" / slug

    def gallery_dir(self, slug: str) -> Path:
        return self.output_dir / "galleries" / slug
