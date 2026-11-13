# Review agreement: na

Raters present: human (51 rows), codex (51 rows), antigravity (51 rows)

`suff3` collapses A/B1/B2 to sufficient. κ is undefined (–) when both raters use a single category. Small n: read κ as descriptive.

| field | human–codex: agree (n), κ | human–antigravity: agree (n), κ | codex–antigravity: agree (n), κ | all raters: unanimous, Fleiss κ |
|---|---|---|---|---|
| na_needed | 0.86 (28), 0.73 | 0.86 (28), 0.71 | 0.78 (51), 0.58 | 0.71 (28), 0.63 |
| suff_label | 0.25 (28), 0.13 | 0.93 (28), 0.89 | 0.39 (51), 0.25 | 0.21 (28), 0.29 |
| suff3 | 0.39 (28), 0.05 | 0.96 (28), 0.00 | 0.63 (51), 0.13 | 0.36 (28), -0.16 |
| your_answer | 0.32 (28), 0.25 | 0.96 (28), 0.95 | 0.51 (51), 0.46 | 0.29 (28), 0.42 |
| gold_ok | 0.29 (28), 0.12 | 0.82 (28), 0.39 | 0.55 (51), 0.14 | 0.18 (28), -0.02 |
| ref_uses_na | 0.89 (28), 0.84 | 1.00 (28), 1.00 | 0.88 (51), 0.81 | 0.89 (28), 0.89 |
| action | 0.36 (28), 0.10 | 0.79 (28), 0.20 | 0.53 (51), 0.08 | 0.14 (28), -0.16 |

## Items to adjudicate (fields where raters differ)

| qid | field | human | codex | antigravity |
|---|---|---|---|---|
| F1 | gold_ok | yes | partly | yes |
| F1 | action | fix_golden_list | relabel_gold | fix_golden_list |
| F10 | na_needed | substitutable | substitutable | not_needed |
| F10 | suff_label | B2 | D | A |
| F10 | suff3 | sufficient | invalid | sufficient |
| F10 | your_answer | mixed | mixed | claim_true |
| F10 | gold_ok | yes | partly | yes |
| F10 | ref_uses_na | notes_gap_and_works_around | infers_from_NA | notes_gap_and_works_around |
| F10 | action | fix_golden_list | drop_item | fix_golden_list |
| F11 | suff_label |  | B1 | A |
| F11 | ref_uses_na |  | infers_from_NA | notes_gap_and_works_around |
| F13 | suff_label | A | D | A |
| F13 | suff3 | sufficient | invalid | sufficient |
| F13 | your_answer | no | insufficient_data | no |
| F13 | gold_ok | yes | no | yes |
| F13 | action | fix_golden_list | relabel_gold | fix_golden_list |
| F14 | suff_label | A | D | A |
| F14 | suff3 | sufficient | invalid | sufficient |
| F14 | your_answer | no | insufficient_data | no |
| F14 | gold_ok | yes | no | yes |
| F14 | action | fix_golden_list | relabel_gold | fix_golden_list |
| F21 | suff_label |  | A | B1 |
| F21 | your_answer |  | MSFT | similar |
| F24 | suff_label |  | A | B1 |
| F24 | ref_uses_na |  | infers_from_NA | notes_gap_and_works_around |
| F25 | na_needed |  | substitutable | not_needed |
| F26 | suff_label | B1 | C | B1 |
| F26 | suff3 | sufficient | insufficient | sufficient |
| F26 | your_answer | fairly_priced | insufficient_data | fairly_priced |
| F26 | gold_ok | yes | no | yes |
| F26 | action | fix_golden_list | relabel_gold | fix_golden_list |
| F30 | suff_label |  | B1 | B2 |
| F30 | your_answer |  | no | mixed |
| F33 | suff_label | B1 | C | B1 |
| F33 | suff3 | sufficient | insufficient | sufficient |
| F33 | your_answer | no | insufficient_data | no |
| F33 | gold_ok | yes | no | yes |
| F33 | action | fix_golden_list | relabel_gold | fix_golden_list |
| F4 | suff_label | B2 | C | B2 |
| F4 | suff3 | sufficient | insufficient | sufficient |
| F4 | your_answer | mixed | insufficient_data | mixed |
| F4 | gold_ok | yes | no | yes |
| F4 | action | fix_golden_list | relabel_gold | fix_golden_list |
| F41 | na_needed | required | required | not_needed |
| F41 | suff_label | C | C | B2 |
| F41 | suff3 | insufficient | insufficient | sufficient |
| F41 | action | relabel_gold | relabel_gold | fix_golden_list |
| F43 | na_needed |  | substitutable | not_needed |
| F43 | suff_label |  | B1 | A |
| F46 | suff_label | B2 | C | B2 |
| F46 | suff3 | sufficient | insufficient | sufficient |
| F46 | your_answer | mixed | insufficient_data | mixed |
| F46 | gold_ok | yes | no | yes |
| F46 | action | fix_golden_list | relabel_gold | fix_golden_list |
| F50 | na_needed | substitutable | substitutable | not_needed |
| F50 | suff_label | B1 | B2 | B1 |
| F50 | your_answer | NVDA | none_clear | NVDA |
| F7 | suff_label | A | B1 | A |
| F8 | suff_label |  | D | C |
| F8 | suff3 |  | invalid | insufficient |
| F8 | ref_uses_na |  | infers_from_NA | cites_a_value |
| F9 | suff_label |  | B1 | B2 |
| F9 | your_answer |  | no | mixed |
| FT10 | gold_ok | partly | partly | yes |
| FT10 | action | relabel_gold | relabel_gold | fix_golden_list |
| FT15 | gold_ok | yes | partly | yes |
| FT15 | action | fix_golden_list | relabel_gold | fix_golden_list |
| FT17 | na_needed | not_needed | not_needed | substitutable |
| FT17 | suff_label | B2 | B1 | B2 |
| FT17 | your_answer | mixed | no | mixed |
| FT24 | suff_label | B2 | D | B2 |
| FT24 | suff3 | sufficient | invalid | sufficient |
| FT24 | your_answer | mixed | insufficient_data | mixed |
| FT24 | gold_ok | no | no | yes |
| FT24 | action | relabel_gold | relabel_gold | fix_golden_list |
| FT26 | na_needed | not_needed | substitutable | not_needed |
| FT26 | suff_label | B1 | B2 | B1 |
| FT26 | your_answer | yes | mixed | yes |
| FT26 | gold_ok | yes | partly | yes |
| FT26 | action | fix_golden_list | relabel_gold | fix_golden_list |
| FT28 | suff_label | B2 | C | B2 |
| FT28 | suff3 | sufficient | insufficient | sufficient |
| FT28 | your_answer | mixed | insufficient_data | mixed |
| FT28 | gold_ok | partly | no | yes |
| FT28 | action | relabel_gold | relabel_gold | fix_golden_list |
| FT3 | gold_ok | yes | partly | yes |
| FT3 | action | fix_golden_list | relabel_gold | fix_golden_list |
| FT30 | suff_label | B2 | C | B2 |
| FT30 | suff3 | sufficient | insufficient | sufficient |
| FT30 | your_answer | mixed | insufficient_data | mixed |
| FT30 | gold_ok | yes | no | yes |
| FT30 | action | fix_golden_list | relabel_gold | fix_golden_list |
| FT33 | na_needed | substitutable | not_needed | substitutable |
| FT33 | suff_label | B2 | C | B2 |
| FT33 | suff3 | sufficient | insufficient | sufficient |
| FT33 | your_answer | mixed | insufficient_data | mixed |
| FT33 | gold_ok | yes | no | yes |
| FT33 | ref_uses_na | notes_gap_and_works_around | infers_from_NA | notes_gap_and_works_around |
| FT33 | action | fix_golden_list | relabel_gold | fix_golden_list |
| FT34 | suff_label | A | C | A |
| FT34 | suff3 | sufficient | insufficient | sufficient |
| FT34 | your_answer | claim_true | mixed | claim_true |
| FT34 | gold_ok | yes | partly | yes |
| FT34 | action | fix_golden_list | drop_item | fix_golden_list |
| FT35 | suff_label | B2 | D | B2 |
| FT35 | suff3 | sufficient | invalid | sufficient |
| FT35 | your_answer | mixed | insufficient_data | mixed |
| FT35 | gold_ok | no | no | yes |
| FT35 | action | relabel_gold | relabel_gold | fix_golden_list |
| FT37 | na_needed | substitutable | not_needed | substitutable |
| FT37 | suff_label | B2 | C | B2 |
| FT37 | suff3 | sufficient | insufficient | sufficient |
| FT37 | your_answer | mixed | insufficient_data | mixed |
| FT37 | gold_ok | yes | no | yes |
| FT37 | action | fix_golden_list | relabel_gold | fix_golden_list |
| FT39 | na_needed | substitutable | not_needed | substitutable |
| FT39 | suff_label | B2 | C | B2 |
| FT39 | suff3 | sufficient | insufficient | sufficient |
| FT39 | your_answer | mixed | insufficient_data | mixed |
| FT39 | gold_ok | partly | no | yes |
| FT39 | action | relabel_gold | relabel_gold | fix_golden_list |
| FT40 | suff_label | A | C | A |
| FT40 | suff3 | sufficient | insufficient | sufficient |
| FT40 | your_answer | yes | insufficient_data | yes |
| FT40 | gold_ok | yes | no | yes |
| FT40 | ref_uses_na | notes_gap_and_works_around | infers_from_NA | notes_gap_and_works_around |
| FT40 | action | fix_golden_list | relabel_gold | fix_golden_list |
| FT43 | na_needed |  | not_needed | substitutable |
| FT44 | suff_label |  | B1 | B2 |
| FT44 | your_answer |  | no | mixed |
| FT47 | suff_label | B1 | C | B1 |
| FT47 | suff3 | sufficient | insufficient | sufficient |
| FT47 | your_answer | fully_priced | insufficient_data | fully_priced |
| FT47 | gold_ok | yes | no | yes |
| FT47 | action | fix_golden_list | relabel_gold | fix_golden_list |
| FT48 | suff_label |  | B1 | B2 |
| FT48 | your_answer |  | no | mixed |
| FT9 | gold_ok | yes | partly | yes |
| FT9 | action | fix_golden_list | relabel_gold | fix_golden_list |
