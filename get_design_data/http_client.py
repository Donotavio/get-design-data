"""Cliente HTTP educado: User-Agent identificável, crawl-delay por host, retries.

`httpx` é importado sob demanda para que o CLI funcione (p.ex. `--list`, `--dry-run`)
mesmo sem as dependências de rede instaladas.
"""

from __future__ import annotations

import time
from typing import Dict, Optional
from urllib.parse import urlparse

DEFAULT_UA = (
    "get-design-data/0.1 (+design-reference collector; contact: otavio.ribeiro@educbank.com.br)"
)


class HttpError(Exception):
    pass


class HttpClient:
    def __init__(
        self,
        user_agent: str = DEFAULT_UA,
        default_delay: float = 1.5,
        timeout: float = 30.0,
        max_retries: int = 3,
    ) -> None:
        self.user_agent = user_agent
        self.default_delay = default_delay
        self.timeout = timeout
        self.max_retries = max_retries
        self._last_hit: Dict[str, float] = {}
        self._client = None  # httpx.Client, criado sob demanda

    def _ensure_client(self):
        if self._client is None:
            try:
                import httpx  # type: ignore
            except Exception as exc:  # pragma: no cover
                raise HttpError(
                    "httpx não está instalado. Rode: pip install -r requirements.txt"
                ) from exc
            self._client = httpx.Client(
                headers={
                    "User-Agent": self.user_agent,
                    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
                    "Accept-Language": "en-US,en;q=0.9,pt-BR;q=0.8",
                },
                follow_redirects=True,
                timeout=self.timeout,
            )
        return self._client

    def _respect_delay(self, host: str, delay: float) -> None:
        last = self._last_hit.get(host)
        if last is not None:
            wait = delay - (time.monotonic() - last)
            if wait > 0:
                time.sleep(wait)
        self._last_hit[host] = time.monotonic()

    def get(self, url: str, delay: Optional[float] = None, expect: str = "text"):
        """GET com crawl-delay e retries. `expect`='json' faz parse do corpo.

        Retorna (str) para expect='text', (obj) para expect='json',
        e o objeto Response para expect='response'.
        """
        client = self._ensure_client()
        host = urlparse(url).netloc
        eff_delay = self.default_delay if delay is None else delay

        last_exc: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            self._respect_delay(host, eff_delay)
            try:
                resp = client.get(url)
            except Exception as exc:  # rede instável -> retry
                last_exc = exc
                time.sleep(min(2 ** attempt, 8))
                continue

            if resp.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                time.sleep(min(2 ** attempt, 8))
                continue
            if resp.status_code >= 400:
                raise HttpError(f"HTTP {resp.status_code} em {url}")

            if expect == "json":
                return resp.json()
            if expect == "response":
                return resp
            return resp.text

        raise HttpError(f"falha ao buscar {url}: {last_exc}")

    def download(self, url: str, dest, delay: Optional[float] = None) -> int:
        """Baixa `url` para o Path `dest`. Retorna o número de bytes."""
        resp = self.get(url, delay=delay, expect="response")
        data = resp.content
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return len(data)

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            except Exception:
                pass
            self._client = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
