"""Gera o viewer HTML local a partir da pasta `output/`.

Escreve `output/viewer/index.html` + `output/viewer/data.js` (dados embutidos em
`window.GDD_DATA`, evitando restrições de `fetch` sob `file://`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from .. import normalize

MAX_FLAT = 800
GUIDELINE_SNIPPET = 800


def _read_json(path: Path, default=None):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default
    return default


def _collect_ds(ds_dir: Path) -> Dict[str, Any]:
    meta = _read_json(ds_dir / "meta.json", {}) or {}
    tokens_doc = _read_json(ds_dir / "tokens.json", None)
    tokens_block: Dict[str, Any] = {}
    if tokens_doc:
        flat = normalize.flatten(tokens_doc.get("tokens", {}))
        colors = [t for t in flat if (t.get("type") == "color") or _looks_color(t.get("value"))]
        tokens_block = {
            "summary": normalize.summarize(tokens_doc),
            "format": tokens_doc.get("format"),
            "package": tokens_doc.get("package"),
            "colors": colors[:400],
            "flat": flat[:MAX_FLAT],
            "truncated": len(flat) > MAX_FLAT,
        }
    guidelines = _read_json(ds_dir / "guidelines.json", []) or []
    guidelines_block = [
        {"title": g.get("title"), "url": g.get("url"), "text": (g.get("text") or "")[:GUIDELINE_SNIPPET]}
        for g in guidelines
    ]
    components = _read_json(ds_dir / "components.json", []) or []
    return {
        "slug": meta.get("slug", ds_dir.name),
        "name": meta.get("name", ds_dir.name),
        "homepage": meta.get("homepage"),
        "license": meta.get("license"),
        "redistribute": meta.get("redistribute", True),
        "tokens": tokens_block,
        "guidelines": guidelines_block,
        "components": components,
    }


def _looks_color(value: Any) -> bool:
    return isinstance(value, str) and (
        value.startswith("#") or value.startswith("rgb") or value.startswith("hsl")
    )


def _collect_gallery(g_dir: Path) -> Dict[str, Any]:
    meta = _read_json(g_dir / "meta.json", {}) or {}
    entries = _read_json(g_dir / "entries.json", []) or []
    out_entries = []
    for e in entries:
        local = e.get("thumbnailLocal")
        thumb = f"../galleries/{g_dir.name}/{local}" if local else e.get("thumbnail")
        out_entries.append({
            "name": e.get("name"),
            "url": e.get("url"),
            "thumb": thumb,
        })
    return {
        "slug": meta.get("slug", g_dir.name),
        "name": meta.get("name", g_dir.name),
        "homepage": meta.get("homepage"),
        "method": meta.get("method"),
        "redistribute": meta.get("redistribute", True),
        "entries": out_entries,
    }


def build(output_dir: Path) -> Path:
    output_dir = Path(output_dir)
    manifest = _read_json(output_dir / "manifest.json", {}) or {}

    design_systems: List[Dict[str, Any]] = []
    ds_root = output_dir / "design-systems"
    if ds_root.exists():
        for d in sorted(p for p in ds_root.iterdir() if p.is_dir()):
            design_systems.append(_collect_ds(d))

    galleries: List[Dict[str, Any]] = []
    g_root = output_dir / "galleries"
    if g_root.exists():
        for d in sorted(p for p in g_root.iterdir() if p.is_dir()):
            galleries.append(_collect_gallery(d))

    data = {
        "generatedAt": manifest.get("finishedAt"),
        "toolVersion": manifest.get("toolVersion"),
        "manifest": manifest.get("summary"),
        "designSystems": design_systems,
        "galleries": galleries,
    }

    viewer_dir = output_dir / "viewer"
    viewer_dir.mkdir(parents=True, exist_ok=True)
    (viewer_dir / "data.js").write_text(
        "window.GDD_DATA = " + json.dumps(data, ensure_ascii=False) + ";",
        encoding="utf-8",
    )
    index = viewer_dir / "index.html"
    index.write_text(_HTML, encoding="utf-8")
    return index


_HTML = r"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>get-design-data — viewer</title>
<style>
  :root { color-scheme: light dark; --bg:#0f1115; --panel:#181b22; --ink:#e7e9ee; --muted:#9aa3b2; --line:#262b35; --accent:#6ea8fe; }
  @media (prefers-color-scheme: light){ :root{ --bg:#f6f7f9; --panel:#fff; --ink:#1a1d24; --muted:#5b6472; --line:#e3e6eb; --accent:#2f6fed; } }
  *{box-sizing:border-box}
  body{margin:0;font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--ink)}
  .app{display:grid;grid-template-columns:280px 1fr;min-height:100vh}
  aside{background:var(--panel);border-right:1px solid var(--line);padding:16px;overflow-y:auto;max-height:100vh;position:sticky;top:0}
  aside h1{font-size:15px;margin:0 0 4px}
  aside .sub{color:var(--muted);font-size:12px;margin-bottom:16px}
  aside .group{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:16px 0 6px}
  aside a{display:flex;justify-content:space-between;gap:8px;padding:6px 8px;border-radius:6px;color:var(--ink);text-decoration:none;cursor:pointer}
  aside a:hover{background:rgba(127,127,127,.12)}
  aside a .badge{color:var(--muted);font-size:11px}
  main{padding:24px 28px;overflow-x:hidden}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:18px;margin-bottom:18px}
  h2{margin:0 0 2px;font-size:20px}
  .meta{color:var(--muted);font-size:12px;margin-bottom:12px}
  .pill{display:inline-block;padding:2px 8px;border:1px solid var(--line);border-radius:999px;font-size:11px;color:var(--muted);margin-right:6px}
  .warn{color:#e0a458}
  .swatches{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin-top:8px}
  .sw{border:1px solid var(--line);border-radius:8px;overflow:hidden}
  .sw .chip{height:46px}
  .sw .lab{padding:6px 8px;font-size:11px}
  .sw .lab .p{color:var(--muted);word-break:break-all}
  table{width:100%;border-collapse:collapse;font-size:12px;margin-top:8px;display:block;overflow-x:auto}
  td,th{border-bottom:1px solid var(--line);padding:5px 8px;text-align:left;white-space:nowrap}
  td.v{font-family:ui-monospace,Menlo,monospace}
  .chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
  .chips span{border:1px solid var(--line);border-radius:6px;padding:3px 8px;font-size:12px}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;margin-top:10px}
  .tile{border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--panel)}
  .tile img{width:100%;height:150px;object-fit:cover;display:block;background:#333}
  .tile .cap{padding:8px 10px;font-size:12px}
  .tile .cap a{color:var(--accent);text-decoration:none}
  pre.gl{white-space:pre-wrap;background:rgba(127,127,127,.08);border-radius:8px;padding:10px;font-size:12px;max-height:260px;overflow:auto}
  .muted{color:var(--muted)}
  details summary{cursor:pointer;color:var(--accent)}
</style>
</head>
<body>
<div class="app">
  <aside>
    <h1>get-design-data</h1>
    <div class="sub" id="sub"></div>
    <div id="nav"></div>
  </aside>
  <main id="main"></main>
</div>
<script src="./data.js"></script>
<script>
const D = window.GDD_DATA || {designSystems:[],galleries:[]};
const main = document.getElementById('main');
const nav = document.getElementById('nav');
document.getElementById('sub').textContent =
  (D.designSystems.length+' design systems · '+D.galleries.length+' galerias · '+(D.toolVersion||''));

function esc(s){return (s==null?'':String(s)).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
function navLink(id,label,badge){const a=document.createElement('a');a.onclick=()=>show(id);
  a.innerHTML='<span>'+esc(label)+'</span><span class="badge">'+esc(badge||'')+'</span>';nav.appendChild(a);}

function group(t){const d=document.createElement('div');d.className='group';d.textContent=t;nav.appendChild(d);}
group('Design systems');
D.designSystems.forEach(ds=>navLink('ds:'+ds.slug, ds.name, (ds.tokens&&ds.tokens.summary?ds.tokens.summary.total:'')+''));
group('Galerias');
D.galleries.forEach(g=>navLink('g:'+g.slug, g.name, (g.entries?g.entries.length:0)+''));

function renderDS(ds){
  let h='<div class="card"><h2>'+esc(ds.name)+'</h2>';
  h+='<div class="meta"><span class="pill">'+esc(ds.license||'')+'</span>';
  if(ds.redistribute===false)h+='<span class="pill warn">redistribuição restrita</span>';
  if(ds.homepage)h+=' <a href="'+esc(ds.homepage)+'" target="_blank">'+esc(ds.homepage)+'</a>';
  h+='</div>';
  const tk=ds.tokens||{};
  if(tk.summary){h+='<div class="meta">'+tk.summary.total+' tokens · formato '+esc(tk.format||'?')+
    (tk.package?(' · '+esc(tk.package)):'')+'</div>';}
  if(tk.colors&&tk.colors.length){
    h+='<div class="swatches">';
    tk.colors.forEach(c=>{h+='<div class="sw"><div class="chip" style="background:'+esc(c.value)+'"></div>'+
      '<div class="lab"><div>'+esc(c.value)+'</div><div class="p">'+esc(c.path)+'</div></div></div>';});
    h+='</div>';
  }
  if(tk.flat&&tk.flat.length){
    h+='<details><summary>Ver todos os tokens ('+tk.flat.length+(tk.truncated?'+':'')+')</summary>'+
       '<table><tr><th>path</th><th>type</th><th>value</th></tr>';
    tk.flat.forEach(t=>{h+='<tr><td>'+esc(t.path)+'</td><td>'+esc(t.type||'')+'</td><td class="v">'+esc(JSON.stringify(t.value))+'</td></tr>';});
    h+='</table></details>';
  }
  h+='</div>';
  if(ds.components&&ds.components.length){
    h+='<div class="card"><h2>Componentes</h2><div class="chips">';
    ds.components.forEach(c=>{const n=c.name||c;h+='<span>'+esc(n)+'</span>';});
    h+='</div></div>';
  }
  (ds.guidelines||[]).forEach(g=>{
    h+='<div class="card"><h2>'+esc(g.title||'Guidelines')+'</h2>';
    if(g.url)h+='<div class="meta"><a href="'+esc(g.url)+'" target="_blank">'+esc(g.url)+'</a></div>';
    h+='<pre class="gl">'+esc(g.text||'')+'</pre></div>';
  });
  return h;
}

function renderGallery(g){
  let h='<div class="card"><h2>'+esc(g.name)+'</h2><div class="meta">'+
    '<span class="pill">'+esc(g.method||'')+'</span>';
  if(g.redistribute===false)h+='<span class="pill warn">redistribuição restrita</span>';
  if(g.homepage)h+=' <a href="'+esc(g.homepage)+'" target="_blank">'+esc(g.homepage)+'</a>';
  h+='</div>';
  h+='<div class="grid">';
  (g.entries||[]).forEach(e=>{
    h+='<div class="tile">';
    if(e.thumb)h+='<img loading="lazy" src="'+esc(e.thumb)+'" alt="'+esc(e.name||'')+'">';
    h+='<div class="cap">'+(e.url?('<a href="'+esc(e.url)+'" target="_blank">'+esc(e.name||e.url)+'</a>'):esc(e.name||''))+'</div>';
    h+='</div>';
  });
  h+='</div></div>';
  return h;
}

function show(id){
  document.querySelectorAll('aside a').forEach(a=>a.style.background='');
  if(id.startsWith('ds:')){const ds=D.designSystems.find(x=>x.slug===id.slice(3));main.innerHTML=renderDS(ds);}
  else{const g=D.galleries.find(x=>x.slug===id.slice(2));main.innerHTML=renderGallery(g);}
  window.scrollTo(0,0);
}

if(D.designSystems.length)show('ds:'+D.designSystems[0].slug);
else if(D.galleries.length)show('g:'+D.galleries[0].slug);
else main.innerHTML='<div class="card"><h2>Sem dados</h2><p class="muted">Rode o coletor para gerar <code>output/</code>.</p></div>';
</script>
</body>
</html>"""
