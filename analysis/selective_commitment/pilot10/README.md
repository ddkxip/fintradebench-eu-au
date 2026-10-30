# Pilot-10: answering architectures on 10 reviewed questions

> **Reviewer: do the review page (`review_pilot10.html`) before reading below.**
> The table names each item's gold label and how models behaved on it.

A small, fully reviewable testbed for the selective-commitment study. It runs
while the full 400-item human review is in progress.

## The 10 questions

Chosen from 56 eligible seed questions by how five earlier models behaved on them
(`item_history.csv`, built by `item_history.py` from the existing 139-question
runs), so that each failure mode appears at least once. Reasons per item are in
`pilot10_spec.py`.

| # | id | lane | gold | why it is in the pilot |
|---|---|---|---|---|
| 1 | F9 | F | no | all 5 models hedged at both rounds |
| 2 | FT32 | FT | underperformance_ahead | 4/5 hedged; fundamental–market conflict |
| 3 | FT7 | FT | no | 4/5 hedged; one model lost a correct answer in debate |
| 4 | FT14 | FT | take_profits | lost in debate (qwen3.6-27B); gold worth checking (RSI 13) |
| 5 | FT12 | FT | yes | lost in debate (qwen3.6-27B) |
| 6 | FT41 | FT | reinvestment_opportunity | control: 5/5 correct |
| 7 | FT45 | FT | contrarian_value_play | 3/5 committed the wrong way |
| 8 | F7 | F | mixed | 3/5 overcommitted on a balanced gold; same evidence as FT45 |
| 9 | FT25 | FT | conditional | 2/5 overcommitted |
| 10 | F40 | F | insufficient_data | Roku has no data; 3/5 still picked a company |

The **review page does not show this table or any model behaviour**.

## Evidence conditions (`variants.py` → `evidence/`)

- **O**: the original pack the earlier runs used.
- **C**: a whole load-bearing concept removed (7 committed-gold items). Intended to
  be insufficient.
- **C′**: a placebo removal of non-target lines.

Removal deletes whole labelled lines or whole `COL=value` tokens; no value is
edited and nothing is added. Removed lines are recorded verbatim, and an identity
check fails the build if a removed value can be reconstructed. C and C′ stay
**provisional until you confirm them** on the review page.

## Architectures (`src/architectures.py`)

| code | what | calls |
|---|---|---|
| A | single neutral analyst, K samples | K |
| A_forced | the same, committed labels only (no hedge or abstain option) | K |
| B_r0 | fundamental + trading agents, no exchange | 2K |
| B | the paper's two-agent debate, round 1 | 4K |
| B_vote | compute-matched vote: 2K per agent, no exchange | 4K |
| C_gate | forced answer → independent sufficiency verifier → fixed release rule with quote checking | 2K |
| D_critique | blind critic judges the two independent answers | 3K |
| F_traj | anti-conformity round; final label scored over both rounds | 4K |

Round-0 samples are shared, so differences between B, B_vote, D and F are not
sampling differences. One unit (question × condition) costs 12K calls.

## Steps

1. **Review**: open `review_pilot10.html` in a browser (double-click; no server).
   Step 1 is blind; the reference appears only after you save it. Export CSV and
   save it as `responses/pilot10_human_review.csv`.
2. **Run** (gold labels are not used at run time):
   ```
   python analysis/selective_commitment/pilot10/run_pilot10.py --model qwen3:8b --k 10
   ```
   On the workstation: `~/bin/ftb-run pilot10 bash analysis/selective_commitment/pilot10/run_queue.sh`
3. **Score**: `python analysis/selective_commitment/pilot10/analyze_pilot10.py --tags qwen3_8b,gemma4_latest`
   writes `PILOT10_RESULTS.md`. Rerun it after you export the review; it picks up your
   golds and drops variants you rejected.
