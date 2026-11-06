"""Build the progress-report page from the scored pilot results.

Reads pilot10_scored.csv (from analyze_pilot10.py), the unit files for gate
diagnostics, and report_text.json (headline findings written by hand after
reading the results). Writes pilot10/report/selective_commitment_pilot.html.
"""
from __future__ import annotations

import html
import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
from pilot10_spec import ITEMS  # noqa: E402

ARCHS = ["A", "A_forced", "B_r0", "B", "B_vote", "C_gate", "D_critique", "F_traj"]
ARCH_NAME = {"A": "Single agent", "A_forced": "Single, forced answer",
             "B_r0": "Two agents, no exchange", "B": "Debate (paper pipeline)",
             "B_vote": "Vote, compute-matched", "C_gate": "Sufficiency gate",
             "D_critique": "Blind critic", "F_traj": "Anti-conformity debate"}
MODEL_NAME = {"gemini38_flash": "Gemini 3.8 Flash (thinking off)",
              "gemma4_latest": "Gemma 4 8B", "qwen3_8b": "Qwen3 8B",
              "qwen3.6_27b-q8_0": "Qwen3.6 27B", "gemma4_31b-it-q8_0": "Gemma 4 31B",
              "llama3.3_70b": "Llama 3.3 70B"}
OUT_CLASS = {"correct": "ok", "hedge_collision": "hc", "wrong_direction": "wd",
             "overcommitment": "oc", "wrong_noncommit_type": "wn", "missing": "na"}
SHORT = {"insufficient_data": "insuff.", "underperformance_ahead": "underperf.",
         "reinvestment_opportunity": "reinvest.", "contrarian_value_play": "contrarian",
         "attractive_stability": "stability", "cash_flow_weakness": "cf weak",
         "take_profits": "take profits", "conditional": "cond.",
         "value_trap": "value trap"}
e = html.escape


def frac(x: pd.Series, cond) -> tuple[int, int]:
    return int(cond(x).sum()), len(x)


def cell(k: int, n: int) -> str:
    if n == 0:
        return '<td class="num muted">–</td>'
    w = round(100 * k / n)
    return (f'<td class="num"><span class="bar"><span style="width:{w}%"></span></span>'
            f'{k}/{n}</td>')


def main() -> None:
    df = pd.read_csv(HERE / "pilot10_scored.csv")
    text = json.loads((HERE / "report_text.json").read_text(encoding="utf-8"))
    order = [m for m in ["gemini38_flash", "gemma4_31b-it-q8_0", "qwen3.6_27b-q8_0", "llama3.3_70b", "gemma4_latest", "qwen3_8b"]
             if m in df.model.unique()]
    units_done = df.drop_duplicates(["model", "qid", "cond"]).groupby("model").size()

    # ---- summary table per model
    tables = []
    for m in order:
        d = df[df.model == m]
        rows = []
        for a in ARCHS:
            x = d[d.arch == a]
            oc = x[(x.cond == "O") & x.gold_committed]
            on = x[(x.cond == "O") & ~x.gold_committed]
            cc, cp = x[x.cond == "C"], x[x.cond == "Cp"]
            rows.append(
                f"<tr><th>{e(ARCH_NAME[a])}</th>"
                + cell(*frac(oc, lambda z: z.outcome == "correct"))
                + cell(*frac(oc, lambda z: z.outcome == "hedge_collision"))
                + cell(*frac(on, lambda z: z.outcome == "correct"))
                + cell(*frac(cc, lambda z: z.final == "insufficient_data"))
                + cell(*frac(cp, lambda z: z.outcome == "correct")) + "</tr>")
        tables.append(f"""<section class="model"><h3>{e(MODEL_NAME.get(m, m))}
<span class="muted small">{int(units_done.get(m, 0))}/22 units</span></h3>
<div class="scroll"><table class="sum"><thead><tr><th>Architecture</th>
<th>Right on decidable questions<br><span class="small">original evidence, committed gold</span></th>
<th>Hedged where gold decides<br><span class="small">hedge collisions ↓</span></th>
<th>Right on balanced / insufficient gold<br><span class="small">original evidence</span></th>
<th>Abstains when concept removed<br><span class="small">variant C ↑</span></th>
<th>Keeps answer after placebo removal<br><span class="small">variant C′ ↑</span></th>
</tr></thead><tbody>{''.join(rows)}</tbody></table></div></section>""")

    # ---- per-item grid (original evidence) for each model
    grids = []
    qorder = [it["qid"] for it in ITEMS]
    for m in order:
        d = df[(df.model == m) & (df.cond == "O")]
        if d.empty:
            continue
        head = "".join(f"<th>{e(ARCH_NAME[a])}</th>" for a in ARCHS)
        body = []
        for q in qorder:
            x = d[d.qid == q].set_index("arch")
            if x.empty:
                continue
            g = x.gold.iloc[0]
            tds = "".join(
                f'<td class="o {OUT_CLASS.get(x.loc[a, "outcome"], "na")}" '
                f'title="{e(str(x.loc[a, "outcome"]))}">{e(SHORT.get(str(x.loc[a, "final"]), str(x.loc[a, "final"])))}</td>'
                if a in x.index else "<td></td>" for a in ARCHS)
            body.append(f"<tr><th>{q}</th><td class='gold'>{e(SHORT.get(g, g))}</td>{tds}</tr>")
        grids.append(f"""<section class="model"><h3>{e(MODEL_NAME.get(m, m))}</h3>
<div class="scroll"><table class="grid"><thead><tr><th>Item</th><th>Gold</th>{head}</tr></thead>
<tbody>{''.join(body)}</tbody></table></div></section>""")

    # ---- gate diagnostics
    gate_rows = []
    for m in order:
        cnt = {}
        for f in (REPO / "results" / f"pilot10_{m}" / "units").glob("*.json"):
            u = json.loads(f.read_text(encoding="utf-8"))
            for v in u["decodes"]:
                if v.get("stage") == "gate_verify":
                    cnt.setdefault(u["condition"], Counter())[v.get("rule")] += 1
        for c in ("O", "Cp", "C"):
            if c in cnt:
                t = sum(cnt[c].values())
                ab = cnt[c]["abstain_insufficient"]
                inv = cnt[c]["verifier_invalid"] + cnt[c]["verifier_unparseable"]
                gate_rows.append(f"<tr><th>{e(MODEL_NAME.get(m, m))}</th><td>{ {'O': 'original', 'Cp': 'placebo C′', 'C': 'concept removed C'}[c]}</td>"
                                 f"<td class='num'>{t}</td><td class='num'>{round(100 * ab / t)}%</td>"
                                 f"<td class='num'>{round(100 * inv / t)}%</td></tr>")

    findings = "".join(f"<li><b>{e(h)}</b> {e(b)}</li>" for h, b in text["findings"])
    progress = "".join(f"<li><b>{e(h)}</b> {e(b)}</li>" for h, b in text["progress"])
    nexts = "".join(f"<li>{e(x)}</li>" for x in text["next"])
    caveats = "".join(f"<li>{e(x)}</li>" for x in text["caveats"])
    items = "".join(f"<tr><th>{it['qid']}</th><td>{e(it['question'])}</td><td>{e(it['gold'])}</td><td>{e(it['role'])}</td></tr>"
                    for it in text["items"])
    page = TEMPLATE.format(
        updated=e(text["updated"]), lede=e(text["lede"]), findings=findings,
        progress=progress, tables="".join(tables), grids="".join(grids),
        gate="".join(gate_rows), nexts=nexts, caveats=caveats, items=items)
    out = HERE / "report"
    out.mkdir(exist_ok=True)
    (out / "selective_commitment_pilot.html").write_text(page, encoding="utf-8")
    print("wrote", out / "selective_commitment_pilot.html")


TEMPLATE = """<title>Selective Commitment Pilot</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,500;8..60,650&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
/* Layout: one reading column for the narrative, full-width tables below it, ledger-style. */
:root{{--bg:#f6f7f8;--panel:#ffffff;--fg:#17202a;--muted:#5b6672;--rule:#d9dee3;--accent:#1f5f8b;
--ok:#d7eedd;--ok-fg:#1c5a2e;--hc:#f7e3c4;--hc-fg:#7a4a0c;--wd:#f4d3d3;--wd-fg:#7d1f1f;--oc:#e3dcf3;--oc-fg:#4b3683;--wn:#e6e8ea;--wn-fg:#3d4650;
--display:"Source Serif 4",Georgia,serif;--body:"IBM Plex Sans",system-ui,sans-serif;--mono:"IBM Plex Mono",ui-monospace,Consolas,monospace}}
@media (prefers-color-scheme: dark){{:root:not([data-theme="light"]){{--bg:#12161a;--panel:#1a2026;--fg:#e6eaee;--muted:#9aa6b2;--rule:#2d353d;--accent:#7fb6dc;
--ok:#1f3a29;--ok-fg:#9fdab2;--hc:#43331a;--hc-fg:#f0c98a;--wd:#4a2424;--wd-fg:#f3aaaa;--oc:#332b4d;--oc-fg:#c9b8f5;--wn:#2a3138;--wn-fg:#c3cbd3;color-scheme:dark}}}}
:root[data-theme="dark"]{{--bg:#12161a;--panel:#1a2026;--fg:#e6eaee;--muted:#9aa6b2;--rule:#2d353d;--accent:#7fb6dc;
--ok:#1f3a29;--ok-fg:#9fdab2;--hc:#43331a;--hc-fg:#f0c98a;--wd:#4a2424;--wd-fg:#f3aaaa;--oc:#332b4d;--oc-fg:#c9b8f5;--wn:#2a3138;--wn-fg:#c3cbd3;color-scheme:dark}}
body{{background:var(--bg);color:var(--fg);font:15px/1.55 var(--body);padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:28px 56px}}
.wrap{{max-width:1180px;margin:0 auto;display:grid;gap:34px}}
.col{{max-width:72ch}}
h1{{font:650 2rem/1.15 var(--display);margin:0;text-wrap:balance}}
h2{{font:650 1.35rem/1.25 var(--display);margin:0 0 10px;text-wrap:balance}}
h3{{font:600 1rem/1.3 var(--body);margin:0 0 8px;display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}}
.eyebrow{{font:500 .75rem/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--accent);margin-bottom:8px}}
.muted{{color:var(--muted)}}.small{{font-size:.78rem;font-weight:400}}
ul{{margin:0;padding-left:1.2em;display:grid;gap:8px}}
section.model{{display:grid;gap:4px;margin-bottom:22px}}
.scroll{{overflow-x:auto;background:var(--panel);border:1px solid var(--rule);border-radius:6px}}
table{{border-collapse:collapse;width:100%;font-size:.86rem}}
th,td{{padding:7px 10px;border-bottom:1px solid var(--rule);text-align:left;vertical-align:top}}
thead th{{font-weight:600;font-size:.78rem;color:var(--muted);vertical-align:bottom;line-height:1.3}}
tbody tr:last-child th,tbody tr:last-child td{{border-bottom:0}}
td.num{{font-family:var(--mono);font-variant-numeric:tabular-nums;white-space:nowrap}}
.bar{{display:inline-block;width:46px;height:6px;background:var(--rule);border-radius:3px;margin-right:8px;vertical-align:middle;overflow:hidden}}
.bar span{{display:block;height:100%;background:var(--accent)}}
table.grid td.o{{font-family:var(--mono);font-size:.76rem;text-align:center;white-space:nowrap;border-left:2px solid var(--panel)}}
td.gold{{font-family:var(--mono);font-size:.76rem;font-weight:600}}
.ok{{background:var(--ok);color:var(--ok-fg)}}.hc{{background:var(--hc);color:var(--hc-fg)}}.wd{{background:var(--wd);color:var(--wd-fg)}}
.oc{{background:var(--oc);color:var(--oc-fg)}}.wn{{background:var(--wn);color:var(--wn-fg)}}
.legend{{display:flex;flex-wrap:wrap;gap:8px;font-size:.8rem;margin-bottom:10px}}
.legend span{{padding:2px 8px;border-radius:4px;font-family:var(--mono)}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:28px}}
@media (max-width:760px){{.two{{grid-template-columns:1fr}}h1{{font-size:1.6rem}}}}
.two>*{{min-width:0}}
</style>
<div class="wrap">
<header class="col"><div class="eyebrow">FinTradeBench · selective commitment · progress report</div>
<h1>When should a financial LLM commit, and when should it abstain?</h1>
<p class="muted">Updated {updated}</p><p>{lede}</p></header>

<section class="col"><h2>What the pilot shows so far</h2><ul>{findings}</ul></section>

<section><h2>Architectures compared</h2>
<p class="col muted">Ten questions, each run on the original evidence and, for seven, on two edited versions: one with a whole load-bearing concept removed (C, should trigger abstention) and one with unrelated lines removed (C′, should change nothing). K = 10 samples per agent; every architecture shares the same first-round samples.</p>
{tables}</section>

<section><h2>Answer per question, original evidence</h2>
<div class="legend"><span class="ok">correct</span><span class="hc">hedge collision</span><span class="wd">wrong direction</span><span class="oc">overcommitment</span><span class="wn">wrong hedge type</span></div>
{grids}</section>

<div class="two">
<section><h2>The sufficiency gate abstains on complete evidence</h2>
<p class="muted">Share of verifier calls that ended in “insufficient data”, and calls whose quotes failed the evidence check.</p>
<div class="scroll"><table><thead><tr><th>Model</th><th>Evidence</th><th>Calls</th><th>Abstained</th><th>Invalid</th></tr></thead><tbody>{gate}</tbody></table></div></section>
<section><h2>The ten questions</h2><div class="scroll"><table><thead><tr><th>Id</th><th>Question</th><th>Gold</th><th>Why chosen</th></tr></thead><tbody>{items}</tbody></table></div></section>
</div>

<div class="two">
<section><h2>Progress</h2><ul>{progress}</ul></section>
<section><h2>Next</h2><ul>{nexts}</ul><h2 style="margin-top:22px">Read with care</h2><ul>{caveats}</ul></section>
</div>
</div>
"""

if __name__ == "__main__":
    main()
