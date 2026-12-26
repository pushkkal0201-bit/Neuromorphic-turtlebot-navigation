# EXP-019 · Following a target across LiDAR beams

**Sharing recent evidence across rays raised detection of 4 mm crossings from 72 to 215 out of 324 for connected LIF.** A conventional motion window caught 216. On those crossings, motion LIF produced 38 false alarm frames against 57 for the conventional window, out of 8,448 clear frames. Both motion methods had a 100 ms median delay among detections.

## Matched results

| Method | Detected / 2,448 | False frames / 83,682 | Median delay (ms) | Output beam events |
|---|---:|---:|---:|---:|
| Independent LIF | 1,516 | 2,920 | 50 | 77,975 |
| Connected LIF | 1,851 | 2,929 | 0 | 144,012 |
| Spatial or consecutive | 1,842 | 2,661 | 0 | 156,227 |
| Motion LIF | 2,068 | 3,536 | 0 | 153,025 |
| Motion pair | 2,064 | 4,432 | 0 | 178,781 |

Motion LIF gained 220 encounters and lost three against connected LIF, at a cost of 607 more false frames. Against motion pair it gained nine and lost five with 896 fewer false frames. The four-encounter net lead is small and changes direction at 5 Hz.

| Rate | Sampled | Motion LIF detections | Motion pair detections | LIF false frames | Pair false frames | Clear frames |
|---|---:|---:|---:|---:|---:|---:|
| 5 Hz | 768 | 617 | 618 | 421 | 610 | 12,366 |
| 10 Hz | 816 | 690 | 688 | 973 | 1,262 | 24,012 |
| 20 Hz | 864 | 761 | 758 | 2,142 | 2,560 | 47,304 |

## How the comparison works

Both motion rules use a symmetric window of 60 degrees per second, an exploratory choice. This allows shifts of up to 12, 6 or 3 rays at 5, 10 or 20 Hz. The window wraps around zero. Neither rule estimates direction or tracks object identity.

- Motion LIF starts from the [connected model](../EXP017/README.md). At a current hit, take the larger of the ray's own residual voltage and the maximum residual among previous hits in the window. Apply exponential decay, add the current spatial input and reset firing rays. The same evidence may reach multiple rays.
- Motion pair keeps the four-of-seven spatial rule. A current hit also fires if any ray in the window had a hit one scan earlier. Both motion methods require a current return below 20 cm.

The [EXP-018 grid](../EXP018/README.md) supplies 2,592 synthetic episodes. Ground truth is sampled surface distance below 20 cm. The 144 encounters between scans are excluded from detection counts. Delay starts at the first positive scan and excludes misses. A false frame is any alarm in a clear scan. Faster rates contribute more frames. Conditions share geometry and noise, so these are paired descriptive results on previously studied scenes. Fresh cluttered scenes should test whether unrelated returns trigger the motion window.

## Run offline

Use Python 3 and NumPy 1.20 or newer with EXP015 through EXP018 alongside EXP019. From this directory run

```bash
python3 -m unittest discover -v
python3 motion019.py
python3 verify019.py
```

The verifier replays every case, checks paired outputs and compares local CSVs against the [reference summary](reference/summary.csv) and 108 EXP-018 baseline rows. Output events count active beam samples. Only LIF methods emit spikes.

Local timings in results/timings.csv report median wall time per scan across five rotating-order batches after one warm-up. Each batch includes twelve 4 mm crossing sequences, including input validation and excluding scene generation. In one development run motion LIF took 40.8 microseconds per scan and motion pair took 12.2. The pair implementation processes whole arrays while LIF steps through time. These numbers depend on implementation and machine. They do not establish energy savings or real-time performance. No ROS commands are sent.
