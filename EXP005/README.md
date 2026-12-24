# EXP-005 · Randomized obstacle avoidance

Does the stop-and-pivot rule help outside the close starts used in EXP-004B?

| Controller | Contacts | Contact-free | Contact-free with ≥0.50 m travel |
|---|---:|---:|---:|
| Rule | 10 | 110/120 | 110/120 |
| SNN | 1 | 119/120 | 118/120 |
| SNN with recovery | 1 | 119/120 | 118/120 |

Recovery triggered in 9 trials. It changed no contact outcomes. Both SNNs travelled only 0.27 m in case 20-0-2, which explains the difference between the last two columns.

## Reproduce

From the repository root with Python 3.11 or 3.12 and an active virtual environment, run

```sh
cd EXP005
python -m pip install -r requirements.txt
python -m unittest discover -v
python run.py
```

Keep EXP001 through EXP004 alongside EXP005. The runner writes cases.json, trials.csv, summary.csv, paired.csv and overview.png under results/. Each run replaces those outputs. Compare with [trial records](reference/trials.csv), [group summaries](reference/summary.csv) and [paired comparisons](reference/paired.csv). The tests include trajectory agreement with 18 original EXP-004/004B runs at nominal speed.

## Design

- Seed 241226 generates ten unique layouts for each combination of three speeds (0.20, 0.30, 0.40 m/s) and four Gaussian noise standard deviations (0, 2, 5, 10 cm). Each layout has four non-overlapping circles with radii sampled uniformly from 15–35 cm inside a 4 × 3 m room. Starts have random position and heading with at least 3 cm body clearance.
- All three policies share the same start, layout and noise draws by ray and frame. Clamp negative ranges to zero. Scale both wheel speeds, including pivots, by speed / 0.30. Apply commands after one 20 ms frame. Stop at sampled contact or 12 s.
- The primary endpoint is contact. The guarded SNN avoided nine contacts relative to the rule controller and added zero (7.5 percentage points, two-sided exact McNemar p = 0.00390625). Against the original SNN there were no discordant pairs, so this sample gives no evidence of added benefit. Comparisons are exploratory. The rule controller lacks the SNN's steering memory and smoothing.
- Speed and noise groups use different layouts. Group differences can reflect geometry. Motor spikes count activity until termination. Path length can include loops. No goal arrival, physical energy or real-world safety was tested.

## Inspect the shared collision

In case 30-10-3 both SNNs hit at 1.54 s without triggering a stop. The rule controller hit at 2.40 s. A post-hoc replay with the same layout and random seed gave the guarded SNN minimum clearances of 10.3, 5.9 and 3.0 mm at 0, 2 and 5 cm noise respectively. At 10 cm it made contact. This single replay motivates testing more noise seeds.

Run inside EXP005 to repeat the diagnostic.

```sh
python -c "import run; c=next(c for c in run.cases() if c['case']=='30-10-3'); print([run.simulate(dict(c,noise_cm=n),'guarded') for n in run.NOISE])"
```
