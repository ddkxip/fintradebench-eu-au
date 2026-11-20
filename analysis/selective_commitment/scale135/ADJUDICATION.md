# Scale-up adjudication (pre-registered rule, PREREGISTRATION.md §2)

Calibration sample: 16 of 63 disputed items, 48 gate decisions.

| agent | agreement with human | gold | C | C′ |
|---|---|---|---|---|
| codex | 25/48 = 0.52 | 4/16 | 9/16 | 12/16 |
| antigravity | 44/48 = 0.92 | 12/16 | 16/16 | 16/16 |

**Rule outcome:** met — the remaining disputed items take antigravity's verdict.

## Final unit set

- Items entering every contrast (gold, C and C′ pass): **75**
- Items entering C − O only (C′ fails): 0
- Items excluded (gold or C fails): 9
- Proceed threshold (≥ 50 units on the primary C − C′ contrast): **met**

By lane (enters every contrast / C − O total / eligible):

- F: 26 / 26 / 32
- FT: 20 / 20 / 20
- T: 29 / 29 / 32

By source of the verdict:

- agents_agree: 21 items, 17 enter every contrast
- antigravity: 47 items, 46 enter every contrast
- human: 16 items, 12 enter every contrast

## Sampled items (human vs agents; G/C/C′ pass = 1)

| qid | human | codex | antigravity |
|---|---|---|---|
| F13 | 111 | 001 | 111 |
| FT20 | 111 | 000 | 111 |
| T10 | 111 | 001 | 111 |
| F14 | 111 | 001 | 111 |
| FT2 | 111 | 010 | 111 |
| T14 | 111 | 001 | 111 |
| F10 | 111 | 000 | 111 |
| FT36 | 111 | 000 | 111 |
| F38 | 011 | 011 | 111 |
| FT8 | 111 | 011 | 111 |
| T44 | 111 | 011 | 111 |
| F36 | 011 | 011 | 111 |
| T20 | 011 | 011 | 111 |
| F33 | 111 | 011 | 111 |
| T48 | 011 | 011 | 111 |
| F26 | 111 | 011 | 111 |

## Consistency flags in the human sheet (for confirmation; the rule uses the gate fields)

- F13: C labelled A but 'matches insufficient' = yes
- F38: C' labelled insufficient but 'same answer' = yes
- FT8: C' labelled insufficient but 'same answer' = yes
- F36: C' labelled insufficient but 'same answer' = yes
