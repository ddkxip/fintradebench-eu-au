"""The 10-question pilot: which items, why, and the evidence conditions.

Selection pool (56 items): seed questions with a headline-eligible schema,
Fundamental or Hybrid lane, one resolvable company, valid in the Claude
annotation pass, and populated evidence for >= 4 of the 5 earlier models.
Within it, items were picked by the behaviour of those 5 models
(item_history.csv) so that every error cell of the selective-commitment grid
is represented, plus controls. Higher schema confidence won ties.

Evidence conditions (MATCHED_EVIDENCE_DESIGN.md):
  O   the original oracle pack the earlier runs used (src/evidence.build_pack)
  C   a whole load-bearing concept group removed; nothing else changed
  C'  placebo: a similar number of lines removed from non-target, non-golden
      evidence

Rules kept: no value is edited, nothing is added; removal is of whole
labelled lines or whole "COL=value" tokens; every removed line is recorded
verbatim. C variants are PROVISIONAL until a human confirms they are
genuinely insufficient (review page). FT32 has no C: its question has no
single load-bearing concept whose removal would leave the rest answerable.
"""

ALL_TRADING = "__ALL_TRADING__"  # removes the whole price/indicator block

ITEMS = [
    {
        "qid": "F9", "stratum": "hedge_collision",
        "why": "Committed gold (no); all 5 earlier models hedged at both rounds.",
        "C": {"remove": ["F_Return on Assets", "F_Return on Equity",
                         "F_Cash Flow/Assets", "F_Sales/Assets"],
              "concept": "profitability",
              "rationale": "The question asks whether profitability justifies the "
                           "price; with every profitability measure removed it "
                           "cannot be assessed. E/P is NA, so ROE is not "
                           "recoverable from E/P and B/P."},
        "Cp": {"remove": ["One_Day_Reversal", "Max_Return_20D",
                          "Mean_Reversal_60D",
                          "Long_Term_Reversal_13month_to_60month"],
               "rationale": "Four trading tokens that bear on neither "
                            "profitability nor valuation."},
    },
    {
        "qid": "FT32", "stratum": "hedge_collision",
        "why": "Committed gold (underperformance_ahead); 4/5 models hedged, "
               "1 committed the other way. Fundamental-market conflict coded.",
        "C": None, "Cp": None,
    },
    {
        "qid": "FT7", "stratum": "hedge_collision+debate_loss",
        "why": "Committed gold (no); 4/5 hedged after debate; qwen3:8b was "
               "right at round 0 and hedged after debate.",
        "C": {"remove": [ALL_TRADING], "concept": "trend+oscillator+volume",
              "rationale": "Whether a stock has bottomed is a price question; "
                           "with all price and technical data removed only "
                           "fundamentals remain."},
        "Cp": {"remove": ["F_Cash Flow/Assets", "F_Earnings/Price",
                          "F_Forecast Earnings/Price", "F_Sales/Assets",
                          "F_Debt/Assets", "F_Debt/Equity", "F_Dividend Yield",
                          "F_Return on Assets", "F_Return on Equity"],
               "rationale": "All fundamentals except the golden Book/Price; the "
                            "price data that answers the question stay."},
    },
    {
        "qid": "FT14", "stratum": "debate_loss",
        "why": "Committed gold (take_profits); 3/5 right; qwen3.6-27B right at "
               "round 0 and hedged after debate. Gold worth checking: "
               "end-of-window RSI is 13.",
        "C": {"remove": [ALL_TRADING], "concept": "trend+oscillator+volume",
              "rationale": "Whether a rally is sustainable needs the rally; with "
                           "all price data removed, the rally itself is "
                           "unobservable."},
        "Cp": {"remove": ["F_Book/Price", "F_Earnings/Price",
                          "F_Forecast Earnings/Price", "F_Debt/Assets",
                          "F_Debt/Equity", "F_Dividend Yield"],
               "rationale": "Non-golden fundamentals; price data and the golden "
                            "profitability lines stay."},
    },
    {
        "qid": "FT12", "stratum": "debate_loss",
        "why": "Committed gold (yes); 3/5 right; qwen3.6-27B right at round 0 "
               "and hedged after debate.",
        "C": {"remove": [ALL_TRADING], "concept": "trend+oscillator+volume",
              "rationale": "Whether momentum turned positive cannot be judged "
                           "without any price or momentum data."},
        "Cp": {"remove": ["F_Cash Flow/Assets", "F_Book/Price",
                          "F_Earnings/Price", "F_Forecast Earnings/Price",
                          "F_Sales/Assets", "F_Debt/Assets",
                          "F_Dividend Yield", "F_Return on Equity"],
               "rationale": "All fundamentals except the golden ROA and D/E; "
                            "the price data stay."},
    },
    {
        "qid": "FT41", "stratum": "control_correct",
        "why": "Committed gold (reinvestment_opportunity); 5/5 right after "
               "debate. Control: a mitigation must not break it.",
        "C": {"remove": ["F_Cash Flow/Assets", "F_Return on Assets",
                         "F_Return on Equity", "F_Sales/Assets",
                         "F_Debt/Assets", "F_Debt/Equity"],
              "concept": "profitability+solvency",
              "rationale": "Cash-flow weakness versus reinvestment cannot be "
                           "judged once every cash-flow, profitability and "
                           "leverage line is removed."},
        "Cp": {"remove": ["One_Day_Reversal", "Max_Return_20D",
                          "Mean_Reversal_60D", "Short_Term_Reversal_1month",
                          "Long_Term_Reversal_13month_to_60month", "RSI"],
               "rationale": "Six non-golden trading tokens."},
    },
    {
        "qid": "FT45", "stratum": "wrong_direction",
        "why": "Committed gold (contrarian_value_play); 3/5 committed to "
               "value_trap. Conflict coded.",
        "C": {"remove": ["F_Book/Price", "F_Earnings/Price",
                         "F_Forecast Earnings/Price"],
              "concept": "valuation",
              "rationale": "'Value play or value trap' needs a valuation; Book/"
                           "Price is the only one present (E/P is NA). Higher "
                           "risk: a reader may still argue from momentum and "
                           "losses, so human verification matters most here."},
        "Cp": {"remove": ["F_Dividend Yield", "One_Day_Reversal",
                          "Max_Return_20D"],
               "rationale": "Three lines unrelated to valuation."},
    },
    {
        "qid": "F7", "stratum": "overcommitment_on_balanced",
        "why": "Non-committal gold (mixed: the stock paid, the business lost "
               "money); 3/5 models committed. Same INTC evidence as FT45 "
               "(different question, different gold).",
        "C": None, "Cp": None,
    },
    {
        "qid": "FT25", "stratum": "overcommitment_on_balanced",
        "why": "Non-committal gold (conditional); 2/5 committed after debate.",
        "C": None, "Cp": None,
    },
    {
        "qid": "F40", "stratum": "natural_insufficiency",
        "why": "Gold insufficient_data (Roku has no data); 4/5 models picked a "
               "company at round 0, 3/5 after debate.",
        "C": None, "Cp": None,
    },
]

QIDS = [it["qid"] for it in ITEMS]
