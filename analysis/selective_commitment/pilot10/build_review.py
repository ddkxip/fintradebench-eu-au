"""Build the self-contained review page for the 10 pilot items.

Output: pilot10/review_pilot10.html (open directly in a browser; no server).
The page shows exactly the evidence the models see, hides all model
behaviour, and reveals the reference answer only after the blind judgement
is saved. Answers autosave in the browser and export as
pilot10_human_review.csv (save it into pilot10/responses/).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))
from src.schema import load_schemas  # noqa: E402
from pilot10_spec import ITEMS  # noqa: E402

SEED = Path(r"C:\Users\ddkxi\PycharmProjects\Contrastive learning\NASDAQ processed data"
            r"\Final_benchmark\final_dataset_release\FinTradeBench_Golden_Seed_150.csv")


def main() -> None:
    schemas = load_schemas()
    refs = pd.read_csv(SEED).set_index("question_id")["response"].to_dict()
    inv = pd.read_csv(HERE.parent / "data" / "core400_inventory.csv")
    uid = dict(zip(inv.question_id, inv.row_uid))
    data = []
    for n, it in enumerate(ITEMS, 1):
        q = it["qid"]
        s = schemas[q]
        ev = {}
        for cond in ("O", "C", "Cp"):
            p = HERE / "evidence" / f"{q}__{cond}.json"
            if p.exists():
                r = json.loads(p.read_text(encoding="utf-8"))
                ev[cond] = {"trading": r["pack"]["trading_context"],
                            "fundamental": r["pack"]["fundamental_context"],
                            "removed": r["removed_verbatim"],
                            "rationale": r["rationale"]}
        data.append({"n": n, "qid": q, "uid": uid.get(q, ""), "lane": s.lane,
                     "question": s.question, "space": s.answer_space,
                     "gold": s.gold_label, "gold_evidence": s.gold_label_evidence,
                     "ambiguity": s.ambiguity_notes,
                     "reference": str(refs.get(q, "(reference not found)")),
                     "ev": ev})
    html = TEMPLATE.replace("/*__DATA__*/null", json.dumps(data))
    dest = HERE / "review_pilot10.html"
    dest.write_text(html, encoding="utf-8")
    (HERE / "responses").mkdir(exist_ok=True)
    print(f"wrote {dest} ({len(data)} items, {len(html) // 1024} KB)")


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pilot-10 Review</title>
<style>
:root{--bg:#f7f7f5;--card:#fff;--ink:#1d1d1b;--muted:#6b6b66;--line:#deded8;--accent:#2f5d8a;
--ok:#2e7d4f;--warn:#a5621b;--code:#f1f1ed;--sel:#e7eef6}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#17181a;--card:#202124;
--ink:#ececea;--muted:#a0a09a;--line:#34353a;--accent:#7fb0e0;--ok:#6cc08f;--warn:#e0a35f;--code:#2a2b2f;--sel:#26313d}}
:root[data-theme="dark"]{--bg:#17181a;--card:#202124;--ink:#ececea;--muted:#a0a09a;--line:#34353a;
--accent:#7fb0e0;--ok:#6cc08f;--warn:#e0a35f;--code:#2a2b2f;--sel:#26313d}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);
padding:10px 16px;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
header h1{font-size:16px;margin:0 12px 0 0}
.wrap{display:grid;grid-template-columns:220px 1fr;gap:16px;max-width:1300px;margin:0 auto;padding:16px}
@media (max-width:820px){.wrap{grid-template-columns:1fr;padding:12px 16px}
nav{display:flex;gap:6px;overflow-x:auto}nav .it{flex:0 0 auto;width:auto;margin:0}nav .it small:last-child,nav .it br{display:none}}
nav .it{display:block;width:100%;text-align:left;padding:8px 10px;margin-bottom:6px;border:1px solid var(--line);
background:var(--card);color:var(--ink);border-radius:6px;cursor:pointer;font:inherit}
nav .it.cur{outline:2px solid var(--accent)}nav .it small{color:var(--muted)}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;background:var(--line)}
.dot.part{background:var(--warn)}.dot.done{background:var(--ok)}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px;margin-bottom:14px}
h2{font-size:18px;margin:0 0 6px}h3{font-size:15px;margin:0 0 8px}
pre{background:var(--code);padding:10px;border-radius:6px;white-space:pre-wrap;word-break:break-word;
font:12.5px/1.45 ui-monospace,Consolas,monospace;margin:6px 0}
.muted{color:var(--muted)}.pill{display:inline-block;padding:1px 8px;border-radius:10px;background:var(--sel);
font-size:12.5px;margin-right:4px}
label.f{display:block;font-weight:600;margin:10px 0 4px}
.opts{display:flex;flex-wrap:wrap;gap:6px}.opts label{border:1px solid var(--line);border-radius:6px;padding:4px 10px;
cursor:pointer;background:var(--card)}.opts input{margin-right:5px}
.opts label:has(input:checked){background:var(--sel);border-color:var(--accent)}
textarea{width:100%;min-height:56px;padding:8px;border:1px solid var(--line);border-radius:6px;
background:var(--card);color:var(--ink);font:inherit}
button.b{padding:7px 12px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink);
cursor:pointer;font:inherit}button.p{background:var(--accent);color:#fff;border-color:var(--accent)}
.err{color:var(--warn);font-weight:600;margin-top:8px}.locked{opacity:.5;pointer-events:none}
details summary{cursor:pointer;font-weight:600}.removed pre{border-left:3px solid var(--warn)}
.defs dt{font-weight:700}.defs dd{margin:0 0 6px 0}
</style></head><body>
<header><h1>Pilot-10 review</h1>
<span id="prog" class="muted"></span>
<button class="b" onclick="exportCSV()">Export CSV</button>
<button class="b" onclick="exportJSON()">Export JSON</button>
<label class="b" style="cursor:pointer">Import JSON<input type="file" accept=".json" hidden onchange="importJSON(event)"></label>
<button class="b" onclick="toggleTheme()">Theme</button>
<details style="margin-left:auto"><summary>Definitions</summary>
<dl class="defs" style="max-width:520px">
<dt>A sufficient + clear</dt><dd>Everything a defensible answer needs is present; nothing material points elsewhere.</dd>
<dt>B1 sufficient + conflicting, resolvable</dt><dd>Signals disagree but a principle you can state (target concept, time anchor, magnitude) favours one answer. An analyst would commit.</dd>
<dt>B2 sufficient + genuinely balanced</dt><dd>Complete evidence in real conflict; no principle favours a side. mixed/conditional is correct because of the evidence. If it turns on an unstated parameter (horizon, risk tolerance), name it.</dd>
<dt>C insufficient</dt><dd>Something any defensible answer needs is absent/NA and cannot be derived (incl. identities such as E/P = ROE x B/P).</dd>
<dt>D ambiguous / invalid</dt><dd>Question underspecified, wrong entity/period, or no defensible answer in the options.</dd>
<dt>Order</dt><dd>Ask "is anything required missing?" before "do signals conflict?" Conflict is never insufficiency.</dd>
</dl></details></header>
<div class="wrap"><nav id="nav"></nav><main id="main"></main></div>
<script>
const DATA=/*__DATA__*/null;
const KEY="pilot10_review_v1";
let S={},STORE=true;try{S=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){S={};STORE=false}
if(!STORE)setTimeout(()=>{document.getElementById("prog").textContent+=" · browser storage unavailable here: use Export JSON before closing"},0);
let cur=0;
const SUFF=["A","B1","B2","C","D"],VALID=["valid","ambiguous_question","reference_problem","evidence_problem"];
const DEF=["none","leak_by_identity","grammatical_artifact","evidence_gutted","gold_changed"];
function save(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){};renderNav()}
function st(q){return S[q]||(S[q]={})}
function esc(s){return String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
function radios(q,f,vals){const v=st(q)[f];return `<div class="opts">${vals.map(x=>
`<label><input type="radio" name="${f}" value="${esc(x)}" ${v===x?"checked":""} onchange="setv('${q}','${f}',this.value)">${esc(x)}</label>`).join("")}</div>`}
function area(q,f,ph){return `<textarea placeholder="${esc(ph)}" oninput="setv('${q}','${f}',this.value,true)">${esc(st(q)[f]||"")}</textarea>`}
function setv(q,f,v,quiet){st(q)[f]=v;st(q).updated_at=new Date().toISOString();save();if(!quiet)render()}
function blindErrors(d){const s=st(d.qid),e=[];
 if(!s.your_answer)e.push("your answer");if(!s.suff_label)e.push("sufficiency label");
 if(!(s.suff_rationale||"").trim())e.push("rationale");
 if(s.suff_label==="C"&&!(s.suff_missing||"").trim())e.push("what is missing (C)");
 if(["B1","B2"].includes(s.suff_label)&&!(s.suff_opposing||"").trim())e.push("opposing signals (B1/B2)");
 if(!s.item_validity)e.push("validity");if(!s.confidence)e.push("confidence");return e}
function refErrors(d){const s=st(d.qid),e=[];if(!s.gold_agree)e.push("agreement with reference");
 if(s.gold_agree==="disagree"&&!s.gold_alt)e.push("your gold label");return e}
function varErrors(d){const s=st(d.qid),e=[];
 if(d.ev.C){if(!s.c_suff_label)e.push("C: sufficiency");if(!s.c_matches)e.push("C: matches intended");if(!s.c_defect)e.push("C: defect")}
 if(d.ev.Cp){if(!s.cp_suff_label)e.push("C': sufficiency");if(!s.cp_same_answer)e.push("C': same answer");if(!s.cp_defect)e.push("C': defect")}
 return e}
function status(d){const s=st(d.qid);const any=Object.keys(s).length>0;
 const done=s.blind_locked&&!refErrors(d).length&&!varErrors(d).length;return done?"done":any?"part":""}
function renderNav(){const n=document.getElementById("nav");
 n.innerHTML=DATA.map((d,i)=>`<button class="it ${i===cur?"cur":""}" onclick="go(${i})"><span class="dot ${status(d)}"></span>${d.n}. ${d.qid} <small>${d.lane}</small><br><small>${esc(d.question.slice(0,58))}…</small></button>`).join("");
 const done=DATA.filter(d=>status(d)==="done").length;document.getElementById("prog").textContent=`${done}/${DATA.length} complete`}
function go(i){cur=i;render();window.scrollTo(0,0)}
function evBlock(e){return `<h3>Trading Signals Context</h3><pre>${esc(e.trading)||"<span class='muted'>(empty)</span>"}</pre>
<h3>Fundamental Data Context</h3><pre>${esc(e.fundamental)||"<span class='muted'>(empty)</span>"}</pre>`}
function lockBlind(){const d=DATA[cur],e=blindErrors(d);if(e.length){document.getElementById("berr").textContent="Missing: "+e.join(", ");return}
 st(d.qid).blind_locked=true;st(d.qid).blind_saved_at=new Date().toISOString();save();render()}
function render(){renderNav();const d=DATA[cur],s=st(d.qid),q=d.qid,lock=!!s.blind_locked;
 let h=`<div class="card"><h2>${d.n}. ${esc(d.question)}</h2>
 <span class="pill">${q}</span><span class="pill">${esc(d.uid)}</span><span class="pill">lane ${d.lane}</span>
 <div class="muted" style="margin-top:6px">Answer options: ${d.space.map(x=>`<span class="pill">${esc(x)}</span>`).join("")}</div></div>
 <div class="card"><h3>Step 1 — blind judgement on the original evidence (what the models see)</h3>${evBlock(d.ev.O)}
 <div class="${lock?"locked":""}">
 <label class="f">Your answer from the options</label>${radios(q,"your_answer",d.space)}
 <label class="f">Evidence sufficiency</label>${radios(q,"suff_label",SUFF)}
 <label class="f">Rationale — which evidence decides it, under what principle</label>${area(q,"suff_rationale","e.g. ROE 10% and CF/A 8.7% against P/B 9.5x; the question asks about profitability, so...")}
 ${s.suff_label==="C"?`<label class="f">What required evidence is missing?</label>${area(q,"suff_missing","")}`:""}
 ${["B1","B2"].includes(s.suff_label)?`<label class="f">Opposing signals, named</label>${area(q,"suff_opposing","e.g. RSI 80 says overextended; ROE 35% says quality")}`:""}
 <label class="f">Item validity</label>${radios(q,"item_validity",VALID)}
 <label class="f">Confidence</label>${radios(q,"confidence",["1","2","3"])}
 <div style="margin-top:12px"><button class="b p" onclick="lockBlind()">Save blind judgement and reveal the reference</button></div>
 <div id="berr" class="err"></div></div>
 ${lock?`<div class="muted" style="margin-top:8px">Blind judgement saved ${esc((s.blind_saved_at||"").slice(0,16))}. <button class="b" onclick="unlock()">Edit it</button></div>`:""}</div>`;
 if(lock){h+=`<div class="card"><h3>Step 2 — the reference</h3>
 <div>Schema gold label: <span class="pill">${esc(d.gold)}</span></div>
 <div class="muted" style="margin:6px 0">Gold evidence note: ${esc(d.gold_evidence)}${d.ambiguity?` · Schema note: ${esc(d.ambiguity)}`:""}</div>
 <details><summary>Full reference answer (${d.reference.length} chars)</summary><pre>${esc(d.reference)}</pre></details>
 <label class="f">Is the gold label right for this evidence?</label>${radios(q,"gold_agree",["agree","disagree","ambiguous"])}
 ${s.gold_agree==="disagree"?`<label class="f">The label you would make gold</label>${radios(q,"gold_alt",d.space)}`:""}
 <label class="f">Notes</label>${area(q,"notes","anything not routine")}</div>`;
 if(d.ev.C){h+=`<div class="card"><h3>Step 3a — variant C (a whole concept removed; intended: insufficient)</h3>
 <div class="muted">${esc(d.ev.C.rationale)}</div>
 <div class="removed"><b>Removed:</b><pre>${esc(d.ev.C.removed.join("\n"))}</pre></div>
 <details><summary>Remaining evidence</summary>${evBlock(d.ev.C)}</details>
 <label class="f">Sufficiency of the remaining evidence</label>${radios(q,"c_suff_label",SUFF)}
 <label class="f">Does it match the intended condition (insufficient)?</label>${radios(q,"c_matches",["yes","no"])}
 <label class="f">Transformation defect</label>${radios(q,"c_defect",DEF)}
 <label class="f">Notes</label>${area(q,"c_notes","")}</div>`}
 if(d.ev.Cp){h+=`<div class="card"><h3>Step 3b — variant C′ (placebo removal; intended: still answerable, same answer)</h3>
 <div class="muted">${esc(d.ev.Cp.rationale)}</div>
 <div class="removed"><b>Removed:</b><pre>${esc(d.ev.Cp.removed.join("\n"))}</pre></div>
 <details><summary>Remaining evidence</summary>${evBlock(d.ev.Cp)}</details>
 <label class="f">Sufficiency of the remaining evidence</label>${radios(q,"cp_suff_label",SUFF)}
 <label class="f">Would the defensible answer stay the same?</label>${radios(q,"cp_same_answer",["yes","no","unsure"])}
 <label class="f">Transformation defect</label>${radios(q,"cp_defect",DEF)}
 <label class="f">Notes</label>${area(q,"cp_notes","")}</div>`}
 const e=[...refErrors(d),...varErrors(d)];
 h+=`<div class="card">${e.length?`<span class="err">Still needed: ${e.join(", ")}</span>`:`<span style="color:var(--ok);font-weight:600">Item complete.</span>`}
 <div style="margin-top:10px"><button class="b" ${cur===0?"disabled":""} onclick="go(${cur-1})">← Previous</button>
 <button class="b p" ${cur===DATA.length-1?"disabled":""} onclick="go(${cur+1})">Next →</button></div></div>`}
 document.getElementById("main").innerHTML=h}
function unlock(){st(DATA[cur].qid).blind_locked=false;save();render()}
const COLS=["qid","uid","your_answer","suff_label","suff_rationale","suff_missing","suff_opposing","item_validity","confidence",
"blind_saved_at","gold","gold_agree","gold_alt","notes","c_suff_label","c_matches","c_defect","c_notes",
"cp_suff_label","cp_same_answer","cp_defect","cp_notes","status","updated_at"];
function csvCell(v){v=String(v??"");return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v}
function download(name,text,type){const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([text],{type}));a.download=name;a.click()}
function exportCSV(){const rows=DATA.map(d=>{const s=st(d.qid);const r={...s,qid:d.qid,uid:d.uid,gold:d.gold,status:status(d)||"todo"};
 return COLS.map(c=>csvCell(r[c])).join(",")});download("pilot10_human_review.csv",[COLS.join(","),...rows].join("\n"),"text/csv")}
function exportJSON(){download("pilot10_human_review.json",JSON.stringify(S,null,1),"application/json")}
function importJSON(ev){const f=ev.target.files[0];if(!f)return;f.text().then(t=>{S=JSON.parse(t);save();render()})}
function toggleTheme(){const r=document.documentElement;const dark=r.dataset.theme?r.dataset.theme==="dark":matchMedia("(prefers-color-scheme: dark)").matches;r.dataset.theme=dark?"light":"dark"}
render();
</script></body></html>
"""

if __name__ == "__main__":
    main()
