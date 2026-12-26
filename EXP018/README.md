# EXP-018 · Thin moving obstacles

**A 4 mm disk never produced the four simultaneous hits required by the spatial filter.** Connected LIF detected 273 of 612 sampled encounters with that disk. A conventional spatial filter with a two-scan fallback detected 266. Of the paired 4 mm cases, eight favoured connected LIF and one favoured the conventional fallback. Connected LIF raised 241 false alarm frames versus 202 out of 20,952 clear frames.

Direction mattered. Connected LIF caught 201/288 radial encounters and only 72/324 crossings at 4 mm. The conventional fallback also caught 72/324 crossings. A thin disk crossing the field of view can leave a beam before the next scan.

## All diameters

| Detector | Detected / 2,448 | False frames / 83,682 | Median delay (ms) | Output beam events |
|---|---:|---:|---:|---:|
| Raw | 2,429 | 6,868 | 0 | 187,335 |
| Independent LIF | 1,516 | 2,920 | 50 | 77,975 |
| Spatial | 1,305 | 591 | 0 | 124,198 |
| Connected LIF | 1,851 | 2,929 | 0 | 144,012 |
| Spatial or independent LIF | 1,848 | 3,022 | 0 | 147,249 |
| Two consecutive hits | 1,510 | 2,546 | 50 | 126,139 |
| Spatial or two consecutive hits | 1,842 | 2,661 | 0 | 156,227 |

Connected LIF gained ten encounters and lost one against the last row, with 268 additional false frames. The 5 Hz subset warrants a fresh replication.

| Scan rate | Sampled | Connected detections | Spatial + pair detections | Connected false frames | Spatial + pair false frames | Clear frames |
|---|---:|---:|---:|---:|---:|---:|
| 5 Hz | 768 | 509 | 506 | 298 | 352 | 12,366 |
| 10 Hz | 816 | 621 | 619 | 783 | 744 | 24,012 |
| 20 Hz | 864 | 721 | 717 | 1,848 | 1,565 | 47,304 |

## Design and scoring

A fixed scanner casts 360 ideal rays at one-degree spacing. Each four-second episode contains a disk approaching and retreating along a radius or crossing in a straight line. Its closest surface reaches 18 cm. The grid covers 4, 10, 20 and 40 mm diameters, three scan rates, speeds of 0.02, 0.15 and 0.60 m/s, Gaussian range noise of 0, 1 and 3 cm standard deviation and 12 paired time and bearing offsets. Lower rates subsample the same 20 Hz noisy rays. The 2,592 episodes share paths and noise across conditions and are correlated.

The five [EXP-017 rules](../EXP017/README.md) remain unchanged. Consecutive requires the same ray below 20 cm on two successive scans. Spatial_pair accepts either that condition or four hits among seven rays including the centre hit. The LIF time constant stays at 0.5 seconds as the scan interval changes.

Ground truth uses disk surface distance below 20 cm at scan times. The 144 episodes entirely between scans are excluded from detection rates. A detection requires any alarm during a positive frame. Delay starts at the first positive scan and includes detected cases only. A false frame is any alarm while the surface is outside the threshold. Pooled frame counts give higher rates more weight. Output counts measure active beam samples, with spikes counted for LIF outputs. They cannot establish energy savings.

This synthetic test does not model beam divergence, robot motion or hardware timing. No ROS commands are sent. The raw stop remains unchanged.

## Reproduce

Run from EXP018 with Python 3, NumPy and the sibling EXP015–EXP017 folders.

```bash
python3 -m unittest discover -v
python3 thin018.py
python3 verify018.py
```

The verifier regenerates the trials, checks pairing and alarm counts, and compares local outputs against the [252-row reference](reference/summary.csv). Local trial CSVs stay under results/. The summary axes path_width and width_hz use diameter in millimetres.
