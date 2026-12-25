# EXP-006F · How many angles does the first turn need?

**Seven sectors were the smallest tested configuration to finish both sets.** Adding the ±30° pair recovered all 19 missed finishes on the original layouts. Adding ±60° recovered seven more on the new layouts. Adding ±75° resolved more ties but yielded no additional finishes.

| Sectors | Cumulative directions | Original finishes | New finishes | New ties | Input events per decision |
|---:|---|---:|---:|---:|---:|
| 3 | 0°, ±45° | 101/120 | 112/120 | 92 | 3 |
| 5 | add ±30° | 120/120 | 113/120 | 70 | 5 |
| 7 | add ±60° | 120/120 | 120/120 | 24 | 7 |
| 9 | add ±75° | 120/120 | 120/120 | 8 | 9 |

[Grouped results](reference/summary.csv) · [Previous encoding comparison](../EXP006E/README.md)

## Reproduce

Run from EXP006F with Python 3 and NumPy. This is an offline simulation. It requires neither Gazebo nor an active ROS session.

```bash
python3 -m unittest discover -v && python3 coverage_study.py
```

The program writes results/trials.csv with the layout, seed, side ticks, turn, stop reason and sampled minimum clearance for all 960 comparisons. results/summary.csv should match reference/summary.csv.

## What was held constant?

- The original 120 cases reuse EXP006D seed 625 and mirrored near, far and offset layouts. The new set uses seed 60607 and 60 new mirrored pairs. The second box centre is 1.35–2.85 m from the start at an angle of 15–80° on either side. Each mirror has its own noise seed. All four configurations share the same scan and noise sequence within a case.
- Each sector takes the median over ±5° from the same 360-ray scan. Ranges cap at 3.5 m. Extra sectors sample more of that scan without changing the simulated sensor. The nested design changes both count and placement, so the result applies to these tested angle sets.
- The EXP006E adaptive scale is shared across all selected bearings. Each emits one latency event. The earliest tick on each side represents its closest sampled obstacle. The side with more space wins, with ties going left. One LIF motor spikes in the 20 ms decision frame. This is a hybrid first-turn controller with a deterministic side comparison.
- Only the initial direction changes. EXP006C supplies the turn, pass, finish and stop rules in the EXP006D planar simulator. The original three sectors still govern arming and forward clearance. Every configuration retains the full-scan close-return veto. Identical turns in a case reuse the same deterministic trajectory.
- Completion requires reaching x ≥ 1.45 m under the heading and clearance checks. A sampled geometric overlap counts as contact. All 34 incomplete comparisons stopped on a close laser return. No contacts were recorded.

## Interpretation

Seven inputs use 22% fewer input events than nine, and four more than three. The last event arrived at 19 ms on average for all configurations. These counts cover the initial decision only. They cannot establish lower power consumption or faster execution.

A tie can occur in an open path. Seven sectors still tied in 24 new cases. Both sets use two static boxes, a fixed start and the same motion policy. Test a mirrored ±60° obstacle in Gazebo before drawing conclusions about live navigation. Earlier three-sector probe CSVs omit the extra angles, so this requires fresh scans.
