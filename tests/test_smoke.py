"""Smoke tests sem rede: registry + normalização de tokens.

Rodar: `python tests/test_smoke.py`  (ou `pytest tests/`).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from get_design_data import registry, normalize  # noqa: E402


def test_registry_counts():
    assert len(registry.DESIGN_SYSTEMS) == 20
    assert len(registry.GALLERIES) == 8
    slugs = registry.all_slugs()
    assert len(slugs) == len(set(slugs)), "slugs duplicados"


def test_registry_resolve():
    got = registry.resolve(["carbon", "brutalist"])
    assert [s.slug for s in got] == ["carbon", "brutalist"]
    try:
        registry.resolve(["nao-existe"])
        assert False, "deveria ter levantado KeyError"
    except KeyError:
        pass


def test_registry_flags():
    apple = registry.get("apple-hig")
    assert apple.has_tokens is False and apple.redistribute is False
    canvas = registry.get("canvas")
    assert canvas.license == "CC-BY-ND-4.0" and canvas.redistribute is False


def test_normalize_flatten_and_validate():
    doc = {
        "$schema": normalize.SCHEMA_ID,
        "source": "demo",
        "tokens": {
            "color": {"bg": {"$type": "color", "$value": "#fff"}},
            "space": {"sm": {"value": "4px"}},
        },
    }
    assert normalize.validate(doc) == []
    flat = normalize.flatten(doc["tokens"])
    paths = {t["path"]: t["value"] for t in flat}
    assert paths == {"color.bg": "#fff", "space.sm": "4px"}
    summ = normalize.summarize(doc)
    assert summ["total"] == 2


def test_normalize_rejects_bad():
    assert normalize.validate({"source": "x", "tokens": {}})  # falta $schema -> erros


def _run():
    fns = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print(f"  ok  {fn.__name__}")
    print(f"\n{len(fns)} testes passaram.")


if __name__ == "__main__":
    _run()
