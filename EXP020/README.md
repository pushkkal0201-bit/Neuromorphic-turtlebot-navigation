# EXP-020 · Moving targets in clutter

**Motion LIF produced 470 fewer false alarm frames than the conventional motion pair rule, but detected four fewer targets.** The small detection lead from [EXP-019](../EXP019/README.md) reversed on these synthetic scenes. Both motion rules use the original 60°/s window and the same unchanged detector code.

| Detector | Detected / 2,808 | False frames / 47,608 | Median delay (ms) | Output beam events |
|---|---:|---:|---:|---:|
| Independent LIF | 858 | 2,258 | 100 | 43,047 |
| Connected LIF | 1,814 | 2,415 | 0 | 90,315 |
| Spatial or consecutive | 1,814 | 1,584 | 0 | 94,942 |
| Motion LIF | 2,066 | 3,415 | 0 | 103,018 |
| Motion pair | 2,070 | 3,885 | 0 | 124,174 |

The two motion rules tied on single crossings (432/560) and simultaneous crossings (810/1,112). Staggered crossings accounted for the difference, with 824/1,136 for motion LIF and 828/1,136 for motion pair. These totals can hide differences in which targets were detected.

## What changed under clutter?

| With eight static disks | Motion LIF hits / 351 | Motion pair hits / 351 | LIF false frames / 5,951 | Pair false frames / 5,951 |
|---|---:|---:|---:|---:|
| Clean | 281 | 281 | 0 | 0 |
| 20% missing rays | 269 | 269 | 0 | 0 |
| 2 cm range noise | 253 | 254 | 1,445 | 1,568 |
| Both | 230 | 231 | 1,113 | 1,204 |

With noise alone, adding clutter raised the motion LIF false-frame rate from 7.8% to 24.3%. Missing returns can suppress real detections and false alarms together. The lower false-frame count with missing data should be interpreted alongside recall.

## Design

A fixed scanner observes one disk or two disks moving in opposite directions on separate parallel paths. In the simultaneous condition both reach closest approach together. In the staggered condition the second reaches it 650 ms later. Disk diameters are 6, 14 and 28 mm and speeds are 0.055, 0.26, 0.83 and 1.1 m/s. Closest surface distances vary from 16.5 to 19.3 cm. Static disks remain outside 20 cm. The design does not test dense crowds or same-bearing target tracking.

Each of three paths uses 24 seeded layouts, two clutter conditions, three rates (5, 10, 20 Hz) and four sensor conditions. Gaussian range noise and independent per-ray dropout use separate random streams. The slower scans subsample the same four-second 20 Hz sequences. These 1,728 episodes reuse layouts and measurement errors across comparisons. They are correlated.

- The nearest surface owns each ray before noise. A missing return has no owner. A detection requires an alarm on a ray belonging to the specific moving target while its true surface is within 20 cm. Ownership is used only in scoring.
- Of 2,880 encounters, 72 passed between scans. All 2,808 sampled encounters had at least one available target ray. Median delay starts at the first positive scan and includes detections only.
- A false frame is any alarm when all targets are outside 20 cm. This excludes stray alerts during a true encounter. Pooled totals weight higher rates more heavily. Beam events count active output samples and do not measure energy.

## Reproduce offline

Run from EXP020 with Python 3, NumPy 1.20+ and sibling folders EXP015 to EXP019. No ROS commands are sent.

```bash
python3 -m unittest discover -v
python3 stress020.py
python3 verify020.py
```

The verifier regenerates every trial and checks pairing, scoring and the [reference summary](reference/summary.csv). In clutter_condition, 1 means clutter present. The diameter_group breakdown covers single-target episodes only. The results folder stays local.
