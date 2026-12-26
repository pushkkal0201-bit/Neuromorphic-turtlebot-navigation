# EXP-021 · Adaptive firing thresholds near the range boundary

**Adaptive motion LIF detected the same 2,078 targets as fixed motion LIF while reducing false alarm frames from 2,973 to 2,494 (16.1%).** Raising the threshold everywhere cut false alarms further but lost 534 detections on net.

| Detector | Hits / 2,872 | False frames / 49,160 | Median delay (ms) | Output beam events |
|---|---:|---:|---:|---:|
| Motion LIF, fixed 1.60 | 2,078 | 2,973 | 0 | 105,818 |
| Motion LIF, fixed 2.05 | 1,544 | 1,966 | 100 | 67,239 |
| Adaptive motion LIF | 2,078 | 2,494 | 0 | 104,472 |
| Conventional motion pair | 2,078 | 3,469 | 0 | 125,424 |

Matched target IDs showed zero gains and zero losses for adaptive versus fixed 1.60. Among those detections, two were 200 ms later and four were earlier. With clutter and 2 cm noise, false frames fell from 1,212 to 947 out of 6,145. Adding 20% missing readings gave 932 versus 736 out of 6,145.

## Rule and experiment

Each beam starts with a history score of zero. After each scan it updates an exponential moving average of whether the return was in [20, 26) cm, with a 0.4 second time constant. Missing readings contribute zero. When the prior score is at least 0.35 and the current hit is in [18, 20) cm, the firing threshold rises from 1.60 to 2.05. Closer hits use the original threshold. These are exploratory choices. The motion window, leak and reset follow [EXP-019](../EXP019/README.md).

This offline replay uses [EXP-020](../EXP020/README.md) with seeds 24–47 replacing 0–23. The 1,728 episodes vary target timing, clutter, scan rate, noise and missing rays. The geometry family stays the same and conditions reuse layouts. Eight of 2,880 encounters fell between scans. Twelve sampled targets had no available return and count as misses. Scoring requires a hit on the target's own beam. A false frame means any alarm when no target is within 20 cm. Delay starts at the first positive scan for detected targets only.

## Limits and cost

Both adaptive and fixed 1.60 caught only 368/960 encounters at 6 mm diameter and 376/712 at 1.1 m/s. Testing a real target approaching on a beam previously occupied by clutter would probe the risk of suppressing genuine hits. No robot commands or stop thresholds were changed.

One development run measured 67.3 microseconds per scan for adaptive versus 51.4 for fixed 1.60. The script times detector calls on twelve sequences, with one warm-up and four rotating-order batches. The local median includes validation and excludes scene generation. Runtime depends on hardware. Output counts do not establish energy savings.

## Reproduce

From EXP021 with Python 3, NumPy 1.20+ and sibling folders EXP015 through EXP020 run

```bash
python3 -m unittest discover -v
python3 adaptive021.py
python3 verify021.py
```

The verifier regenerates each case and compares the saved trials, [summary](reference/summary.csv) and [per-target groups](reference/targets.csv). The summary diameter_group rows cover single-target scenes only. The target file includes both objects in two-target scenes. Timings stay local and are excluded from exact comparisons.
