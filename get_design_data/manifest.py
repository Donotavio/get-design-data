"""Manifesto da execução: status por fonte, contagens, versões e timestamps."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

STATUS_OK = "ok"
STATUS_PARTIAL = "partial"
STATUS_ERROR = "error"
STATUS_SKIPPED = "skipped"


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class SourceResult:
    slug: str
    kind: str
    name: str
    status: str = STATUS_OK
    counts: Dict[str, int] = field(default_factory=dict)
    license: Optional[str] = None
    redistribute: bool = True
    error: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    finished_at: str = field(default_factory=_now_iso)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Manifest:
    tool_version: str
    settings: Dict[str, Any] = field(default_factory=dict)
    started_at: str = field(default_factory=_now_iso)
    results: List[SourceResult] = field(default_factory=list)

    def add(self, result: SourceResult) -> None:
        self.results.append(result)

    def to_dict(self) -> Dict[str, Any]:
        by_status: Dict[str, int] = {}
        for r in self.results:
            by_status[r.status] = by_status.get(r.status, 0) + 1
        return {
            "tool": "get-design-data",
            "toolVersion": self.tool_version,
            "startedAt": self.started_at,
            "finishedAt": _now_iso(),
            "settings": self.settings,
            "summary": {
                "sources": len(self.results),
                "byStatus": by_status,
            },
            "sources": [r.to_dict() for r in self.results],
        }

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
