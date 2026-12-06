#!/usr/bin/env python3
"""Generate a single self-contained index.html from items.json + days.json."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
items = json.load(open(os.path.join(HERE, "items.json"), encoding="utf-8"))
days = json.load(open(os.path.join(HERE, "days.json"), encoding="utf-8"))

day_notes = {d["date"]: d.get("notes") or None for d in days}  # may be absent

# Normalise: attach day_notes from days.json if item lacks it
if isinstance(day_notes, dict):
    pass

DATA = json.dumps(items, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
NOTES = json.dumps({k: v for k, v in day_notes.items() if v}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI News Archive</title>
<style>
:root{
  --bg:#0d1117; --bg2:#121821; --card:#161b22; --border:#252c37;
  --text:#e6edf3; --dim:#8b949e; --accent:#ffb454; --accent-dim:#5c4419;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{
  background:var(--bg); color:var(--text);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  font-size:15px; line-height:1.55; -webkit-text-size-adjust:100%;
}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}

header.top{
  position:sticky; top:0; z-index:50;
  background:rgba(13,17,23,.94); backdrop-filter:blur(8px);
  border-bottom:1px solid var(--border);
  padding:12px 20px;
}
.top-inner{max-width:860px;margin:0 auto;display:flex;align-items:center;gap:16px;flex-wrap:wrap}
h1{font-size:18px;margin:0;font-weight:650;letter-spacing:.2px;white-space:nowrap}
h1 .accent{color:var(--accent)}
.count{color:var(--dim);font-size:13px;white-space:nowrap}
.search{margin-left:auto;flex:1 1 220px;min-width:140px;max-width:340px}
.search input{
  width:100%; padding:9px 12px; min-height:40px;
  background:var(--bg2); color:var(--text);
  border:1px solid var(--border); border-radius:8px;
  font-size:14px; font-family:inherit; outline:none;
}
.search input:focus{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-dim)}

.filters{
  position:sticky; top:61px; z-index:40;
  background:rgba(13,17,23,.94); backdrop-filter:blur(8px);
  border-bottom:1px solid var(--border);
  padding:10px 20px;
}
.filters-inner{max-width:860px;margin:0 auto;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
select{
  min-height:40px; padding:8px 10px;
  background:var(--bg2); color:var(--text);
  border:1px solid var(--border); border-radius:8px;
  font-size:13px; font-family:inherit; outline:none; cursor:pointer;
}
select:focus{border-color:var(--accent)}
.chip{
  display:inline-flex;align-items:center;min-height:34px;
  padding:6px 12px; border-radius:999px;
  background:var(--bg2); color:var(--dim);
  border:1px solid var(--border);
  font-size:13px; cursor:pointer; user-select:none; white-space:nowrap;
  font-family:inherit;
}
.chip:hover{border-color:var(--dim);color:var(--text)}
.chip[aria-pressed="true"]{background:var(--accent-dim);color:var(--accent);border-color:var(--accent)}
.chip.clear{color:var(--text)}

main{max-width:860px;margin:0 auto;padding:18px 20px 80px}
.day{margin:26px 0 0}
.day-head{
  display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;
  padding:6px 2px 10px; font-weight:600; font-size:14px;
  letter-spacing:.3px; color:var(--text);
  border-bottom:1px solid var(--border); margin-bottom:12px;
}
.day-head .dc{color:var(--dim);font-weight:400;font-size:13px}
.day-head details{margin-left:auto}
.day-head summary{
  cursor:pointer;font-weight:400;font-size:12.5px;color:var(--accent);list-style:none;padding:6px 2px;min-height:32px;display:inline-flex;align-items:center
}
.day-head summary::-webkit-details-marker{display:none}
.notes{
  font-size:13.5px;color:var(--dim);background:var(--bg2);
  border:1px solid var(--border);border-radius:8px;
  padding:10px 12px;margin:0 0 12px;white-space:pre-wrap;
}

.card{
  background:var(--card); border:1px solid var(--border); border-radius:10px;
  padding:13px 15px; margin-bottom:10px;
}
.card.compact{padding:11px 15px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.card.compact .hl{flex:1 1 60%;font-weight:600;min-width:0}
.row1{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px;margin-bottom:5px}
.idx{
  flex:0 0 auto; font-size:11px; font-variant-numeric:tabular-nums;
  color:var(--dim); background:var(--bg2); border:1px solid var(--border);
  border-radius:5px; padding:1px 6px; line-height:1.6;
}
.hl{font-weight:650;font-size:15px;margin:0;color:var(--text)}
.pill{
  display:inline-block;font-size:11px;line-height:1;padding:4px 7px;border-radius:5px;
  background:var(--bg2);border:1px solid var(--border);color:var(--dim);white-space:nowrap
}
.pill.hn{color:#f0883e;border-color:#4a2f18}
.pill.co{color:#79c0ff;border-color:#1f3a52}
.summary{margin:4px 0 0;color:#c9d1d9;font-size:14px}
.card details{margin-top:8px}
.card details summary{
  cursor:pointer;color:var(--accent);font-size:13px;list-style:none;
  min-height:32px;display:inline-flex;align-items:center
}
.card details summary::-webkit-details-marker{display:none}
.card details summary::before{content:"▸ ";display:inline-block;transition:transform .15s;margin-right:2px}
.card details[open] summary::before{content:"▾ "}
.body{font-size:14px;color:#c9d1d9;margin:8px 0 0;white-space:pre-wrap}
.links{margin-top:10px;display:flex;flex-wrap:wrap;gap:8px}
.lbtn{
  display:inline-flex;align-items:center;min-height:36px;padding:7px 12px;
  border-radius:7px;font-size:12.5px;border:1px solid var(--border);
  background:var(--bg2);color:var(--dim);max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap
}
.lbtn.primary{background:var(--accent-dim);color:var(--accent);border-color:var(--accent)}
.lbtn:hover{text-decoration:none;border-color:var(--accent)}
.empty{color:var(--dim);text-align:center;padding:60px 20px;font-size:14px}

@media (max-width:520px){
  header.top{padding:10px 14px}
  .top-inner{gap:10px}
  h1{font-size:16px}
  .search{flex-basis:100%;max-width:none;margin-left:0}
  .filters{top:113px;padding:9px 14px}
  main{padding:14px 14px 70px}
  .card{padding:12px}
  .chip{min-height:40px;display:inline-flex;align-items:center}
  .lbtn{min-height:40px}
  .card details summary{min-height:40px}
  .day-head summary{min-height:40px}
}
</style>
</head>
<body>
<header class="top">
  <div class="top-inner">
    <h1>AI News <span class="accent">Archive</span></h1>
    <span class="count" id="count"></span>
    <div class="search">
      <input id="q" type="search" placeholder="Search headlines, body, company…" aria-label="Search news" autocomplete="off">
    </div>
  </div>
</header>

<nav class="filters" aria-label="Filters">
  <div class="filters-inner" id="filters"></div>
</nav>

<main id="main"><div class="empty">Loading…</div></main>

<script>
const ITEMS = __ITEMS__;
const NOTES = __NOTES__;

const state = { q:"", month:"all", company:"" };

function esc(s){
  return String(s==null?"":s)
    .replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;").replace(/'/g,"&#39;");
}
function hostOf(u){
  try{ return new URL(u).hostname.replace(/^www\\./,""); }catch(e){ return "link"; }
}

// precompute search haystack
ITEMS.forEach(it=>{ it._s = ((it.headline||"")+" "+(it.body||"")+" "+(it.company||"")).toLowerCase(); });

// build filter bar
(function buildFilters(){
  const f = document.getElementById("filters");
  const months = Array.from(new Set(ITEMS.map(i=>i.date.slice(0,7)))).sort();
  let h = '<select id="month" aria-label="Filter by month"><option value="all">All months</option>';
  months.forEach(m=>{ h+='<option value="'+m+'">'+m+'</option>'; });
  h += '</select>';

  // top companies (normalised-ish: trims) by frequency
  const cnt = {};
  ITEMS.forEach(i=>{ if(i.company && i.company.trim().length<=40){ const c=i.company.trim(); cnt[c]=(cnt[c]||0)+1; } });
  const top = Object.entries(cnt).sort((a,b)=>b[1]-a[1]).slice(0,15).map(x=>x[0]);
  top.forEach(c=>{
    h += '<button class="chip" type="button" data-co="'+esc(c)+'" aria-pressed="false">'+esc(c)+'</button>';
  });
  h += '<button class="chip clear" type="button" id="clear">Clear filters</button>';
  f.innerHTML = h;

  document.getElementById("month").addEventListener("change", e=>{ state.month=e.target.value; render(); });
  f.querySelectorAll("button[data-co]").forEach(btn=>{
    btn.addEventListener("click", ()=>{
      const c = btn.getAttribute("data-co");
      state.company = (state.company===c)? "": c;
      f.querySelectorAll("button[data-co]").forEach(b=>{
        b.setAttribute("aria-pressed", b.getAttribute("data-co")===state.company ? "true":"false");
      });
      render();
    });
  });
  document.getElementById("clear").addEventListener("click", ()=>{
    state.q=""; state.month="all"; state.company="";
    document.getElementById("q").value="";
    document.getElementById("month").value="all";
    f.querySelectorAll("button[data-co]").forEach(b=>b.setAttribute("aria-pressed","false"));
    render();
  });
})();

function match(it){
  if(state.month!=="all" && it.date.slice(0,7)!==state.month) return false;
  if(state.company && (it.company||"").trim()!==state.company) return false;
  if(state.q){
    // support multiple words, all must appear
    const words = state.q.toLowerCase().split(/\\s+/).filter(Boolean);
    for(const w of words){ if(!it._s.includes(w)) return false; }
  }
  return true;
}

function cardHTML(it){
  const idx = '<span class="idx">#'+esc(it.index)+'</span>';
  const hl = '<span class="hl">'+esc(it.headline)+'</span>';
  if(it.sparse){
    let links = "";
    if(it.urls && it.urls.length){
      links = '<a class="lbtn primary" href="'+esc(it.urls[0])+'" target="_blank" rel="noopener noreferrer">'+esc(hostOf(it.urls[0]))+' ↗</a>';
    }
    return '<div class="card compact">'+idx+hl+links+'</div>';
  }
  let pills = "";
  if(it.company) pills += '<span class="pill co">'+esc(it.company)+'</span>';
  if(it.hn) pills += '<span class="pill hn">HN</span>';
  let body = "";
  if(it.body && it.body.trim()){
    body = '<details><summary>Read more</summary><div class="body">'+esc(it.body)+'</div></details>';
  }
  let links = "";
  if(it.urls && it.urls.length){
    links = '<div class="links">';
    it.urls.forEach((u,i)=>{
      links += '<a class="lbtn '+(i===0?"primary":"")+'" href="'+esc(u)+'" target="_blank" rel="noopener noreferrer">'+esc(hostOf(u))+(i===0?" ↗":"")+'</a>';
    });
    links += '</div>';
  }
  const summary = (it.summary && it.summary.trim() && it.summary.trim()!==it.headline.trim())
    ? '<p class="summary">'+esc(it.summary)+'</p>' : "";
  return '<article class="card"><div class="row1">'+idx+hl+pills+'</div>'+summary+body+links+'</article>';
}

let rafPending=false;
function render(){
  if(rafPending) return;
  rafPending=true;
  requestAnimationFrame(()=>{
    rafPending=false;
    doRender();
  });
}
function doRender(){
  const vis = ITEMS.filter(match);
  document.getElementById("count").textContent = vis.length + " / " + ITEMS.length + " items";
  const main = document.getElementById("main");
  if(!vis.length){ main.innerHTML = '<div class="empty">No items match your filters.</div>'; return; }

  // group by date desc
  const byDate = {};
  vis.forEach(it=>{ (byDate[it.date]=byDate[it.date]||[]).push(it); });
  const dates = Object.keys(byDate).sort().reverse();
  let h = "";
  for(const d of dates){
    const list = byDate[d].slice().sort((a,b)=>a.index-b.index);
    h += '<section class="day"><h2 class="day-head">'+esc(d)+'<span class="dc">— '+list.length+' item'+(list.length!==1?"s":"")+'</span>';
    h += '</h2>';
    if(NOTES[d]){
      h += '<details class="notes-wrap"><summary>Day notes</summary><div class="notes">'+esc(NOTES[d])+'</div></details>';
    }
    for(const it of list){ h += cardHTML(it); }
    h += '</section>';
  }
  main.innerHTML = h;
}

// debounced search
let st=null;
document.getElementById("q").addEventListener("input", e=>{
  const v=e.target.value;
  clearTimeout(st);
  st=setTimeout(()=>{ state.q=v; render(); },120);
});

render();
</script>
</body>
</html>
"""

out = HTML.replace("__ITEMS__", DATA).replace("__NOTES__", NOTES)
path = os.path.join(HERE, "index.html")
open(path, "w", encoding="utf-8").write(out)
print("wrote", path, len(out.encode("utf-8")), "bytes,", len(items), "items")
