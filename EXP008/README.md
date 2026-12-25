# EXP-008 · Can the robot tell an open corridor from a blocked turn?

**The path gate finished 114 of 180 reserved test cases.** It recovered six finishes versus EXP007 selective activation and lost none. All six gains came from one hidden-obstacle geometry (pair 4), mirrored and tested at three noise levels. The experiment provides limited evidence of improvement beyond that geometry.

| Test policy | Finished | Blocked | Close stops | Mean minimum gap | Events per active frame |
|---|---:|---:|---:|---:|---:|
| Fixed 3 | 112 | 12 | 56 | 11.50 cm | 3.00 |
| Fixed 7 | 72 | 90 | 18 | 15.72 cm | 7.00 |
| EXP007 selective | 108 | 6 | 66 | 11.86 cm | 6.35 |
| Wide start | 72 | 90 | 18 | 15.72 cm | 5.83 |
| Path gate | 114 | 6 | 60 | 12.25 cm | 6.30 |

Wide start reproduced every fixed-seven command with 16.76% fewer input events. Both struggled in corridors. Stopping earlier can inflate average minimum clearance. The path gate used 96,261 inputs against 96,410 for selective and 92,631 for fixed seven.

| Test subset | EXP007 selective | Path gate |
|---|---:|---:|
| Hidden obstacle | 31/60 | 37/60 |
| Asymmetric passage | 36/60 | 36/60 |
| Corridor | 41/60 | 41/60 |
| No noise | 40/60 | 42/60 |
| 1 cm noise | 39/60 | 41/60 |
| 3 cm noise | 29/60 | 31/60 |

The scene and noise groups partition the same 180 cases in two ways. The drop at 3 cm motivates testing noise handling with the existing stop thresholds preserved.

## Reproduce offline

Run in EXP008 with Python 3 and NumPy. No ROS process or Gazebo world is needed. Progress prints every 18 cases.

```bash
python3 -m unittest discover -v && python3 robustness.py && python3 verify.py
```

The program writes results/trials.csv and results/summary.csv. Verification checks the case keys, rebuilds the aggregates and compares them with [all reference rows](reference/summary.csv). Each row of trial data includes the seed, initial turn, override flag, outcome, minimum estimated gap and event counts. Reconstruct exact boxes with cases(split) in robustness.py.

## What changes at the first turn?

- **Fixed 3 and fixed 7** use the corresponding EXP006H sector counts throughout.
- **Selective** repeats EXP007. It expands on a three-sector tie at the first turn, then whenever the nearest scan return is within 55 cm.
- **Wide start** always uses seven inputs on the first scan, then follows the selective proximity rule. The initial choice has a lasting effect because the robot commits to one direction.
- **Path gate** starts with the wide-start choice. It projects finite LiDAR returns onto two candidate line segments, each 2.5 m long at ±0.8 radians. If their minimum point-to-segment distances differ by more than 4 cm, the controller chooses the roomier side. This geometric override uses the full scan. It can miss occluded obstacles and it cannot choose a third path.

All variants use the same forward controller, speed limits and stop rules. The simulator replaces EXP006H's single-flank scene alignment check with an exact starting pose and initial clearance checks. It still uses the original first-turn selector and motion loop. The input count includes the initial neural decision even when the geometric rule overrides it. It excludes computation on the raw scan. Fewer events can also reflect earlier stops. Compare events per active frame alongside totals. No energy or processor measurements were taken.

## Evaluation design

The front square stays at (0.8, 0) m. Each obstacle is a 40 cm square. The three families are a distant ±45° return paired with a nearer off-axis obstacle, asymmetric passages with different flank ranges, and a short diagonal corridor built from two stepped walls with the other side obstructed. Each scene has a mirrored counterpart.

Pilot seed 8001 and development seed 8002 informed the path rule. Test seed 8031 was reserved for evaluation. The test set has 10 base geometries per family, two orientations and three noise levels (0, 1 and 3 cm standard deviation). The 180 test cases share 30 base geometries. They are correlated. Noise uses the same random draws across controllers and scales them across noise levels.

The planar simulator uses 0.2 s steps and perfect odometry. FINISH means crossing the forward threshold at x ≥ 1.25 m while passing heading and front-range checks. BLOCKED means the heading or front-range check failed. CLOSE_STOP means a raw scan or estimated clearance crossed a stop threshold. A stop does not establish contact. Mean minimum gap uses a 15 cm disk and includes stopped runs.
