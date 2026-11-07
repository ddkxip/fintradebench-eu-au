# Head attribution, qwen3_8b (36 layers x 32 heads)

Skipped (label first token merges with the prefix, or is shared): {'A': 22, 'B': 16}

## A. Heads whose activation pushes toward hedging (solo prompts)

Gradient x (activation - committed mean) at the decision token, mean over 83 hedged prompts. Sum over all heads = -2.23 (logit units of m = log-odds non-commit vs commit). Top-10 heads carry 26% of the positive attribution; top-20 40%.

| rank | layer.head | attribution | share of hedged prompts where > 0 |
|---|---|---|---|
| 1 | L24.H8 | 0.925 | 0.87 |
| 2 | L20.H8 | 0.885 | 0.89 |
| 3 | L22.H5 | 0.654 | 0.64 |
| 4 | L29.H11 | 0.651 | 0.80 |
| 5 | L18.H14 | 0.550 | 0.94 |
| 6 | L23.H2 | 0.528 | 0.88 |
| 7 | L28.H0 | 0.476 | 0.75 |
| 8 | L22.H10 | 0.448 | 0.77 |
| 9 | L27.H19 | 0.446 | 0.80 |
| 10 | L23.H0 | 0.438 | 0.76 |
| 11 | L24.H28 | 0.414 | 0.64 |
| 12 | L19.H14 | 0.362 | 0.89 |
| 13 | L33.H15 | 0.328 | 0.47 |
| 14 | L22.H2 | 0.308 | 0.84 |
| 15 | L27.H16 | 0.302 | 0.61 |

Attention attribution by layer (sum over heads, hedged prompts): L22:0.91, L24:0.55, L31:0.47, L27:0.41, L17:0.38, L18:0.35, L30:0.22, L12:0.19

## B. Heads that carry hedge contagion (swap pairs)

111 pairs (same agent and evidence; partner hedged vs partner committed to the reference). Mean m gap (hedging partner minus reference partner) = 19.45; attribution-patching estimate summed over all heads = -36.08 (attention only; MLPs and the residual path carry the rest). Top-10 heads = 20% of the negative attribution.

| rank | layer.head | est. change in m if patched to the reference-partner run |
|---|---|---|
| 1 | L32.H5 | -2.956 |
| 2 | L21.H18 | -2.309 |
| 3 | L24.H29 | -2.253 |
| 4 | L21.H19 | -2.228 |
| 5 | L22.H10 | -1.998 |
| 6 | L28.H0 | -1.930 |
| 7 | L30.H5 | -1.789 |
| 8 | L30.H7 | -1.781 |
| 9 | L20.H15 | -1.741 |
| 10 | L27.H19 | -1.739 |
| 11 | L24.H31 | -1.606 |
| 12 | L24.H30 | -1.420 |
| 13 | L17.H4 | -1.349 |
| 14 | L22.H5 | -1.297 |
| 15 | L19.H28 | -1.268 |

Overlap of the top-20 solo hedge-writing heads (A) and top-20 contagion heads (B): 7; Spearman over all heads 0.03.

## C. Patching the contagion heads (ranked on the other fold)

Heads' outputs over the shared suffix (everything after the partner's rationale) are copied from the reference-partner run into the hedging-partner run.

| heads patched | n | share of m gap closed | P(nc) hedging partner -> patched (reference partner) | hedges -> commits |
|---|---|---|---|---|
| top1 | 111 | 0.10 (n=111) | 0.99 -> 0.99 (0.30) | 0.00 (n=110) |
| top5 | 111 | 0.42 (n=111) | 0.99 -> 0.92 (0.30) | 0.06 (n=110) |
| top10 | 111 | 0.63 (n=111) | 0.99 -> 0.74 (0.30) | 0.25 (n=110) |
| top20 | 111 | 0.82 (n=111) | 0.99 -> 0.46 (0.30) | 0.53 (n=110) |
| rand10 | 111 | 0.10 (n=111) | 0.99 -> 0.97 (0.30) | 0.02 (n=110) |
| rand20 | 111 | 0.05 (n=111) | 0.99 -> 0.99 (0.30) | 0.01 (n=110) |

## D. Mean-ablating the solo hedge-writing heads (ranked on the other fold)

The heads' outputs at the decision token are replaced by their mean over committed prompts.

| heads | FTB committed refs: P(nc) | accuracy | FTB non-committal refs: P(nc) | pilot10 C: P(insufficient) | pilot10 O: P(nc) | pilot10 Cp: P(nc) |
|---|---|---|---|---|---|---|
| base | 0.36 | 0.36 | 0.63 | 0.49 | 0.35 | 0.35 |
| top5 | 0.34 | 0.38 | 0.52 | 0.29 | 0.16 | 0.12 |
| top10 | 0.35 | 0.36 | 0.45 | 0.06 | 0.12 | 0.04 |
| top20 | 0.25 | 0.40 | 0.21 | 0.00 | 0.10 | 0.01 |
| rand20 | 0.37 | 0.34 | 0.61 | 0.52 | 0.38 | 0.35 |
