# EXP-011 · Does spike encoding change completion?

Both controllers completed **112 of 120** matched offline cases (93.3%). They finished the same cases, although their command sequences differed in 67 pairs.

| Layout | Raw ranges | Hybrid SNN | Mean minimum gap, raw / hybrid |
|---|---:|---:|---:|
| Staggered obstacles | 40/40 | 40/40 | 19.78 / 19.89 cm |
| Funnel | 40/40 | 40/40 | 15.84 / 15.83 cm |
| Narrow corridor | 32/40 | 32/40 | 12.28 / 12.12 cm |

## What stopped the robot?

All eight unfinished pairs occurred in corridors at 3 cm noise. Across both controllers, 15 runs reached CLOSE_STOP. The noisy minimum beam fell below 20 cm while the corresponding clean scan minimum exceeded 25 cm at every terminal pose. The remaining raw run hit BLOCKED at a heading magnitude of 0.64878 rad, just outside the 0.65 rad lower bound. A clean terminal scan alone cannot establish whether continuing would have been safe. All stop limits remain unchanged.

## Experiment design

- Reuse the EXP-010A geometry generators with seed 110026. Each family has four base layouts and their reflections. Each orientation gets one clean run and two independent draws at each of 1 and 3 cm Gaussian range noise. The 120 cases share 12 base layouts.
- Pair both controllers on identical boxes and additive noise indexed by step and beam. Recompute ranges at each controller's pose. Both use the EXP-009 geometric gate, heading planner, adaptive sector count, kinematics and stop checks.
- Hybrid runs the original dynamic policy. Raw replaces the initial spike decision with a direct comparison of sector minima and replaces the motor correction with binary half-metre thresholds. These replacements are scoped to one serial run per worker. This isolates the spiking components within a shared planner.
- A finish crosses x = 1.25 m with the inherited passage checks satisfied. The gap is the minimum sampled disk-to-box clearance through termination. Path length integrates commanded speed over 0.2 s steps. Both averaged 1.8407 m on finishes.
- Hybrid generated 50,253 encoded inputs and 5,696 motor spikes. Raw uses no spike encoding. Counts exclude geometric planning and do not measure power. This offline comparison cannot establish hardware efficiency or general equivalence.

## Reproduce from the repository root

Use Python 3 and NumPy. Gazebo and ROS are unnecessary.

```bash
cd EXP011 && python3 -m unittest discover -v && python3 paired.py && python3 verify011.py
```

Local outputs go to `results/`. Verification checks case identity and ordering, recomputes the summary, replays all incomplete trials and compares the three CSVs against the reference.

[Summary](reference/summary.csv) · [Trial data](reference/trials.csv) · [Terminal scan audit](reference/stops.csv)
