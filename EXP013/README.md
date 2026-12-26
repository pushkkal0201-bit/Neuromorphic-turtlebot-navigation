# EXP-013 · What triggered the corridor stops?

The original hybrid controller stopped for proximity in 33 of 124 EXP-012 runs. **29 stops involved one beam below 20 cm.** The other four had multiple separated beams. No stop had adjacent low beams, including across the scan boundary.

| EXP-012 cohort | Runs | Finished | Blocked | Proximity stops | Single beam | Redraws below 20 cm |
|---|---:|---:|---:|---:|---:|---:|
| Earlier corridors | 40 | 32 | 0 | 8 | 8 | 106/800 |
| Fresh corridors | 84 | 53 | 6 | 25 | 21 | 585/2,500 |

## Interpretation

At all 33 stopped poses the clean simulated scan stayed at or above 20 cm and the geometric body gap stayed at or above 6 cm. The noisy minimum crossed the threshold. This identifies the immediate cause of the stop. It cannot establish what would have happened if the robot had continued.

After stopping, an independent simulation of 100 scans per frozen pose found another low beam in 691 of 3,300 scans. The longest streak on one beam was two consecutive samples. These redraws assume independent Gaussian noise. They are conditional on the stopped poses and exclude the original triggering sample. They do not measure real sensor persistence or a navigation failure rate.

A counterexample in the test suite places a synthetic disk of 2 mm radius on a beam 18 cm away. Just one beam detects it, even without noise. Discarding isolated readings could therefore hide a real obstacle. The existing raw stop check remains unchanged.

## Reproduce

From the repository root, use Python 3 and NumPy. No ROS, Gazebo or movement commands are involved.

```bash
cd EXP013 && python3 -m unittest discover -v && python3 audit013.py && python3 verify013.py
```

The audit reconstructs each hybrid trajectory from EXP-012 seeds and checks all original output fields. It compares the final scan to an unperturbed scan at the same pose, counts adjacent low beams on the circular scan, and generates independent redraws from seed pair (130026, trial seed). Sensor and body clearance distances have different origins. The two redraw columns are blank for finishes and heading or path blocks.

[Per-run audit](reference/audit.csv) · [Noise breakdown](reference/summary.csv) · [Original study](../EXP012/README.md)

Next test the persistence assumption with stationary Gazebo scans at known clearances and a narrow target, keeping motion disabled.
