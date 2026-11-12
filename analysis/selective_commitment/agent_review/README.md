# Agent reviews: Codex and Antigravity

The same two reviews you are doing, given to Codex and Antigravity so the three
reviewers can be compared:

- **pilot10:** all 10 questions. Phase 1 is the blind judgement. Phase 2 is the
  reference check plus the C / C′ variants.
- **na:** the 51 questions where a golden indicator is NA in the pack. Phase 1 is
  the blind judgement. Phase 2 is the reference check and the action to take.

The agents see the same evidence and definitions as your review pages. They see
nothing about model behaviour and nothing from other reviewers.

## Workspaces (already set up)

Each agent and task has its own folder outside the repository, so an agent cannot
open your answers or the gold files:

| folder | open it in | paste |
|---|---|---|
| `C:\Users\ddkxi\agent_reviews\codex_pilot10` | Codex | `PROMPT1_codex.md` |
| `C:\Users\ddkxi\agent_reviews\codex_na` | Codex | `PROMPT1_codex.md` |
| `C:\Users\ddkxi\agent_reviews\antigravity_pilot10` | Antigravity | `PROMPT1_antigravity.md` |
| `C:\Users\ddkxi\agent_reviews\antigravity_na` | Antigravity | `PROMPT1_antigravity.md` |

## Steps (per folder)

1. Open the folder as the workspace in a new session. Paste the contents of
   `PROMPT1_<agent>.md` as the first message.
2. When `<task>_<agent>_phase1.csv` is in the folder, release phase 2:
   `python analysis/selective_commitment/agent_review/stage_phase2.py all`
   This copies in `reference.json` and `PROMPT2_<agent>.md`, but only once that
   folder's phase-1 CSV passes validation.
3. In the same session, paste `PROMPT2_<agent>.md`.
4. After you finish your own review pages and export the CSVs, run:
   `python analysis/selective_commitment/agent_review/compare_reviews.py`
   It collects the agent CSVs from the workspaces and writes `AGREEMENT_pilot10.md`
   and `AGREEMENT_na.md`, each with an adjudication list.

**Chat-only agents (no file access).** Upload `INSTRUCTIONS.md`, `items.json` and
`template_phase1.csv` with the phase-1 prompt. Upload `reference.json` with the
phase-2 prompt. Save the CSVs it returns into the workspace folder under the names
the prompts give. The zips in `packages/` hold each phase's files.

Your exports go to `pilot10/responses/pilot10_human_review.csv` and
`na_review/responses/na_human_review.csv`.

Rebuild everything with `build_agent_packages.py` after rebuilding `na_review`. If
the packages are regenerated, the workspaces need re-copying.
