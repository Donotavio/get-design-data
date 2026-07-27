"""Gera o viewer HTML local a partir da pasta `output/`.

Escreve `output/viewer/index.html` + `output/viewer/data.js` (dados embutidos em
`window.GDD_DATA`, evitando restrições de `fetch` sob `file://`).

O viewer tem: home com resumo do manifesto, busca global na barra lateral, tokens
agrupados por categoria (com swatches de cor e tabela filtrável), suporte a
light/dark (via os grupos de topo dos tokens), inventário de componentes e galerias
com thumbnails filtráveis.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from .. import normalize

MAX_FLAT = 4000
GUIDELINE_SNIPPET = 1200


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
        tokens_block = {
            "summary": normalize.summarize(tokens_doc),
            "format": tokens_doc.get("format"),
            "package": tokens_doc.get("package"),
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


def _collect_gallery(g_dir: Path) -> Dict[str, Any]:
    meta = _read_json(g_dir / "meta.json", {}) or {}
    entries = _read_json(g_dir / "entries.json", []) or []
    out_entries = []
    for e in entries:
        local = e.get("thumbnailLocal")
        thumb = f"../galleries/{g_dir.name}/{local}" if local else e.get("thumbnail")
        out_entries.append({"name": e.get("name"), "url": e.get("url"), "thumb": thumb})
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
        "summary": manifest.get("summary"),
        "sources": manifest.get("sources", []),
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
  :root { color-scheme: light dark; --bg:#0f1115; --panel:#181b22; --panel2:#1f232c; --ink:#e7e9ee; --muted:#9aa3b2; --line:#262b35; --accent:#6ea8fe; --ok:#3fb950; --warn:#d29922; --err:#f85149; }
  @media (prefers-color-scheme: light){ :root{ --bg:#f6f7f9; --panel:#fff; --panel2:#f0f2f5; --ink:#1a1d24; --muted:#5b6472; --line:#e3e6eb; --accent:#2f6fed; --ok:#1a7f37; --warn:#9a6700; --err:#cf222e; } }
  *{box-sizing:border-box}
  body{margin:0;font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--ink)}
  .app{display:grid;grid-template-columns:280px 1fr;min-height:100vh}
  aside{background:var(--panel);border-right:1px solid var(--line);padding:14px;overflow-y:auto;max-height:100vh;position:sticky;top:0}
  aside h1{font-size:15px;margin:0 0 2px;cursor:pointer}
  aside .sub{color:var(--muted);font-size:12px;margin-bottom:12px}
  #q{width:100%;padding:7px 9px;border:1px solid var(--line);border-radius:7px;background:var(--panel2);color:var(--ink);margin-bottom:10px;font-size:13px}
  .group{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:14px 0 6px}
  aside a{display:flex;justify-content:space-between;gap:8px;padding:6px 8px;border-radius:6px;color:var(--ink);text-decoration:none;cursor:pointer}
  aside a:hover,aside a.active{background:rgba(110,168,254,.15)}
  aside a .badge{color:var(--muted);font-size:11px}
  main{padding:22px 26px;overflow-x:hidden;max-width:100%}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:16px}
  h2{margin:0 0 2px;font-size:20px}
  .meta{color:var(--muted);font-size:12px;margin-bottom:10px}
  .pill{display:inline-block;padding:2px 8px;border:1px solid var(--line);border-radius:999px;font-size:11px;color:var(--muted);margin-right:6px}
  .pill.ok{color:var(--ok);border-color:var(--ok)} .pill.partial{color:var(--warn);border-color:var(--warn)}
  .pill.error{color:var(--err);border-color:var(--err)} .pill.warn{color:var(--warn);border-color:var(--warn)}
  a.ext{color:var(--accent);text-decoration:none}
  .filter{width:100%;padding:7px 9px;border:1px solid var(--line);border-radius:7px;background:var(--panel2);color:var(--ink);margin:6px 0 12px;font-size:13px}
  .swatches{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:8px;margin:6px 0}
  .sw{border:1px solid var(--line);border-radius:8px;overflow:hidden;background:var(--panel2)}
  .sw .chip{height:42px;background-image:linear-gradient(45deg,#8884 25%,transparent 25%),linear-gradient(-45deg,#8884 25%,transparent 25%),linear-gradient(45deg,transparent 75%,#8884 75%),linear-gradient(-45deg,transparent 75%,#8884 75%);background-size:12px 12px;background-position:0 0,0 6px,6px -6px,-6px 0}
  .sw .chip i{display:block;height:100%}
  .sw .lab{padding:5px 7px;font-size:11px}
  .sw .lab .p{color:var(--muted);word-break:break-all}
  table{width:100%;border-collapse:collapse;font-size:12px;margin-top:6px}
  td,th{border-bottom:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}
  td.v{font-family:ui-monospace,Menlo,monospace;word-break:break-all}
  .tokgroup{border:1px solid var(--line);border-radius:8px;margin:8px 0;overflow:hidden}
  .tokgroup>summary{padding:8px 12px;background:var(--panel2);font-weight:600;list-style:none;cursor:pointer}
  .tokgroup>summary::-webkit-details-marker{display:none}
  .tokgroup .body{padding:8px 12px}
  .chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
  .chips span{border:1px solid var(--line);border-radius:6px;padding:3px 8px;font-size:12px}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;margin-top:10px}
  .tile{border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--panel)}
  .tile img{width:100%;height:150px;object-fit:cover;display:block;background:#333}
  .tile .cap{padding:8px 10px;font-size:12px}
  pre.gl{white-space:pre-wrap;background:var(--panel2);border-radius:8px;padding:10px;font-size:12px;max-height:280px;overflow:auto}
  .home-tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:10px;margin:10px 0}
  .stat{background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:12px;text-align:center}
  .stat b{display:block;font-size:24px}
  .muted{color:var(--muted)}
</style>
</head>
<body>
<div class="app">
  <aside>
    <h1 onclick="showHome()">get-design-data</h1>
    <div class="sub" id="sub"></div>
    <input id="q" placeholder="Filtrar fontes…" oninput="filterNav(this.value)">
    <div id="nav"></div>
  </aside>
  <main id="main"></main>
</div>
<script src="./data.js"></script>
<script>
const D = window.GDD_DATA || {designSystems:[],galleries:[],sources:[]};
const main = document.getElementById('main'), nav = document.getElementById('nav');
document.getElementById('sub').textContent =
  D.designSystems.length+' design systems · '+D.galleries.length+' galerias · '+(D.toolVersion||'');
const esc = s => (s==null?'':String(s)).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const isColor = v => typeof v==='string' && /^(#|rgb|hsl|oklch|lab)/i.test(v.trim());

function navLink(id,label,badge){const a=document.createElement('a');a.dataset.id=id;a.dataset.label=label.toLowerCase();
  a.onclick=()=>show(id);a.innerHTML='<span>'+esc(label)+'</span><span class="badge">'+esc(badge||'')+'</span>';nav.appendChild(a);}
function groupHdr(t){const d=document.createElement('div');d.className='group';d.textContent=t;nav.appendChild(d);}

groupHdr('Design systems');
D.designSystems.forEach(ds=>navLink('ds:'+ds.slug, ds.name, (ds.tokens&&ds.tokens.summary?ds.tokens.summary.total:'')+''));
groupHdr('Galerias');
D.galleries.forEach(g=>navLink('g:'+g.slug, g.name, (g.entries?g.entries.length:0)+''));

function filterNav(v){v=v.toLowerCase().trim();
  document.querySelectorAll('#nav a').forEach(a=>{a.style.display = !v||a.dataset.label.includes(v)?'flex':'none';});
  document.querySelectorAll('#nav .group').forEach(g=>g.style.display=v?'none':'block');}
function setActive(id){document.querySelectorAll('#nav a').forEach(a=>a.classList.toggle('active',a.dataset.id===id));}
function statusPill(s){return '<span class="pill '+esc(s)+'">'+esc(s)+'</span>';}

function showHome(){
  setActive(null);
  const sum=D.summary||{}, bs=sum.byStatus||{};
  let h='<div class="card"><h2>Resumo da coleta</h2>';
  h+='<div class="meta">Gerado em '+esc(D.generatedAt||'?')+' · versão '+esc(D.toolVersion||'?')+'</div>';
  h+='<div class="home-tiles">';
  h+='<div class="stat"><b>'+D.designSystems.length+'</b>design systems</div>';
  h+='<div class="stat"><b>'+D.galleries.length+'</b>galerias</div>';
  h+='<div class="stat"><b>'+(sum.sources||0)+'</b>fontes</div>';
  Object.entries(bs).forEach(([k,v])=>{h+='<div class="stat"><b>'+v+'</b>'+esc(k)+'</div>';});
  h+='</div></div>';
  h+='<div class="card"><h2>Fontes</h2><table><tr><th>fonte</th><th>tipo</th><th>status</th><th>contagens</th></tr>';
  (D.sources||[]).forEach(s=>{const counts=Object.entries(s.counts||{}).map(([k,v])=>k+'='+v).join(' ')||'-';
    h+='<tr><td onclick="show(\''+(s.kind==="gallery"?"g:":"ds:")+s.slug+'\')" style="cursor:pointer;color:var(--accent)">'+esc(s.name)+'</td><td class="muted">'+esc(s.kind)+'</td><td>'+statusPill(s.status)+'</td><td class="v">'+esc(counts)+'</td></tr>';});
  h+='</table></div>';
  main.innerHTML=h; window.scrollTo(0,0);
}

function renderTokens(tk){
  if(!tk||!tk.flat||!tk.flat.length) return '';
  const groups={};
  tk.flat.forEach(t=>{const g=(t.path||'').split('.')[0]||'(raiz)';(groups[g]=groups[g]||[]).push(t);});
  let h='<div class="card"><h2>Tokens</h2><div class="meta">'+tk.summary.total+' tokens · formato '+esc(tk.format||'?')+(tk.package?(' · '+esc(tk.package)):'')+(tk.truncated?' · (exibindo '+tk.flat.length+')':'')+'</div>';
  h+='<input class="filter" placeholder="Filtrar tokens por nome ou valor…" oninput="filterTokens(this)"><div>';
  Object.keys(groups).sort().forEach((g,i)=>{
    const items=groups[g], colors=items.filter(t=>isColor(t.value));
    h+='<details class="tokgroup"'+(i<2?' open':'')+'><summary>'+esc(g)+' <span class="muted">('+items.length+')</span></summary><div class="body">';
    if(colors.length){h+='<div class="swatches">';
      colors.forEach(c=>{h+='<div class="sw tok" data-k="'+esc((c.path+' '+c.value).toLowerCase())+'"><div class="chip"><i style="background:'+esc(c.value)+'"></i></div><div class="lab"><div>'+esc(c.value)+'</div><div class="p">'+esc(c.path)+'</div></div></div>';});
      h+='</div>';}
    h+='<table>';
    items.forEach(t=>{const val=typeof t.value==='string'?t.value:JSON.stringify(t.value);
      h+='<tr class="tok" data-k="'+esc((t.path+' '+val).toLowerCase())+'"><td>'+esc(t.path)+'</td><td class="muted">'+esc(t.type||'')+'</td><td class="v">'+esc(val)+'</td></tr>';});
    h+='</table></div></details>';
  });
  h+='</div></div>';
  return h;
}
function filterTokens(input){const v=input.value.toLowerCase().trim();
  input.closest('.card').querySelectorAll('.tok').forEach(el=>{el.style.display=!v||el.dataset.k.includes(v)?'':'none';});}

function renderDS(ds){
  let h='<div class="card"><h2>'+esc(ds.name)+'</h2><div class="meta"><span class="pill">'+esc(ds.license||'')+'</span>';
  if(ds.redistribute===false)h+='<span class="pill warn">redistribuição restrita</span>';
  if(ds.homepage)h+=' <a class="ext" href="'+esc(ds.homepage)+'" target="_blank">'+esc(ds.homepage)+'</a>';
  h+='</div></div>';
  h+=renderTokens(ds.tokens);
  if(ds.components&&ds.components.length){h+='<div class="card"><h2>Componentes <span class="muted">('+ds.components.length+')</span></h2><div class="chips">';
    ds.components.forEach(c=>{h+='<span>'+esc(c.name||c)+'</span>';});h+='</div></div>';}
  (ds.guidelines||[]).forEach(g=>{h+='<div class="card"><h2>'+esc(g.title||'Guidelines')+'</h2>';
    if(g.url)h+='<div class="meta"><a class="ext" href="'+esc(g.url)+'" target="_blank">'+esc(g.url)+'</a></div>';
    h+='<pre class="gl">'+esc(g.text||'')+'</pre></div>';});
  return h;
}

function renderGallery(g){
  let h='<div class="card"><h2>'+esc(g.name)+'</h2><div class="meta"><span class="pill">'+esc(g.method||'')+'</span>';
  if(g.redistribute===false)h+='<span class="pill warn">redistribuição restrita</span>';
  if(g.homepage)h+=' <a class="ext" href="'+esc(g.homepage)+'" target="_blank">'+esc(g.homepage)+'</a>';
  h+='</div><input class="filter" placeholder="Filtrar entradas…" oninput="filterTiles(this)"><div class="grid">';
  (g.entries||[]).forEach(e=>{h+='<div class="tile" data-k="'+esc((e.name||e.url||'').toLowerCase())+'">';
    if(e.thumb)h+='<img loading="lazy" src="'+esc(e.thumb)+'" alt="'+esc(e.name||'')+'">';
    h+='<div class="cap">'+(e.url?('<a class="ext" href="'+esc(e.url)+'" target="_blank">'+esc(e.name||e.url)+'</a>'):esc(e.name||''))+'</div></div>';});
  h+='</div></div>';
  return h;
}
function filterTiles(input){const v=input.value.toLowerCase().trim();
  input.closest('.card').querySelectorAll('.tile').forEach(el=>{el.style.display=!v||el.dataset.k.includes(v)?'':'none';});}

function show(id){setActive(id);
  if(id.startsWith('ds:'))main.innerHTML=renderDS(D.designSystems.find(x=>x.slug===id.slice(3)));
  else main.innerHTML=renderGallery(D.galleries.find(x=>x.slug===id.slice(2)));
  window.scrollTo(0,0);
}
showHome();
</script>
</body>
</html>"""
