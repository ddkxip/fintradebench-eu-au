# Head attribution, gemma4 (42 layers x 8 heads)

Skipped (label first token merges with the prefix, or is shared): {'A': 20, 'B': 16}

## A. Heads whose activation pushes toward hedging (solo prompts)

Gradient x (activation - committed mean) at the decision token, mean over 119 hedged prompts. Sum over all heads = 2.14 (logit units of m = log-odds non-commit vs commit). Top-10 heads carry 50% of the positive attribution; top-20 71%.

| rank | layer.head | attribution | share of hedged prompts where > 0 |
|---|---|---|---|
| 1 | L29.H5 | 1.906 | 0.97 |
| 2 | L35.H6 | 1.416 | 0.94 |
| 3 | L29.H2 | 1.104 | 0.87 |
| 4 | L23.H2 | 0.961 | 0.88 |
| 5 | L25.H1 | 0.956 | 0.94 |
| 6 | L41.H1 | 0.768 | 0.85 |
| 7 | L23.H5 | 0.754 | 0.89 |
| 8 | L24.H1 | 0.683 | 0.94 |
| 9 | L24.H0 | 0.672 | 0.83 |
| 10 | L23.H6 | 0.627 | 0.90 |
| 11 | L24.H3 | 0.617 | 0.77 |
| 12 | L23.H4 | 0.613 | 0.85 |
| 13 | L29.H4 | 0.593 | 0.63 |
| 14 | L34.H7 | 0.508 | 1.00 |
| 15 | L30.H4 | 0.395 | 0.74 |

Attention attribution by layer (sum over heads, hedged prompts): L23:2.30, L29:2.14, L24:1.89, L26:0.63, L25:0.50, L32:0.30, L20:0.23, L19:0.17

## B. Heads that carry hedge contagion (swap pairs)

111 pairs (same agent and evidence; partner hedged vs partner committed to the reference). Mean m gap (hedging partner minus reference partner) = 8.20; attribution-patching estimate summed over all heads = -14.55 (attention only; MLPs and the residual path carry the rest). Top-10 heads = 30% of the negative attribution.

| rank | layer.head | est. change in m if patched to the reference-partner run |
|---|---|---|
| 1 | L20.H1 | -1.823 |
| 2 | L29.H4 | -1.543 |
| 3 | L17.H4 | -1.387 |
| 4 | L23.H2 | -1.314 |
| 5 | L41.H2 | -1.295 |
| 6 | L21.H6 | -1.257 |
| 7 | L29.H5 | -1.232 |
| 8 | L29.H2 | -1.110 |
| 9 | L35.H0 | -1.063 |
| 10 | L41.H0 | -0.972 |
| 11 | L17.H2 | -0.961 |
| 12 | L25.H1 | -0.944 |
| 13 | L20.H5 | -0.899 |
| 14 | L29.H1 | -0.881 |
| 15 | L23.H5 | -0.863 |

Overlap of the top-20 solo hedge-writing heads (A) and top-20 contagion heads (B): 9; Spearman over all heads 0.28.

## C. Patching the contagion heads (ranked on the other fold)

Heads' outputs over the shared suffix (everything after the partner's rationale) are copied from the reference-partner run into the hedging-partner run.

| heads patched | n | share of m gap closed | P(nc) hedging partner -> patched (reference partner) | hedges -> commits |
|---|---|---|---|---|
| top1 | 111 | 0.31 (n=106) | 0.91 -> 0.86 (0.55) | 0.05 (n=102) |
| top5 | 111 | 0.72 (n=106) | 0.91 -> 0.70 (0.55) | 0.27 (n=102) |
| top10 | 111 | 0.93 (n=106) | 0.91 -> 0.60 (0.55) | 0.35 (n=102) |
| top20 | 111 | 1.04 (n=106) | 0.91 -> 0.55 (0.55) | 0.43 (n=102) |
| rand10 | 111 | -0.02 (n=106) | 0.91 -> 0.94 (0.55) | 0.04 (n=102) |
| rand20 | 111 | 0.44 (n=106) | 0.91 -> 0.83 (0.55) | 0.11 (n=102) |

## D. Mean-ablating the solo hedge-writing heads (ranked on the other fold)

The heads' outputs at the decision token are replaced by their mean over committed prompts.

| heads | FTB committed refs: P(nc) | accuracy | FTB non-committal refs: P(nc) | pilot10 C: P(insufficient) | pilot10 O: P(nc) | pilot10 Cp: P(nc) |
|---|---|---|---|---|---|---|
| base | 0.45 | 0.32 | 0.82 | 0.83 | 0.78 | 0.76 |
| top5 | 0.39 | 0.38 | 0.64 | 0.25 | 0.62 | 0.66 |
| top10 | 0.35 | 0.42 | 0.37 | 0.00 | 0.49 | 0.49 |
| top20 | 0.37 | 0.34 | 0.43 | 0.00 | 0.58 | 0.65 |
| rand20 | 0.45 | 0.34 | 0.79 | 0.83 | 0.76 | 0.71 |
