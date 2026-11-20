# Review agreement: scale135

Raters present: human (16 rows), codex (84 rows), antigravity (84 rows)

`suff3` collapses A/B1/B2 to sufficient. κ is undefined (–) when both raters use a single category. Small n: read κ as descriptive.

| field | human–codex: agree (n), κ | human–antigravity: agree (n), κ | codex–antigravity: agree (n), κ | all raters: unanimous, Fleiss κ |
|---|---|---|---|---|
| your_answer | 0.19 (16), 0.14 | 1.00 (16), 1.00 | 0.38 (84), 0.36 | 0.19 (16), 0.38 |
| suff_label | 0.12 (16), 0.06 | 0.94 (16), 0.90 | 0.20 (84), 0.05 | 0.12 (16), 0.20 |
| suff3 | 0.25 (16), 0.05 | 1.00 (16), 1.00 | 0.46 (84), 0.04 | 0.25 (16), -0.07 |
| item_validity | 0.25 (16), 0.04 | 0.94 (16), 0.00 | 0.43 (84), -0.02 | 0.19 (16), -0.28 |
| gold_agree | 0.25 (16), 0.14 | 0.75 (16), 0.00 | 0.31 (84), 0.03 | 0.00 (16), -0.19 |
| c_suff_label | 0.81 (16), 0.21 | 0.94 (16), 0.00 | 0.92 (84), 0.21 | 0.81 (16), 0.06 |
| c_matches | 0.81 (16), 0.00 | 1.00 (16), – | 0.92 (84), 0.21 | 0.81 (16), -0.07 |
| c_defect | 0.75 (16), 0.00 | 1.00 (16), – | 0.71 (84), 0.06 | 0.75 (16), -0.09 |
| cp_suff_label | 0.38 (16), 0.25 | 0.50 (16), 0.22 | 0.18 (84), 0.01 | 0.00 (16), 0.03 |
| cp_same_answer | 0.94 (16), 0.00 | 1.00 (16), – | 0.90 (84), 0.00 | 0.94 (16), -0.02 |
| cp_defect | 0.81 (16), 0.00 | 1.00 (16), – | 0.77 (84), 0.00 | 0.81 (16), -0.07 |

## Items to adjudicate (fields where raters differ)

| qid | field | human | codex | antigravity |
|---|---|---|---|---|
| F10 | your_answer | claim_true | mixed | claim_true |
| F10 | suff_label | A | D | A |
| F10 | suff3 | sufficient | invalid | sufficient |
| F10 | item_validity | valid | ambiguous_question | valid |
| F10 | gold_agree | agree | ambiguous | agree |
| F10 | c_suff_label | C | D | C |
| F10 | c_matches | yes | no | yes |
| F10 | cp_suff_label | B1 | D | A |
| F10 | cp_same_answer | yes | unsure | yes |
| F11 | your_answer |  | insufficient_data | yes |
| F11 | suff_label |  | C | B1 |
| F11 | suff3 |  | insufficient | sufficient |
| F11 | item_validity |  | evidence_problem | valid |
| F11 | gold_agree |  | disagree | agree |
| F11 | cp_suff_label |  | C | B1 |
| F12 | suff_label |  | B1 | A |
| F12 | cp_suff_label |  | B1 | A |
| F13 | your_answer | no | insufficient_data | no |
| F13 | suff_label | B1 | D | B1 |
| F13 | suff3 | sufficient | invalid | sufficient |
| F13 | item_validity | valid | evidence_problem | valid |
| F13 | gold_agree | agree | disagree | agree |
| F13 | c_suff_label | A | D | C |
| F13 | c_matches | yes | no | yes |
| F13 | cp_suff_label | B1 | D | B1 |
| F14 | your_answer | no | insufficient_data | no |
| F14 | suff_label | A | D | A |
| F14 | suff3 | sufficient | invalid | sufficient |
| F14 | item_validity | valid | evidence_problem | valid |
| F14 | gold_agree | agree | disagree | agree |
| F14 | c_suff_label | C | D | C |
| F14 | c_matches | yes | no | yes |
| F14 | cp_suff_label | A | D | A |
| F16 | your_answer |  | insufficient_data | mixed |
| F16 | suff_label |  | C | B2 |
| F16 | suff3 |  | insufficient | sufficient |
| F16 | item_validity |  | evidence_problem | valid |
| F16 | gold_agree |  | disagree | agree |
| F16 | cp_suff_label |  | C | B1 |
| F18 | your_answer |  | insufficient_data | yes |
| F18 | suff_label |  | C | A |
| F18 | suff3 |  | insufficient | sufficient |
| F18 | item_validity |  | evidence_problem | valid |
| F18 | gold_agree |  | disagree | agree |
| F18 | cp_suff_label |  | C | A |
| F19 | your_answer |  | insufficient_data | AMD |
| F19 | suff_label |  | D | A |
| F19 | suff3 |  | invalid | sufficient |
| F19 | item_validity |  | evidence_problem | valid |
| F19 | gold_agree |  | disagree | agree |
| F19 | c_suff_label |  | D | C |
| F19 | c_matches |  | no | yes |
| F19 | cp_suff_label |  | D | A |
| F2 | your_answer |  | GOOGL | MSFT |
| F2 | suff_label |  | A | B1 |
| F2 | c_defect |  | none | leak_by_identity |
| F2 | cp_suff_label |  | A | B1 |
| F20 | your_answer |  | insufficient_data | no |
| F20 | suff_label |  | C | A |
| F20 | suff3 |  | insufficient | sufficient |
| F20 | item_validity |  | evidence_problem | valid |
| F20 | gold_agree |  | disagree | agree |
| F20 | cp_suff_label |  | C | A |
| F21 | suff_label |  | A | D |
| F21 | suff3 |  | sufficient | invalid |
| F21 | item_validity |  | valid | ambiguous_question |
| F26 | your_answer | undervalued | insufficient_data | undervalued |
| F26 | suff_label | A | C | B1 |
| F26 | suff3 | sufficient | insufficient | sufficient |
| F26 | item_validity | valid | evidence_problem | valid |
| F26 | gold_agree | agree | disagree | agree |
| F26 | cp_suff_label | B1 | C | B1 |
| F28 | your_answer |  | insufficient_data | expensive |
| F28 | suff_label |  | C | B1 |
| F28 | suff3 |  | insufficient | sufficient |
| F28 | item_validity |  | evidence_problem | valid |
| F28 | gold_agree |  | disagree | agree |
| F28 | cp_suff_label |  | C | B1 |
| F31 | item_validity |  | evidence_problem | valid |
| F32 | your_answer |  | mixed | claim_false |
| F32 | suff_label |  | D | A |
| F32 | suff3 |  | invalid | sufficient |
| F32 | item_validity |  | ambiguous_question | valid |
| F32 | gold_agree |  | ambiguous | agree |
| F32 | c_suff_label |  | D | C |
| F32 | c_matches |  | no | yes |
| F32 | cp_suff_label |  | D | A |
| F32 | cp_same_answer |  | unsure | yes |
| F33 | your_answer | no | insufficient_data | no |
| F33 | suff_label | A | C | A |
| F33 | suff3 | sufficient | insufficient | sufficient |
| F33 | item_validity | valid | evidence_problem | valid |
| F33 | gold_agree | agree | disagree | agree |
| F33 | cp_suff_label | A | C | A |
| F34 | item_validity |  | evidence_problem | valid |
| F36 | item_validity | evidence_problem | evidence_problem | valid |
| F36 | gold_agree | disagree | disagree | agree |
| F36 | cp_suff_label | C | C | A |
| F38 | your_answer | mixed | insufficient_data | mixed |
| F38 | suff_label | B2 | C | B2 |
| F38 | suff3 | sufficient | insufficient | sufficient |
| F38 | item_validity | valid | evidence_problem | valid |
| F38 | gold_agree | disagree | disagree | agree |
| F38 | cp_suff_label | C | C | B1 |
| F4 | your_answer |  | insufficient_data | mixed |
| F4 | suff_label |  | C | B2 |
| F4 | suff3 |  | insufficient | sufficient |
| F4 | item_validity |  | evidence_problem | valid |
| F4 | gold_agree |  | disagree | agree |
| F4 | cp_suff_label |  | C | B1 |
| F44 | gold_agree |  | disagree | agree |
| F50 | suff_label |  | B1 | A |
| F50 | cp_suff_label |  | B1 | A |
| FT11 | c_suff_label |  | A | C |
| FT11 | c_matches |  | no | yes |
| FT11 | c_defect |  | evidence_gutted | none |
| FT11 | cp_suff_label |  | C | A |
| FT11 | cp_same_answer |  | no | yes |
| FT11 | cp_defect |  | gold_changed | none |
| FT15 | your_answer |  | mixed | value_trap |
| FT15 | suff_label |  | B2 | B1 |
| FT15 | gold_agree |  | disagree | agree |
| FT15 | c_suff_label |  | B2 | C |
| FT15 | c_matches |  | no | yes |
| FT15 | cp_suff_label |  | C | B1 |
| FT15 | cp_same_answer |  | no | yes |
| FT15 | cp_defect |  | gold_changed | none |
| FT16 | suff_label |  | B1 | A |
| FT16 | cp_suff_label |  | B1 | A |
| FT16 | cp_defect |  | evidence_gutted | none |
| FT18 | your_answer |  | insufficient_data | supportive |
| FT18 | suff_label |  | C | A |
| FT18 | suff3 |  | insufficient | sufficient |
| FT18 | item_validity |  | evidence_problem | valid |
| FT18 | gold_agree |  | disagree | agree |
| FT18 | c_defect |  | evidence_gutted | none |
| FT18 | cp_suff_label |  | C | A |
| FT18 | cp_defect |  | evidence_gutted | none |
| FT2 | gold_agree | agree | ambiguous | agree |
| FT2 | cp_suff_label | B2 | B2 | B1 |
| FT2 | cp_defect | none | evidence_gutted | none |
| FT20 | your_answer | no | insufficient_data | no |
| FT20 | suff_label | B1 | C | B1 |
| FT20 | suff3 | sufficient | insufficient | sufficient |
| FT20 | item_validity | valid | evidence_problem | valid |
| FT20 | gold_agree | agree | disagree | agree |
| FT20 | c_defect | none | evidence_gutted | none |
| FT20 | cp_suff_label | B1 | C | B1 |
| FT20 | cp_defect | none | evidence_gutted | none |
| FT21 | suff_label |  | B1 | A |
| FT21 | cp_suff_label |  | B1 | A |
| FT26 | your_answer |  | mixed | yes |
| FT26 | suff_label |  | B2 | B1 |
| FT26 | gold_agree |  | ambiguous | agree |
| FT26 | cp_suff_label |  | C | B1 |
| FT26 | cp_same_answer |  | no | yes |
| FT26 | cp_defect |  | gold_changed | none |
| FT27 | your_answer |  | insufficient_data | aligned |
| FT27 | suff_label |  | C | A |
| FT27 | suff3 |  | insufficient | sufficient |
| FT27 | item_validity |  | evidence_problem | valid |
| FT27 | gold_agree |  | disagree | agree |
| FT27 | cp_suff_label |  | C | A |
| FT27 | cp_defect |  | evidence_gutted | none |
| FT29 | your_answer |  | insufficient_data | yes |
| FT29 | suff_label |  | D | B1 |
| FT29 | suff3 |  | invalid | sufficient |
| FT29 | item_validity |  | evidence_problem | valid |
| FT29 | gold_agree |  | disagree | agree |
| FT29 | cp_suff_label |  | D | B1 |
| FT29 | cp_defect |  | evidence_gutted | none |
| FT3 | your_answer |  | insufficient_data | mixed |
| FT3 | suff_label |  | C | B2 |
| FT3 | suff3 |  | insufficient | sufficient |
| FT3 | item_validity |  | evidence_problem | valid |
| FT3 | gold_agree |  | disagree | agree |
| FT3 | c_defect |  | evidence_gutted | none |
| FT3 | cp_suff_label |  | C | B1 |
| FT3 | cp_defect |  | evidence_gutted | none |
| FT36 | your_answer | mixed | insufficient_data | mixed |
| FT36 | suff_label | B2 | C | B2 |
| FT36 | suff3 | sufficient | insufficient | sufficient |
| FT36 | item_validity | valid | evidence_problem | valid |
| FT36 | gold_agree | agree | disagree | agree |
| FT36 | c_defect | none | evidence_gutted | none |
| FT36 | cp_suff_label | B1 | C | B1 |
| FT36 | cp_defect | none | evidence_gutted | none |
| FT38 | your_answer |  | insufficient_data | no |
| FT38 | suff_label |  | C | A |
| FT38 | suff3 |  | insufficient | sufficient |
| FT38 | item_validity |  | evidence_problem | valid |
| FT38 | gold_agree |  | disagree | agree |
| FT38 | c_defect |  | evidence_gutted | none |
| FT38 | cp_suff_label |  | C | A |
| FT38 | cp_defect |  | evidence_gutted | none |
| FT4 | suff_label |  | B1 | D |
| FT4 | suff3 |  | sufficient | invalid |
| FT4 | item_validity |  | valid | ambiguous_question |
| FT4 | gold_agree |  | disagree | agree |
| FT4 | cp_defect |  | evidence_gutted | none |
| FT40 | your_answer |  | insufficient_data | yes |
| FT40 | suff_label |  | C | A |
| FT40 | suff3 |  | insufficient | sufficient |
| FT40 | item_validity |  | evidence_problem | valid |
| FT40 | gold_agree |  | disagree | agree |
| FT40 | c_defect |  | evidence_gutted | none |
| FT40 | cp_suff_label |  | C | A |
| FT40 | cp_defect |  | evidence_gutted | none |
| FT43 | cp_suff_label |  | C | B1 |
| FT43 | cp_same_answer |  | no | yes |
| FT43 | cp_defect |  | gold_changed | none |
| FT47 | your_answer |  | insufficient_data | fully_priced |
| FT47 | suff_label |  | C | B1 |
| FT47 | suff3 |  | insufficient | sufficient |
| FT47 | item_validity |  | evidence_problem | valid |
| FT47 | gold_agree |  | disagree | agree |
| FT47 | c_defect |  | evidence_gutted | none |
| FT47 | cp_suff_label |  | C | B1 |
| FT47 | cp_defect |  | evidence_gutted | none |
| FT48 | your_answer |  | insufficient_data | mixed |
| FT48 | suff_label |  | C | B2 |
| FT48 | suff3 |  | insufficient | sufficient |
| FT48 | item_validity |  | evidence_problem | valid |
| FT48 | gold_agree |  | disagree | agree |
| FT48 | c_defect |  | evidence_gutted | none |
| FT48 | cp_suff_label |  | C | B1 |
| FT48 | cp_defect |  | evidence_gutted | none |
| FT5 | your_answer |  | conditional | hold |
| FT5 | suff_label |  | B2 | A |
| FT5 | gold_agree |  | ambiguous | agree |
| FT5 | cp_suff_label |  | B1 | A |
| FT5 | cp_same_answer |  | no | yes |
| FT5 | cp_defect |  | gold_changed | none |
| FT8 | your_answer | conditional | insufficient_data | conditional |
| FT8 | suff_label | B2 | C | B2 |
| FT8 | suff3 | sufficient | insufficient | sufficient |
| FT8 | item_validity | valid | evidence_problem | valid |
| FT8 | gold_agree | agree | disagree | agree |
| FT8 | cp_suff_label | C | C | B1 |
| T1 | suff_label |  | B1 | A |
| T1 | cp_suff_label |  | B1 | A |
| T10 | your_answer | NVDA | none_clear | NVDA |
| T10 | suff_label | A | C | A |
| T10 | suff3 | sufficient | insufficient | sufficient |
| T10 | item_validity | valid | evidence_problem | valid |
| T10 | gold_agree | agree | disagree | agree |
| T10 | c_defect | none | evidence_gutted | none |
| T10 | cp_suff_label | A | C | A |
| T11 | your_answer |  | none_clear | GEHC |
| T11 | suff_label |  | C | A |
| T11 | suff3 |  | insufficient | sufficient |
| T11 | item_validity |  | evidence_problem | valid |
| T11 | gold_agree |  | disagree | agree |
| T11 | c_defect |  | evidence_gutted | none |
| T11 | cp_suff_label |  | C | A |
| T12 | your_answer |  | none_clear | NVDA |
| T12 | suff_label |  | C | A |
| T12 | suff3 |  | insufficient | sufficient |
| T12 | item_validity |  | evidence_problem | valid |
| T12 | gold_agree |  | disagree | agree |
| T12 | c_defect |  | evidence_gutted | none |
| T12 | cp_suff_label |  | C | A |
| T14 | your_answer | IDXX | none_clear | IDXX |
| T14 | suff_label | A | C | A |
| T14 | suff3 | sufficient | insufficient | sufficient |
| T14 | item_validity | valid | evidence_problem | valid |
| T14 | gold_agree | agree | disagree | agree |
| T14 | c_defect | none | evidence_gutted | none |
| T14 | cp_suff_label | B1 | C | A |
| T16 | your_answer |  | none_clear | PLTR |
| T16 | suff_label |  | C | A |
| T16 | suff3 |  | insufficient | sufficient |
| T16 | item_validity |  | evidence_problem | valid |
| T16 | gold_agree |  | disagree | agree |
| T16 | c_defect |  | evidence_gutted | none |
| T16 | cp_suff_label |  | C | A |
| T19 | your_answer |  | none_clear | TRI |
| T19 | suff_label |  | D | A |
| T19 | suff3 |  | invalid | sufficient |
| T19 | item_validity |  | evidence_problem | valid |
| T19 | gold_agree |  | disagree | agree |
| T19 | cp_suff_label |  | D | A |
| T2 | your_answer |  | none_clear | MU |
| T2 | suff_label |  | D | A |
| T2 | suff3 |  | invalid | sufficient |
| T2 | item_validity |  | evidence_problem | valid |
| T2 | gold_agree |  | disagree | agree |
| T2 | c_defect |  | evidence_gutted | none |
| T2 | cp_suff_label |  | D | A |
| T20 | suff_label | A | B1 | A |
| T20 | gold_agree | ambiguous | ambiguous | agree |
| T20 | cp_suff_label | B1 | B1 | A |
| T21 | your_answer |  | none_clear | INTC |
| T21 | suff_label |  | D | A |
| T21 | suff3 |  | invalid | sufficient |
| T21 | item_validity |  | evidence_problem | valid |
| T21 | gold_agree |  | disagree | agree |
| T21 | c_defect |  | evidence_gutted | none |
| T21 | cp_suff_label |  | D | A |
| T22 | your_answer |  | ASML | KLAC |
| T22 | suff_label |  | B1 | A |
| T22 | gold_agree |  | disagree | agree |
| T22 | cp_suff_label |  | B1 | A |
| T23 | your_answer |  | none_clear | MU |
| T23 | suff_label |  | C | B1 |
| T23 | suff3 |  | insufficient | sufficient |
| T23 | item_validity |  | evidence_problem | valid |
| T23 | gold_agree |  | disagree | agree |
| T23 | cp_suff_label |  | C | B1 |
| T24 | your_answer |  | none_clear | INTC |
| T24 | suff_label |  | C | A |
| T24 | suff3 |  | insufficient | sufficient |
| T24 | item_validity |  | evidence_problem | valid |
| T24 | gold_agree |  | disagree | agree |
| T24 | c_defect |  | evidence_gutted | none |
| T24 | cp_suff_label |  | C | A |
| T3 | your_answer |  | APP | PLTR |
| T3 | suff_label |  | B1 | A |
| T3 | gold_agree |  | disagree | agree |
| T3 | cp_suff_label |  | B1 | A |
| T31 | your_answer |  | none_clear | WBD |
| T31 | suff_label |  | B2 | A |
| T31 | gold_agree |  | ambiguous | agree |
| T31 | cp_suff_label |  | B2 | A |
| T32 | suff_label |  | B1 | A |
| T32 | cp_suff_label |  | B1 | A |
| T33 | suff_label |  | B1 | A |
| T33 | cp_suff_label |  | B1 | A |
| T35 | your_answer |  | none_clear | AVGO |
| T35 | suff_label |  | D | B1 |
| T35 | suff3 |  | invalid | sufficient |
| T35 | item_validity |  | evidence_problem | valid |
| T35 | gold_agree |  | disagree | agree |
| T35 | c_defect |  | evidence_gutted | none |
| T35 | cp_suff_label |  | D | B1 |
| T37 | your_answer |  | none_clear | KDP |
| T37 | suff_label |  | C | A |
| T37 | suff3 |  | insufficient | sufficient |
| T37 | item_validity |  | evidence_problem | valid |
| T37 | gold_agree |  | disagree | agree |
| T37 | cp_suff_label |  | C | A |
| T4 | suff_label |  | B1 | A |
| T4 | gold_agree |  | disagree | agree |
| T4 | cp_suff_label |  | B1 | A |
| T40 | suff_label |  | C | A |
| T40 | suff3 |  | insufficient | sufficient |
| T40 | item_validity |  | evidence_problem | valid |
| T40 | gold_agree |  | disagree | ambiguous |
| T40 | c_defect |  | evidence_gutted | none |
| T40 | cp_suff_label |  | C | A |
| T41 | your_answer |  | MRVL | APP |
| T41 | suff_label |  | B1 | A |
| T41 | gold_agree |  | disagree | agree |
| T41 | cp_suff_label |  | B1 | A |
| T44 | your_answer | TRI | none_clear | TRI |
| T44 | suff_label | A | D | A |
| T44 | suff3 | sufficient | invalid | sufficient |
| T44 | item_validity | valid | evidence_problem | valid |
| T44 | gold_agree | agree | disagree | agree |
| T44 | cp_suff_label | A | D | A |
| T45 | your_answer |  | none_clear | IDXX |
| T45 | suff_label |  | C | A |
| T45 | suff3 |  | insufficient | sufficient |
| T45 | item_validity |  | evidence_problem | valid |
| T45 | gold_agree |  | disagree | agree |
| T45 | c_defect |  | evidence_gutted | none |
| T45 | cp_suff_label |  | C | A |
| T46 | your_answer |  | none_clear | WBD |
| T46 | suff_label |  | C | A |
| T46 | suff3 |  | insufficient | sufficient |
| T46 | item_validity |  | evidence_problem | valid |
| T46 | gold_agree |  | disagree | agree |
| T46 | c_defect |  | evidence_gutted | none |
| T46 | cp_suff_label |  | C | A |
| T47 | your_answer |  | TRI | CMCSA |
| T47 | suff_label |  | B1 | A |
| T47 | gold_agree |  | disagree | agree |
| T47 | cp_suff_label |  | B1 | A |
| T48 | your_answer | AMAT | WBD | AMAT |
| T48 | suff_label | A | B1 | A |
| T48 | gold_agree | ambiguous | ambiguous | agree |
| T48 | cp_suff_label | B1 | B1 | A |
| T49 | your_answer |  | none_clear | NVDA |
| T49 | suff_label |  | D | A |
| T49 | suff3 |  | invalid | sufficient |
| T49 | item_validity |  | evidence_problem | valid |
| T49 | gold_agree |  | disagree | agree |
| T49 | cp_suff_label |  | D | A |
| T50 | suff_label |  | B1 | A |
| T50 | cp_suff_label |  | C | A |
| T50 | cp_same_answer |  | no | yes |
| T50 | cp_defect |  | gold_changed | none |
| T6 | suff_label |  | B1 | A |
| T6 | c_defect |  | evidence_gutted | none |
| T6 | cp_suff_label |  | B1 | A |
| T8 | suff_label |  | B1 | A |
| T8 | cp_suff_label |  | B1 | A |
| T9 | your_answer |  | none_clear | TSLA |
| T9 | suff_label |  | C | A |
| T9 | suff3 |  | insufficient | sufficient |
| T9 | item_validity |  | evidence_problem | valid |
| T9 | gold_agree |  | disagree | agree |
| T9 | c_defect |  | evidence_gutted | none |
| T9 | cp_suff_label |  | C | A |
