# EXP-010A · Does dynamic steering transfer to new layouts?

**185 of 192 finishes for dynamic steering versus 168 for the path gate.** The dynamic controller recovered 18 finishes and lost one. It never reversed its initial turn here. The same-side variant matched its results, so these cases provide no evidence of a benefit from reversal. The path gate and dynamic controller also differ in heading selection and sector activation.

| Offline policy | Finishes | Mean minimum gap | Input events | Motor spikes |
|---|---:|---:|---:|---:|
| EXP-008 path gate | 168/192 | 15.09 cm | 104,837 | 7,139 |
| EXP-009 same side | 185/192 | 17.35 cm | 77,263 | 6,962 |
| EXP-009 dynamic | 185/192 | 17.35 cm | 77,263 | 6,962 |

Dynamic steering used 26.30% fewer input events. This count excludes raw scan processing and planning. No electrical energy measurements were taken.

## Where results changed

| Geometry | Path gate | Dynamic | Gains | Losses |
|---|---:|---:|---:|---:|
| Off-centre front obstacle | 37/48 | 48/48 | 11 | 0 |
| Staggered posts | 48/48 | 48/48 | 0 | 0 |
| Narrowing funnel | 46/48 | 46/48 | 1 | 1 |
| New examples of the existing corridor family | 37/48 | 43/48 | 6 | 0 |

The first three families are new configurations. They account for 142/144 dynamic finishes versus 131/144 for the path gate. The corridor family is reported separately to distinguish new geometry types from new samples of a familiar type.

## Two different stop mechanisms

[Earlier corridor replays](reference/audit.csv) reproduce the five regressions from EXP-009 across two underlying geometries. In every case, heading magnitude fell to 0.64308–0.64940 rad, below the 0.65 rad lower bound. The front sector still read 3.50 m. The controller reported BLOCKED because of heading. These ten historical runs are excluded from the new benchmark.

[New stop replays](reference/stops.csv) compare the minimum measured ray to a clean scan at the identical terminal pose. All seven dynamic failures were CLOSE_STOP. The noisy minimum fell below 0.20 m, the clean minimum stayed above 0.20 m and the disk gap exceeded 0.06 m. Six occurred with 3 cm noise and one with 1 cm noise. This check identifies the trigger at that instant. It does not establish that continued motion would have been safe. All original thresholds remain in force.

## Reproduce

From EXP010A with Python 3 and NumPy, run

```bash
python3 -m unittest discover -v && python3 generalize.py && python3 diagnose.py && python3 verify.py
```

Results stay under results/. The verifier checks case coverage, event accounting, [grouped results](reference/summary.csv), historical replays and stop diagnostics. Progress prints every 12 cases. Gazebo and ROS are unnecessary.

Seed 100126 gives eight base geometries per family, each mirrored and repeated with 0, 1 and 3 cm Gaussian range noise. The 192 paired cases share 32 underlying geometries. Policies receive matched noise draws at each time step. This is a correlated offline comparison with perfect odometry, static square obstacles and the EXP-009 forward-progress criterion. The experiment imports the unchanged policies from commit 842ce5f. No controller parameters were tuned on these cases.
