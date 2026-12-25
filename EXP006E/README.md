# EXP-006E · Does the encoder need to adapt?

**Extending the range recovered 21 finishes in 120 paired offline cases.** A simple full-range linear code matched the adaptive code on every turn. Adaptation helped reconstruct short distances in a clean synthetic sweep, but provided no additional finishes here.

| First-turn input | Near | Far | Offset | Total | Disagreements with raw |
|---|---:|---:|---:|---:|---:|
| Raw sectors | 40 | 40 | 21 | 101 | 0 |
| Original fixed | 40 | 20 | 20 | 80 | 21 |
| Full linear | 40 | 40 | 21 | 101 | 0 |
| Logarithmic | 40 | 40 | 21 | 101 | 0 |
| Linear with reserved maximum | 40 | 40 | 21 | 101 | 0 |
| Adaptive | 40 | 40 | 21 | 101 | 0 |

Each column of layouts contains 40 cases. All methods recorded zero contacts under the existing stop rules. An early stop counts as an incomplete run. In 39 offset cases both side readings tied even before encoding. Improving angular coverage is the next hypothesis to test.

## Reproduce offline

From this directory with Python 3 and NumPy installed, run

```bash
python3 -m unittest discover -v && python3 run.py
```

The program reads the local EXP006D results/trials.csv if present. Use `python3 run.py --regenerate` to rebuild the 360 underlying trajectories in memory from seed 625. It writes trials.csv, summary.csv and noise.csv under results/. No ROS installation or robot connection is required.

Any local EXP006D/results/probe_*.csv files are replayed automatically. To limit replay to specific files, use `python3 run.py --replay ../EXP006D/results/probe_far-left_*.csv`. Each replay CSV compares fresh first-frame decisions with the recorded SNN and raw rule. Repeated stationary scans describe steering consistency only. The reference tables contain offline results only.

## What changed

- Use the same three sector medians as [EXP-006D](../EXP006D/README.md). Subtract 0.15 m and floor at zero for a radial gap proxy. The capped 3.50 m input stands for a maximum reading or missing return.
- Each encoded sector emits one event at ticks 10 through 190 on a 0.1 ms grid within 20 ms. The original code saturates at 2 m gap. For example, 2.50 and 3.50 m both become tick 190, so the left tie rule hides the difference.
- Full linear spans 0–3.35 m. Log uses log(1 + gap) normalized by log(1 + 3.35), with gaps in metres. The reserved control dedicates tick 190 to the maximum and spreads numeric gaps over ticks 10–189.
- Adaptive uses the same reserved tick. It selects 2 m if every uncapped gap fits, otherwise 3.35 m. All three sectors share one scale per scan. Decoding needs one extra mode bit. Comparing two ticks within a scan needs no scale bit.
- Restrict decisions to the original starting envelope, front 0.54–0.76 m and both sides above 1 m. The front trigger is active and side inputs are outside the original brake band. The larger side tick selects the turn, with ties going left. The selected EXP004 motor receives a 16 mV jump at the front tick in a simulated frame. This uses the complete input tuple before simulating motor activity.
- EXP006C commits to one turn. We reuse the EXP006D trajectory for the same case, seed and direction, checking agreement on outcome, minimum gap and duration wherever multiple trajectories match. Missing branches stop the analysis. Original fixed and raw decisions are checked against the recorded baselines. This estimates the effect of changing only the first turn and does not test continuous neural control.

## Precision and cost

[Paired results](reference/summary.csv) report reconstruction error against observed capped gaps including no-returns. Each encoded choice produced three input events and one motor spike. Mean last input time was 19 ms for each encoder. These frame counts and timestamps do not measure energy, execution time or end-to-end latency.

[Separate noise sweep](reference/noise.csv) varies the left range from 0.15 to 3.49 m in 1 mm steps, with front 0.65 and right 3.50 m. Add matched Gaussian noise to the left range only (seed 606, one draw per distance, scaled to each noise level), then clip to sensor limits. Score left gap against clean truth. Near includes gaps up to 2 m.

| Clean mean absolute error | Near (cm) | Far (cm) |
|---|---:|---:|
| Original fixed | 0.278 | 67.050 |
| Full linear | 0.465 | 0.465 |
| Logarithmic | 0.409 | 0.752 |
| Reserved | 0.468 | 0.467 |
| Adaptive | 0.279 | 0.467 |

At 10 cm noise standard deviation, both adaptive and full linear have about 7.93 cm near error. The clean precision gain is small relative to this noise. A distant uncapped return in another sector can force wide mode and remove the near advantage.
