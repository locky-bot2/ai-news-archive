#!/usr/bin/env python3
"""Generate a single self-contained index.html from items.json + days.json."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
items = json.load(open(os.path.join(HERE, "items.json"), encoding="utf-8"))
days = json.load(open(os.path.join(HERE, "days.json"), encoding="utf-8"))

day_notes = {d["date"]: d.get("notes") or None for d in days}  # may be absent

# --- arXiv weekly papers (memory/arxiv-weekly/*.md) -------------------------
def load_papers():
    import glob, re
    base = os.path.join(os.path.dirname(HERE), "memory", "arxiv-weekly")
    out = []
    for path in sorted(glob.glob(os.path.join(base, "*.md"))):
        try:
            txt = open(path, encoding="utf-8").read()
        except OSError:
            continue
        mdate = re.search(r"—\s*(\d{4}-\d{2}-\d{2})", txt.splitlines()[0]) if txt else None
        run_date = mdate.group(1) if mdate else os.path.basename(path)[:10]
        week = re.search(r"ISO week\s*(\d{4}-W\d{2})", txt)
        week = week.group(1) if week else os.path.basename(path)[:-3]
        # split into numbered paper entries
        block = txt.split("## Papers", 1)[-1]
        block = re.split(r"\n## ", block)[0]
        for num, entry in enumerate(re.split(r"\n(?=\d+\.\s)", "\n" + block), 1):
            entry = entry.strip()
            if not entry or not re.match(r"^\d+\.\s", entry):
                continue
            entry = re.sub(r"^\d+\.\s+", "", entry)
            lines = entry.splitlines()
            first = lines[0].strip()
            rest = "\n".join(lines[1:]).strip()
            urls = re.findall(r"https?://[^\s)\]>]+", entry)
            aid = re.search(r"arXiv:\s*(\d{4}\.\d{4,5})", entry) or re.search(r"abs/(\d{4}\.\d{4,5})", entry)
            pub = re.search(r"published\s*(\d{4}-\d{2}-\d{2})", entry)
            title = re.sub(r"\*\*", "", first.split(" — ")[0]).strip()
            summary = first[len(first.split(" — ")[0]):].lstrip(" —").strip()
            summary = re.sub(r"arXiv:\s*\d{4}\.\d{4,5}\s*—\s*", "", summary)
            summary = re.sub(r"published\s*\d{4}-\d{2}-\d{2}\s*—\s*", "", summary).strip(" —")
            out.append({
                "date": run_date, "week": week, "index": num,
                "headline": title or first[:120],
                "arxiv": aid.group(1) if aid else None,
                "published": pub.group(1) if pub else None,
                "summary": summary or first[:200],
                "body": rest, "urls": urls or ([f"https://arxiv.org/abs/{aid.group(1)}"] if aid else []),
            })
    return out

PAPERS = load_papers()

DATA = json.dumps(items, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
NOTES = json.dumps({k: v for k, v in day_notes.items() if v}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

# --- CLI releases (cli-releases.json, written by fetch_cli_releases.py) -----
cli_path = os.path.join(HERE, "cli-releases.json")
try:
    CLI = json.load(open(cli_path, encoding="utf-8"))
except Exception:
    CLI = {"updated": None, "tools": {}, "history": []}
CLI_JSON = json.dumps(CLI, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="cache-control" content="no-cache, no-store, must-revalidate">
<meta http-equiv="pragma" content="no-cache">
<meta http-equiv="expires" content="0">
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
.fbar>summary{list-style:none;cursor:pointer;display:none}
.fbar>summary::-webkit-details-marker{display:none}
.fsum-label{font-size:13px;color:var(--text);font-weight:600}
.fsum-cur{font-size:12.5px;color:var(--dim);margin-left:auto;max-width:60%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fbar>summary::after{content:"▾";color:var(--accent);font-size:12px;margin-left:8px}
.fbar[open]>summary::after{content:"▴"}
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
  .filters{top:113px;padding:0}
  .fbar>summary{display:flex;align-items:center;gap:8px;min-height:46px;padding:0 14px;border-bottom:0}
  .fbar[open]>summary{border-bottom:1px solid var(--border)}
  .fbar:not([open]) .filters-inner{display:none}
  .fbar[open] .filters-inner{padding:10px 14px}
  .fbar:not([open])::after{display:none}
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
    <h1>AI <span class="accent">Archive</span></h1>
    <nav class="tabs" role="tablist">
      <button class="tab" role="tab" id="tab-news" data-tab="news" aria-selected="true">AI News</button>
      <button class="tab" role="tab" id="tab-papers" data-tab="papers" aria-selected="false">arXiv Papers</button>
      <button class="tab" role="tab" id="tab-claude" data-tab="claude" aria-selected="false">Claude Code</button>
      <button class="tab" role="tab" id="tab-opencode" data-tab="opencode" aria-selected="false">OpenCode</button>
    </nav>
    <span class="count" id="count"></span>
    <div class="search">
      <input id="q" type="search" placeholder="Search headlines, body, company…" aria-label="Search news" autocomplete="off">
    </div>
  </div>
</header>

<nav class="filters" aria-label="Filters">
  <details class="fbar" id="news-fbar">
    <summary><span class="fsum-label">Filters</span><span class="fsum-cur" id="news-cur"></span></summary>
    <div class="filters-inner" id="filters"></div>
  </details>
</nav>

<nav class="filters" id="paper-filters" aria-label="Paper filters" hidden>
  <details class="fbar" id="paper-fbar">
    <summary><span class="fsum-label">Filters</span><span class="fsum-cur" id="paper-cur"></span></summary>
    <div class="filters-inner" id="pfilters"></div>
  </details>
</nav>

<main id="main"><div class="empty">Loading…</div></main>

<script>
const ITEMS = __ITEMS__;
const NOTES = __NOTES__;
const PAPERS = __PAPERS__;
const CLI = __CLI__;

const state = { q:"", month:"all", company:"", tab:"news", pweek:"all" };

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
PAPERS.forEach(p=>{ p._s = ((p.headline||"")+" "+(p.summary||"")+" "+(p.body||"")+" "+(p.arxiv||"")).toLowerCase(); });

// collapsible filter bars: only collapsible on narrow screens
const isNarrow = ()=> window.matchMedia('(max-width:520px)').matches;
function setupBar(detailsEl, curEl, idleText){
  if(!detailsEl) return;
  const sync = ()=>{
    if(!isNarrow()){ detailsEl.open = true; if(curEl) curEl.textContent=''; if(idleText) idleText.hidden = true; return; }
    detailsEl.open = false;
    if(curEl) curEl.textContent = '';
    if(idleText) idleText.hidden = false;
  };
  // start collapsed on mobile
  detailsEl.open = !isNarrow();
  let mql = window.matchMedia('(max-width:520px)');
  (mql.addEventListener ? mql.addEventListener.bind(mql,'change') : mql.addListener.bind(mql))(sync);
  // closing after a selection on mobile keeps content visible
  detailsEl.addEventListener('toggle', ()=>{});
}
function paintSummary(curEl, parts){
  if(!curEl) return;
  const active = parts.filter(Boolean);
  curEl.textContent = active.length ? active.join(' · ') : '';
}

// tabs
(function buildTabs(){
  const tabs = document.querySelectorAll('.tab');
  tabs.forEach(t=>{
    t.addEventListener('click', ()=>{
      state.tab = t.getAttribute('data-tab');
      tabs.forEach(x=>x.setAttribute('aria-selected', x===t ? 'true':'false'));
      document.getElementById('news-fbar').closest('nav').hidden = (state.tab!=='news');
      document.getElementById('paper-filters').hidden = (state.tab!=='papers');
      document.getElementById('q').placeholder = state.tab==='news'
        ? 'Search headlines, body, company…'
        : (state.tab==='papers' ? 'Search papers, arXiv ID, summary…'
                                : 'Search CLI version, release notes…');
      render();
    });
  });
})();

// paper week filter
(function buildPaperFilters(){
  const f = document.getElementById('pfilters');
  const weeks = Array.from(new Set(PAPERS.map(p=>p.week))).sort().reverse();
  let h = '<select id="pweek" aria-label="Filter by week"><option value="all">All weeks</option>';
  weeks.forEach(w=>{ h += '<option value="'+esc(w)+'">'+esc(w)+'</option>'; });
  h += '</select><span class="pill co" style="align-self:center">LLM Fine-Tuning</span>';
  f.innerHTML = h;
  document.getElementById('pweek').addEventListener('change', e=>{
    state.pweek=e.target.value;
    paintSummary(document.getElementById('paper-cur'), state.pweek==='all'?[]:[state.pweek]);
    if(isNarrow()){ const d=document.getElementById('paper-fbar'); if(d) d.open=false; }
    render();
  });
})();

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

  function paintNews(){
    const parts=[];
    if(state.month!=="all") parts.push(state.month);
    if(state.company) parts.push(state.company);
    if(state.q) parts.push('"'+state.q+'"');
    paintSummary(document.getElementById('news-cur'), parts);
  }
  window.__paintNews = paintNews;
  document.getElementById("month").addEventListener("change", e=>{ state.month=e.target.value; paintNews(); render(); });
  f.querySelectorAll("button[data-co]").forEach(btn=>{
    btn.addEventListener("click", ()=>{
      const c = btn.getAttribute("data-co");
      state.company = (state.company===c)? "": c;
      f.querySelectorAll("button[data-co]").forEach(b=>{
        b.setAttribute("aria-pressed", b.getAttribute("data-co")===state.company ? "true":"false");
      });
      paintNews();
      // on mobile, close the bar after picking a company so it stops covering content
      if(isNarrow()){ const d=document.getElementById('news-fbar'); if(d) d.open=false; }
      render();
    });
  });
  document.getElementById("clear").addEventListener("click", ()=>{
    state.q=""; state.month="all"; state.company="";
    document.getElementById("q").value="";
    document.getElementById("month").value="all";
    f.querySelectorAll("button[data-co]").forEach(b=>b.setAttribute("aria-pressed","false"));
    paintNews();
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

function paperCardHTML(p){
  let pills = '';
  if(p.arxiv) pills += '<span class="pill co">arXiv:'+esc(p.arxiv)+'</span>';
  if(p.published) pills += '<span class="pill">'+esc(p.published)+'</span>';
  const sum = p.summary ? '<p class="summary">'+esc(p.summary)+'</p>' : '';
  const body = (p.body && p.body.trim()) ? '<details><summary>Notes</summary><div class="body">'+esc(p.body)+'</div></details>' : '';
  let links = '';
  if(p.urls && p.urls.length){
    links = '<div class="links">';
    p.urls.forEach((u,i)=>{
      links += '<a class="lbtn '+(i===0?'primary':'')+'" href="'+esc(u)+'" target="_blank" rel="noopener noreferrer">'+esc(hostOf(u))+(i===0?' ↗':'')+'</a>';
    });
    links += '</div>';
  }
  return '<article class="card"><div class="row1"><span class="idx">#'+esc(p.index)+'</span><span class="hl">'+esc(p.headline)+'</span>'+pills+'</div>'+sum+body+links+'</article>';
}

function renderPapers(){
  const main = document.getElementById('main');
  const vis = PAPERS.filter(p=> state.pweek==='all' || p.week===state.pweek).filter(p=>{
    if(!state.q) return true;
    return state.q.toLowerCase().split(/\s+/).filter(Boolean).every(w=>p._s.includes(w));
  });
  document.getElementById('count').textContent = vis.length + ' / ' + PAPERS.length + ' papers';
  if(!PAPERS.length){
    main.innerHTML = '<div class="empty"><strong>The arXiv tab is wired up and waiting.</strong><br><br>No weekly digest has been captured yet. The LLM Fine-Tuning digest runs Saturdays at 08:00 (Asia/Taipei) and now writes to <code>memory/arxiv-weekly/</code> before publishing, so the first batch lands here automatically.</div>';
    return;
  }
  if(!vis.length){ main.innerHTML = '<div class="empty">No papers match your filters.</div>'; return; }
  const byWeek = {};
  vis.forEach(p=>{ (byWeek[p.week]=byWeek[p.week]||[]).push(p); });
  let h = '';
  Object.keys(byWeek).sort().reverse().forEach(w=>{
    const list = byWeek[w].slice().sort((a,b)=>a.index-b.index);
    h += '<section class="day"><h2 class="day-head">'+esc(w)+'<span class="dc">— '+list.length+' paper'+(list.length!==1?'s':'')+' · run '+esc(list[0].date)+'</span></h2>';
    list.forEach(p=>{ h += paperCardHTML(p); });
    h += '</section>';
  });
  main.innerHTML = h;
}

function fmtDate(s){
  if(!s) return '';
  const d = String(s).slice(0,10);
  return d;
}
function cliCardHTML(r){
  const pills = [];
  pills.push('<span class="pill co">'+esc(r.version)+'</span>');
  if(r.published) pills.push('<span class="pill">'+esc(fmtDate(r.published))+'</span>');
  if(r.current) pills.push('<span class="pill hn">latest</span>');
  let hl = '';
  (r.highlights||[]).forEach(x=>{ hl += '<div>• '+esc(x)+'</div>'; });
  const notes = r.notes && r.notes.trim()
    ? '<details><summary>Full release notes</summary><div class="body">'+esc(r.notes)+'</div></details>'
    : '';
  const links = r.url
    ? '<div class="links"><a class="lbtn primary" href="'+esc(r.url)+'" target="_blank" rel="noopener noreferrer">release notes ↗</a></div>'
    : '';
  return '<article class="card"><div class="row1"><span class="hl">'+esc(r.version)+'</span>'+pills.join('')+'</div>'
    + (hl ? '<div class="summary">'+hl+'</div>' : '')
    + notes + links + '</article>';
}
function renderTool(toolKey){
  const main = document.getElementById('main');
  const tools = CLI.tools || {};
  const t = tools[toolKey];
  if(!t){
    main.innerHTML = '<div class="empty"><strong>No '+esc(toolKey)+' release data yet.</strong><br><br>Run <code>python3 fetch_cli_releases.py</code> to populate it — the 08:30 daily job does this automatically.</div>';
    document.getElementById('count').textContent = '0 releases';
    return;
  }
  // header: the current release, at a glance
  let h = '<div class="card" style="margin-bottom:18px"><div class="row1"><span class="hl">Latest</span>'
    + '<span class="pill co">'+esc(t.latest||'?')+'</span>'
    + (t.latest_published ? '<span class="pill">'+esc(fmtDate(t.latest_published))+'</span>' : '')
    + (t.previous ? '<span class="pill">prev '+esc(t.previous)+'</span>' : '')
    + '<span class="pill">checked '+esc((CLI.updated||'').slice(0,16).replace('T',' '))+' UTC</span></div>'
    + '<div class="summary">'+(t.install ? '<code>'+esc(t.install)+'</code> ' : '')
    + (t.url ? ' · <a class="lbtn" href="'+esc(t.url)+'" target="_blank" rel="noopener noreferrer">repo ↗</a>' : '')
    + (t.changelog_url ? ' · <a class="lbtn" href="'+esc(t.changelog_url)+'" target="_blank" rel="noopener noreferrer">changelog ↗</a>' : '')
    + '</div></div>';

  let rels = (t.releases||[]).slice();
  const total = rels.length;
  if(state.q){
    const words = state.q.toLowerCase().split(/\s+/).filter(Boolean);
    rels = rels.filter(r=>{
      const hay = ((r.version||'')+' '+(r.notes||'')+' '+((r.highlights||[]).join(' '))).toLowerCase();
      return words.every(w=>hay.includes(w));
    });
  }
  document.getElementById('count').textContent = rels.length + ' / ' + total + ' releases';
  if(!rels.length){
    main.innerHTML = h + '<div class="empty">No releases match your search.</div>';
    return;
  }
  h += '<section class="day"><h2 class="day-head">'+esc(t.name||toolKey)
    + '<span class="dc">— '+rels.length+' release'+(rels.length!==1?'s':'')+'</span></h2>';
  rels.forEach(r=>{ h += cliCardHTML(r); });
  h += '</section>';
  main.innerHTML = h;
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
  if(state.tab==='claude'){ renderTool('claude-code'); return; }
  if(state.tab==='opencode'){ renderTool('opencode'); return; }
  if(state.tab==='papers'){ renderPapers(); return; }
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
  st=setTimeout(()=>{
    state.q=v; render();
    const parts=[];
    if(state.month!=="all") parts.push(state.month);
    if(state.company) parts.push(state.company);
    if(state.q) parts.push('"'+state.q+'"');
    paintSummary(document.getElementById('news-cur'), parts);
  },120);
});

render();
</script>
</body>
</html>
"""

out = HTML.replace("__ITEMS__", DATA).replace("__NOTES__", NOTES).replace("__CLI__", CLI_JSON).replace("__PAPERS__", json.dumps(PAPERS, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
path = os.path.join(HERE, "index.html")
open(path, "w", encoding="utf-8").write(out)
print("wrote", path, len(out.encode("utf-8")), "bytes,", len(items), "items,", len(PAPERS), "papers")
