# EXP-017 · Can neighbouring LiDAR beams recover brief encounters?

In this offline replay, **four nearby hits in one scan** detected 917 of 948 sampled encounters. Independent LIF neurons detected 468. The simpler spatial rule also produced fewer false alarm frames than either method that combined space and time.

## Paired replay

Each method sees the same 720 synthetic episodes from [EXP-016](../EXP016/README.md). Of 1,008 encounters, 60 fell entirely between scans and are excluded from detection rates. Delay starts at the first sampled positive frame and includes detected encounters only.

| Method | Detected / 948 | One scan / 300 | False frames / 27,450 | Median delay | Active immediately after exit / 804 |
|---|---:|---:|---:|---:|---:|
| Raw | 948 | 300 | 619 | 0 ms | 202 |
| Independent LIF | 468 | 0 | 71 | 200 ms | 45 |
| Spatial | 917 | 269 | 70 | 0 ms | 36 |
| Connected LIF | 917 | 269 | 105 | 0 ms | 50 |
| Combined | 917 | 269 | 119 | 0 ms | 64 |

All three neighbourhood methods detected all 648 encounters lasting at least two scans. Their remaining 31 misses occurred in single-scan encounters. A zero median means detection on the first sampled frame for at least half of detections. Processing time was not measured.

## Rules

- Raw flags each range strictly below 20 cm. Independent LIF uses [EXP-015](../EXP015/README.md) unchanged.
- Spatial requires a hit on the central ray and at least four hits among that ray and its three neighbours on either side. Indices wrap across 359° and 0°.
- Connected LIF decays each ray's voltage exponentially with a 0.5 s time constant. On a hit it adds 1 plus 0.2 per other hit in that window. A voltage of at least 1.6 triggers a spike and resets the voltage. Four simultaneous hits suffice from rest.
- Combined takes the union of spatial and independent LIF alarms.

## Limits

The fixed 5 Hz scanner observes disks of radius 2 cm. The spatial rule fails on an isolated beam even if it persists. A unit test shows both temporal variants can detect that case on the second scan. Test thinner moving targets and other scan rates on fresh scenes before selecting a detector.

Scoring follows EXP-016. Any alarm in the target half-plane counts, so a noisy beam can receive credit. False frames count clear target-window frames with alarms. Repeated frames are correlated. Beam events do not measure power. This experiment sends no commands and leaves the raw stop unchanged.

## Reproduce

From EXP017 with Python 3 and NumPy installed, keep EXP015 and EXP016 alongside this folder.

```bash
python3 -m unittest discover -v
python3 spatial017.py
python3 verify017.py
```

The verifier replays every encounter and compares the local CSVs with [the summary](reference/summary.csv) and both EXP-016 baselines. The frames group labelled 3 pools three or more positive scans. Results stay in the ignored results directory.
