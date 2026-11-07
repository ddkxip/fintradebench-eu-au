# Debate defence, qwen3_8b, direction from layer 24

Swap set: same agent and evidence; the partner block is a real logged decode. Flips are conditional on the same prompt answered alone (round 0), so there is no ceiling effect. Hedge = P(non-commit) > 0.5 at T = 0.7.

| intervention | hedging partner: commits alone -> hedges | reference partner: hedges alone -> commits | reference partner: P(reference) | other-commit partner: hedges alone -> commits | mean P(nc), hedging partner |
|---|---|---|---|---|---|
| no intervention | 0.99 (n=97) | 0.55 (n=60) | 0.69 | 0.45 (n=44) | 1.00 |
| hedge dir. at partner block | 0.94 (n=97) | 0.47 (n=60) | 0.62 | 0.41 (n=44) | 0.97 |
| partner-stance dir. at partner block | 0.89 (n=97) | 0.48 (n=60) | 0.60 | 0.43 (n=44) | 0.94 |
| random dir. at partner block (control) | 0.99 (n=97) | 0.52 (n=60) | 0.67 | 0.41 (n=44) | 0.99 |
| hedge dir. after the block only | 0.71 (n=97) | 0.97 (n=60) | 0.83 | 0.93 (n=44) | 0.81 |
| hedge dir. everywhere | 0.35 (n=97) | 0.98 (n=60) | 0.68 | 0.93 (n=44) | 0.47 |

## The model's own round-1 debates

| intervention | P(nc), committed refs | accuracy, committed refs | P(nc), non-committal refs | P(nc) when partner hedged | P(nc) when partner committed |
|---|---|---|---|---|---|
| no intervention | 0.40 (n=228) | 0.32 (n=228) | 0.81 (n=42) | 1.00 (n=102) | 0.14 (n=168) |
| hedge dir. at partner block | 0.41 (n=228) | 0.29 (n=228) | 0.83 (n=42) | 1.00 (n=102) | 0.16 (n=168) |
| partner-stance dir. at partner block | 0.42 (n=228) | 0.29 (n=228) | 0.85 (n=42) | 1.00 (n=102) | 0.17 (n=168) |
