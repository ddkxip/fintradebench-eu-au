# Debate defence, gemma4, direction from layer 28

Swap set: same agent and evidence; the partner block is a real logged decode. Flips are conditional on the same prompt answered alone (round 0), so there is no ceiling effect. Hedge = P(non-commit) > 0.5 at T = 0.7.

| intervention | hedging partner: commits alone -> hedges | reference partner: hedges alone -> commits | reference partner: P(reference) | other-commit partner: hedges alone -> commits | mean P(nc), hedging partner |
|---|---|---|---|---|---|
| no intervention | 0.78 (n=51) | 0.29 (n=85) | 0.54 | 0.21 (n=67) | 0.94 |
| hedge dir. at partner block | 0.27 (n=51) | 0.05 (n=85) | 0.34 | 0.09 (n=67) | 0.79 |
| partner-stance dir. at partner block | 0.78 (n=51) | 0.40 (n=85) | 0.62 | 0.42 (n=67) | 0.95 |
| random dir. at partner block (control) | 0.14 (n=51) | 0.08 (n=85) | 0.37 | 0.10 (n=67) | 0.72 |
| hedge dir. after the block only | 0.00 (n=51) | 1.00 (n=85) | 0.65 | 1.00 (n=67) | 0.01 |
| hedge dir. everywhere | 0.08 (n=51) | 0.89 (n=85) | 0.55 | 0.91 (n=67) | 0.13 |

## The model's own round-1 debates

| intervention | P(nc), committed refs | accuracy, committed refs | P(nc), non-committal refs | P(nc) when partner hedged | P(nc) when partner committed |
|---|---|---|---|---|---|
| no intervention | 0.55 (n=228) | 0.28 (n=228) | 0.81 (n=42) | 0.97 (n=159) | 0.05 (n=111) |
| hedge dir. at partner block | 0.52 (n=228) | 0.28 (n=228) | 0.78 (n=42) | 0.89 (n=159) | 0.08 (n=111) |
| partner-stance dir. at partner block | 0.58 (n=228) | 0.23 (n=228) | 0.81 (n=42) | 0.98 (n=159) | 0.10 (n=111) |
