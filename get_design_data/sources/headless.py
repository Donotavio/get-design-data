"""Renderização headless via Playwright (para SPAs e galerias com Cloudflare).

Import sob demanda + degradação graciosa: se o Playwright/Chromium não estiver
disponível, `HeadlessUnavailable` é levantado e o coletor marca a fonte como
'skipped' em vez de derrubar a execução.
"""

from __future__ import annotations

import time
from typing import Optional


class HeadlessUnavailable(Exception):
    pass


_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def _launch():
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception as exc:
        raise HeadlessUnavailable(
            "Playwright não instalado. Rode: pip install playwright && playwright install chromium"
        ) from exc
    try:
        pw = sync_playwright().start()
        browser = pw.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
    except Exception as exc:
        raise HeadlessUnavailable(f"Chromium indisponível ({exc}). Rode: playwright install chromium") from exc
    return pw, browser


def render_html(url: str, wait_ms: int = 2500, timeout_ms: int = 45000) -> str:
    """Retorna o HTML renderizado de uma página (SPA)."""
    pw, browser = _launch()
    try:
        ctx = browser.new_context(user_agent=_UA, viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.goto(url, wait_until="networkidle", timeout=timeout_ms)
        page.wait_for_timeout(wait_ms)
        return page.content()
    finally:
        browser.close()
        pw.stop()


def render_scrolled(url: str, scrolls: int = 6, pause_ms: int = 1200, timeout_ms: int = 45000) -> str:
    """Renderiza uma galeria com scroll infinito, retornando o HTML acumulado."""
    pw, browser = _launch()
    try:
        ctx = browser.new_context(user_agent=_UA, viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
        page.wait_for_timeout(1500)
        for _ in range(scrolls):
            try:
                page.mouse.wheel(0, 20000)
            except Exception:
                page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
            page.wait_for_timeout(pause_ms)
        return page.content()
    finally:
        browser.close()
        pw.stop()
