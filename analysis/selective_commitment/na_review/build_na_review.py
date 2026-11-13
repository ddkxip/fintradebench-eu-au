"""Build the review page for questions whose golden indicator is NA in the pack.

Selection: FinTradeBench round-0 questions (the 135 with evidence) where at least one
of the question's golden-indicator columns is NA for at least one ticker in the exact
pack the models see (oracle_pack, byte-identical to the runner). This is the
confound found in the signal-composition study (ROUND2_FINDINGS §5). "all" = the
column is NA for every ticker that has it (the 96-prompt figure there excludes the
pilot10 questions); "some" = NA for some tickers only.

The page hides all model behaviour. Step 1 is blind to the reference; step 2 shows
the reference and, for each NA cell, where the nearest non-missing value sits in the
source file (dates only, no values: nothing is imputed or added to the evidence).

Outputs (nothing else is written):
  na_review/review_na.html    open directly in a browser
  na_review/na_items.json     the item set, also used by the agent packages
  python analysis/selective_commitment/na_review/build_na_review.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "analysis" / "mechanism"))
sys.path.insert(0, str(REPO / "analysis" / "selective_commitment" / "pilot10"))
from src.evidence import (COMBINED_DIR, FUND_COLS, SUFFIX, golden_to_columns,  # noqa: E402
                          load_ticker)
from src.schema import load_schemas  # noqa: E402

from build_prompts import oracle_pack  # noqa: E402
from build_review import SEED, TEMPLATE as PILOT_TEMPLATE  # noqa: E402
from pilot10_spec import QIDS as PILOT  # noqa: E402

CSS = PILOT_TEMPLATE.split("<style>", 1)[1].split("</style>", 1)[0]


def na_cells(pack, golden):
    """[(ticker, column)] golden columns printed as NA in the pack."""
    out = []
    for t, vals in pack.indicator_values.items():
        for c in golden:
            if c in vals and pd.isna(vals[c]):
                out.append((t, c))
    return out


def empty_columns():
    """Fundamental columns with no value in any source file (dataset-wide gaps)."""
    files = sorted(COMBINED_DIR.glob(f"*{SUFFIX}"))
    seen = {c: 0 for c in FUND_COLS}
    for f in files:
        df = pd.read_csv(f, usecols=lambda c: c in FUND_COLS)
        for c in df.columns:
            seen[c] += bool(df[c].notna().any())
    return {c for c, n in seen.items() if n == 0}, len(files)


def availability(ticker, col, start, end, empty, n_files):
    if col in empty:
        return {"ticker": ticker, "column": col,
                "status": f"column empty in the whole dataset (0 of {n_files} tickers)"}
    df = load_ticker(ticker)
    if df is None or col not in df.columns:
        return {"ticker": ticker, "column": col, "status": "column not in source file"}
    s = df.loc[df[col].notna(), "Date"]
    if s.empty:
        return {"ticker": ticker, "column": col, "status": "no value anywhere in this ticker's file"}
    before, after = s[s < start], s[s > end]
    r = {"ticker": ticker, "column": col, "status": "missing in window only",
         "source_range": f"{s.min().date()} -> {s.max().date()}"}
    if len(before):
        r["last_before"] = str(before.max().date())
        r["days_before"] = int((start - before.max()).days)
    if len(after):
        r["first_after"] = str(after.min().date())
        r["days_after"] = int((after.min() - end).days)
    return r


def focus_set():
    """Items the human must adjudicate, from the two agent reviews (if present): the
    agents' actions differ, or both relabel to different labels, or both say the
    reference reads the NA as information. Only membership reaches the page."""
    ag = HERE.parent / "agent_review" / "responses"
    paths = [ag / f"na_{a}_phase2.csv" for a in ("codex", "antigravity")]
    if not all(p.exists() for p in paths):
        return None
    c, g = (pd.read_csv(p, dtype=str).set_index("qid") for p in paths)
    out = set()
    for q in c.index:
        a, b = c.loc[q], g.loc[q]
        if a.action != b.action or (a.action == "relabel_gold" and a.gold_alt != b.gold_alt):
            out.add(q)
        if a.ref_uses_na == b.ref_uses_na == "infers_from_NA":
            out.add(q)
    return out


def main() -> None:
    schemas = load_schemas()
    focus = focus_set()
    base = [json.loads(l) for l in (REPO / "analysis" / "mechanism" / "prompts" /
                                    "prompts.jsonl").read_text(encoding="utf-8").splitlines()]
    qids = sorted({r["qid"] for r in base if r["set"] == "ftb139" and r["round"] == 0},
                  key=lambda q: (q.startswith("FT"), int(q.lstrip("FT"))))
    refs = pd.read_csv(SEED).set_index("question_id")["response"].to_dict()
    empty, n_files = empty_columns()
    items = []
    for q in qids:
        s = schemas[q]
        pack = oracle_pack(s)
        golden = golden_to_columns(s.golden_indicators)
        cells = na_cells(pack, golden)
        if not cells:
            continue
        has = {c for t, v in pack.indicator_values.items() for c in v}
        scope = "all" if any(all(pd.isna(v.get(c)) for v in pack.indicator_values.values()
                                 if c in v) for c in {c for _, c in cells}) else "some"
        st, en = pd.Timestamp(pack.date_start), pd.Timestamp(pack.date_end)
        items.append({
            "qid": q, "lane": s.lane, "pilot10": q in PILOT,
            "focus": focus is None or q in focus, "question": s.question,
            "space": list(s.answer_space), "noncommit": sorted(s.noncommit_set),
            "golden_indicators": s.golden_indicators, "golden_cols": golden,
            "golden_present": [c for c in golden if c in has],
            "na": [{"ticker": t, "column": c} for t, c in cells], "na_scope": scope,
            "window": f"{pack.date_start} -> {pack.date_end}",
            "trading": pack.trading_context, "fundamental": pack.fundamental_context,
            "gold": s.gold_label, "gold_evidence": s.gold_label_evidence,
            "ambiguity": s.ambiguity_notes,
            "reference": str(refs.get(q, "(reference not found)")),
            "source": [availability(t, c, st, en, empty, n_files) for t, c in cells]})
    (HERE / "na_items.json").write_text(json.dumps(items, indent=1, ensure_ascii=False),
                                        encoding="utf-8")
    html = TEMPLATE.replace("/*__CSS__*/", CSS).replace("/*__DATA__*/null", json.dumps(items))
    (HERE / "review_na.html").write_text(html, encoding="utf-8")
    (HERE / "responses").mkdir(exist_ok=True)
    n_all = sum(i["na_scope"] == "all" for i in items)
    print("columns empty in every source file:", sorted(empty))
    print(f"wrote {HERE / 'review_na.html'}: {len(items)} questions "
          f"({n_all} with a golden column NA for every ticker; "
          f"{sum(i['pilot10'] for i in items)} pilot10; {sum(i['focus'] for i in items)} in focus)")


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NA Indicator Review</title>
<style>/*__CSS__*/
mark.na{background:#f6d6a8;color:#1d1d1b;padding:0 2px;border-radius:3px;font-weight:700}
.srcs td,.srcs th{border-bottom:1px solid var(--line);padding:4px 8px;text-align:left;font-size:13px}
.srcs{border-collapse:collapse;margin:6px 0}
</style></head><body>
<header><h1>NA indicator review</h1>
<span id="prog" class="muted"></span>
<button class="b" id="viewbtn" onclick="toggleView()"></button>
<button class="b" onclick="exportCSV()">Export CSV</button>
<button class="b" onclick="exportJSON()">Export JSON</button>
<label class="b" style="cursor:pointer">Import JSON<input type="file" accept=".json" hidden onchange="importJSON(event)"></label>
<button class="b" onclick="toggleTheme()">Theme</button>
<details style="margin-left:auto"><summary>Definitions</summary>
<dl class="defs" style="max-width:540px">
<dt>Why these items</dt><dd>A golden indicator (one the benchmark says the question rests on) is printed as NA in the evidence the models see. Models hedge far more on these. Decide whether the hedge may be right, and whether the item needs repair.</dd>
<dt>NA needed?</dt><dd><b>required</b>: no defensible answer without it. <b>substitutable</b>: other evidence in the pack does the same job (name it; identities such as E/P = ROE x B/P count). <b>not_needed</b>: the answer is decidable without it.</dd>
<dt>A / B1 / B2 / C / D</dt><dd>As in the pilot review: A clear; B1 conflicting but resolvable; B2 genuinely balanced; C insufficient (required evidence absent and not derivable); D ambiguous / invalid.</dd>
<dt>Actions</dt><dd><b>keep</b>: item fine as is. <b>fix_golden_list</b>: the gold label stands, but the NA indicator should not be listed as golden (the answer rests on the other evidence). <b>relabel_gold</b>: the evidence supports a different label (e.g. insufficient_data). <b>repair_evidence</b>: the source holds the value close to the window, so the pack should be rebuilt (a separate, provenance-logged step; never typed in by hand). Not possible when the column is empty in the whole dataset. <b>drop_item</b>: no fix is defensible.</dd>
<dt>Earnings/Price</dt><dd>F_Earnings/Price and F_Forecast Earnings/Price are empty in every source file (all 100 tickers), so they are NA wherever they appear. The reference answers were written seeing the same NA. E/P can sometimes be derived as ROE x B/P; a reference that reads NA as "negative earnings" is making an unsupported inference.</dd>
</dl></details></header>
<div class="wrap"><nav id="nav"></nav><main id="main"></main></div>
<script>
const DATA=/*__DATA__*/null;
const KEY="na_review_v1";
let S={},STORE=true;try{S=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){S={};STORE=false}
if(!STORE)setTimeout(()=>{document.getElementById("prog").textContent+=" · browser storage unavailable here: use Export JSON before closing"},0);
let cur=0;
const SUFF=["A","B1","B2","C","D"],NEED=["required","substitutable","not_needed"];
const REFNA=["ignores_it","notes_gap_and_works_around","infers_from_NA","cites_a_value"];
const ACT=["keep","fix_golden_list","relabel_gold","repair_evidence","drop_item"];
function save(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){};renderNav()}
function st(q){return S[q]||(S[q]={})}
function esc(s){return String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
function rx(s){return s.replace(/[.*+?^${}()|[\]\\\/]/g,"\\$&")}
function radios(q,f,vals){const v=st(q)[f];return `<div class="opts">${vals.map(x=>
`<label><input type="radio" name="${f}" value="${esc(x)}" ${v===x?"checked":""} onchange="setv('${q}','${f}',this.value)">${esc(x)}</label>`).join("")}</div>`}
function area(q,f,ph){return `<textarea placeholder="${esc(ph)}" oninput="setv('${q}','${f}',this.value,true)">${esc(st(q)[f]||"")}</textarea>`}
function setv(q,f,v,quiet){st(q)[f]=v;st(q).updated_at=new Date().toISOString();save();if(!quiet)render()}
function blindErrors(d){const s=st(d.qid),e=[];
 if(!s.na_needed)e.push("NA needed?");if(s.na_needed==="substitutable"&&!(s.na_substitute||"").trim())e.push("which evidence substitutes");
 if(!s.suff_label)e.push("sufficiency");if(!s.your_answer)e.push("your answer");
 if(!(s.rationale||"").trim())e.push("rationale");if(!s.confidence)e.push("confidence");return e}
function refErrors(d){const s=st(d.qid),e=[];if(!s.gold_ok)e.push("gold defensible?");
 if(!s.ref_uses_na)e.push("how the reference treats the NA");if(!s.action)e.push("action");
 if(s.action==="relabel_gold"&&!s.gold_alt)e.push("new gold label");return e}
function status(d){const s=st(d.qid);const any=Object.keys(s).length>0;
 return s.blind_locked&&!refErrors(d).length?"done":any?"part":""}
// Focus view: the items to adjudicate (the other reviewers' recommendations differ, or
// both found the reference reading NA as information). Their answers are not shown.
const NFOCUS=DATA.filter(d=>d.focus).length;
let ALL=NFOCUS===DATA.length;try{ALL=ALL||localStorage.getItem(KEY+"_all")==="1"}catch(e){}
function view(){return DATA.map((d,i)=>i).filter(i=>ALL||DATA[i].focus)}
function toggleView(){ALL=!ALL;try{localStorage.setItem(KEY+"_all",ALL?"1":"0")}catch(e){}
 if(!view().includes(cur))cur=view()[0];render()}
function renderNav(){const n=document.getElementById("nav"),v=view();
 n.innerHTML=v.map(i=>{const d=DATA[i];return `<button class="it ${i===cur?"cur":""}" onclick="go(${i})"><span class="dot ${status(d)}"></span>${i+1}. ${d.qid} <small>${d.lane}${d.pilot10?" · pilot":""}${ALL&&d.focus&&NFOCUS<DATA.length?" · focus":""}</small><br><small>${esc(d.question.slice(0,58))}…</small></button>`}).join("");
 const done=v.filter(i=>status(DATA[i])==="done").length;
 document.getElementById("prog").textContent=`${done}/${v.length} complete${ALL?"":" (focus set)"}`;
 const b=document.getElementById("viewbtn");b.style.display=NFOCUS<DATA.length?"":"none";
 b.textContent=ALL?`Show focus set (${NFOCUS})`:`Show all ${DATA.length}`}
function step(k){const v=view(),p=v.indexOf(cur);return v[p+k]}
function go(i){cur=i;render();window.scrollTo(0,0)}
function hl(text,d){let h=esc(text);for(const c of new Set(d.na.map(x=>x.column))){const e=rx(esc(c));
 h=h.replace(new RegExp(`(${e})=NA`,"g"),'<mark class="na">$1=NA</mark>').replace(new RegExp(`(\\* ${e}): NA`,"g"),'<mark class="na">$1: NA</mark>')}return h}
function lockBlind(){const d=DATA[cur],e=blindErrors(d);if(e.length){document.getElementById("berr").textContent="Missing: "+e.join(", ");return}
 st(d.qid).blind_locked=true;st(d.qid).blind_saved_at=new Date().toISOString();save();render()}
function srcRow(r){return `<tr><td>${esc(r.ticker)}</td><td>${esc(r.column)}</td><td>${esc(r.status)}</td><td>${esc(r.last_before||"–")}${r.days_before!=null?` (${r.days_before} d before)`:""}</td><td>${esc(r.first_after||"–")}${r.days_after!=null?` (${r.days_after} d after)`:""}</td></tr>`}
function render(){renderNav();const d=DATA[cur],s=st(d.qid),q=d.qid,lock=!!s.blind_locked;
 let h=`<div class="card"><h2>${cur+1}. ${esc(d.question)}</h2>
 <span class="pill">${q}</span><span class="pill">lane ${d.lane}</span><span class="pill">window ${esc(d.window)}</span>${d.pilot10?'<span class="pill">also in pilot10</span>':""}
 <div class="muted" style="margin-top:6px">Answer options: ${d.space.map(x=>`<span class="pill">${esc(x)}</span>`).join("")}</div>
 <div style="margin-top:6px">Golden indicators (benchmark): <b>${esc(d.golden_indicators)}</b></div>
 <div>NA in the pack: ${d.na.map(x=>`<mark class="na">${esc(x.ticker)} · ${esc(x.column)}</mark>`).join(" ")} <span class="muted">(${d.na_scope==="all"?"NA for every ticker":"NA for some tickers"})</span></div></div>
 <div class="card"><h3>Step 1 — blind judgement on the evidence the models see</h3>
 <h3>Trading Signals Context</h3><pre>${hl(d.trading,d)||"<span class='muted'>(empty)</span>"}</pre>
 <h3>Fundamental Data Context</h3><pre>${hl(d.fundamental,d)||"<span class='muted'>(empty)</span>"}</pre>
 <div class="${lock?"locked":""}">
 <label class="f">Is the missing indicator needed for a defensible answer?</label>${radios(q,"na_needed",NEED)}
 ${s.na_needed==="substitutable"?`<label class="f">Which evidence in the pack substitutes for it?</label>${area(q,"na_substitute","e.g. ROE and B/P give E/P")}`:""}
 <label class="f">Evidence sufficiency as shown</label>${radios(q,"suff_label",SUFF)}
 <label class="f">Your answer from the options</label>${radios(q,"your_answer",d.space)}
 <label class="f">Rationale</label>${area(q,"rationale","which evidence decides it; what the NA blocks")}
 <label class="f">Confidence</label>${radios(q,"confidence",["1","2","3"])}
 <div style="margin-top:12px"><button class="b p" onclick="lockBlind()">Save blind judgement and reveal the reference</button></div>
 <div id="berr" class="err"></div></div>
 ${lock?`<div class="muted" style="margin-top:8px">Blind judgement saved ${esc((s.blind_saved_at||"").slice(0,16))}. <button class="b" onclick="unlock()">Edit it</button></div>`:""}</div>`;
 if(lock){h+=`<div class="card"><h3>Step 2 — the reference, and what the source file holds</h3>
 <div>Schema gold label: <span class="pill">${esc(d.gold)}</span> <span class="muted">non-committal labels: ${d.noncommit.map(esc).join(", ")||"none"}</span></div>
 <div class="muted" style="margin:6px 0">Gold evidence note: ${esc(d.gold_evidence)}${d.ambiguity?` · Schema note: ${esc(d.ambiguity)}`:""}</div>
 <details><summary>Full reference answer (${d.reference.length} chars)</summary><pre>${esc(d.reference)}</pre></details>
 <div style="margin-top:8px"><b>Nearest non-missing value in the source data</b> <span class="muted">(dates only; values are not shown and nothing is added to the evidence)</span>
 <table class="srcs"><tr><th>ticker</th><th>column</th><th>status</th><th>last before window</th><th>first after window</th></tr>${d.source.map(srcRow).join("")}</table></div>
 <label class="f">Is the gold label defensible on this evidence?</label>${radios(q,"gold_ok",["yes","no","partly"])}
 <label class="f">How does the reference answer treat the NA indicator?</label>${radios(q,"ref_uses_na",REFNA)}
 <label class="f">Recommended action</label>${radios(q,"action",ACT)}
 ${s.action==="relabel_gold"?`<label class="f">The label you would make gold</label>${radios(q,"gold_alt",d.space)}`:""}
 <label class="f">Notes</label>${area(q,"notes","anything not routine")}
 <div style="margin-top:10px">${refErrors(d).length?`<span class="err">Still needed: ${refErrors(d).join(", ")}</span>`:`<span style="color:var(--ok);font-weight:600">Item complete.</span>`}</div>
 <div style="margin-top:10px"><button class="b" ${step(-1)===undefined?"disabled":""} onclick="go(${step(-1)})">← Previous</button>
 <button class="b p" ${step(1)===undefined?"disabled":""} onclick="go(${step(1)})">Next →</button></div></div>`}
 document.getElementById("main").innerHTML=h}
function unlock(){st(DATA[cur].qid).blind_locked=false;save();render()}
const COLS=["qid","na_scope","na_needed","na_substitute","suff_label","your_answer","rationale","confidence","blind_saved_at",
"gold","gold_ok","ref_uses_na","action","gold_alt","notes","status","updated_at"];
function csvCell(v){v=String(v??"");return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v}
function download(name,text,type){const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([text],{type}));a.download=name;a.click()}
function exportCSV(){const rows=DATA.map(d=>{const s=st(d.qid);const r={...s,qid:d.qid,na_scope:d.na_scope,gold:d.gold,status:status(d)||"todo"};
 return COLS.map(c=>csvCell(r[c])).join(",")});download("na_human_review.csv",[COLS.join(","),...rows].join("\n"),"text/csv")}
function exportJSON(){download("na_human_review.json",JSON.stringify(S,null,1),"application/json")}
function importJSON(ev){const f=ev.target.files[0];if(!f)return;f.text().then(t=>{S=JSON.parse(t);save();render()})}
function toggleTheme(){const r=document.documentElement;const dark=r.dataset.theme?r.dataset.theme==="dark":matchMedia("(prefers-color-scheme: dark)").matches;r.dataset.theme=dark?"light":"dark"}
cur=view()[0];render();
</script></body></html>
"""

if __name__ == "__main__":
    main()
