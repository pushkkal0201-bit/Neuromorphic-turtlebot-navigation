# EXP-015 · Temporal proximity detection

Does integrating low LiDAR readings reject noise without missing a persistent narrow obstacle? This offline experiment compares four detectors on identical episodes. It does not issue motion commands or alter the raw stop check.

## Synthetic reference

| Detector | Negative episodes with an alarm | Missed persistent targets | Median first alarm delay |
|---|---:|---:|---:|
| Raw threshold | 221/480 | 0/240 | 0 ms |
| Two consecutive hits | 135/480 | 0/240 | 200 ms |
| Two of three scans | 142/480 | 0/240 | 200 ms |
| Leaky integrate-and-fire | 138/480 | 0/240 | 200 ms |

Two consecutive hits had the fewest false alarms. LIF showed no advantage over this simple comparator on the primary metric. At 3 cm noise with correlation 0.8, both still alarmed on 55/60 broad negative episodes. The temporal detectors missed a one-frame target in a separate unit test. Keep the immediate stop channel unchanged.

## Reproduce from the repository root

With Python 3 and NumPy installed, run the synthetic comparison and optionally add a complete local EXP-014 sweep.

```bash
cd EXP015 && python3 -m unittest discover -v && python3 detect015.py
python3 detect015.py --recording ../EXP014/results/YOUR_RUN_ID
```

The reader expects summary.csv plus scan_18cm.csv, scan_23cm.csv and scan_27cm.csv. It checks scan times, ranges, headers and recorded summary metrics. Local results go to results/synthetic.csv, results/summary.csv and results/YOUR_RUN_ID/gazebo.csv. The repository includes only the [synthetic summary](reference/summary.csv). No live ROS session is required.

## Design

Each of 720 synthetic episodes has 40 scans at 5 Hz. Seed 150026 supplies 30 repeats per combination of two panel widths (160 and 4 mm), three nominal face distances (18, 23 and 27 cm), two Gaussian noise levels (1 and 3 cm standard deviation) and two lag-one correlations (0 and 0.8). The ideal panel is centred on one ray. Temporal noise follows an AR(1) process independently on each ray. An actual Gazebo sweep has six target windows from three simultaneous broad/narrow recordings, with different rendering and alignment. Keep its results separate.

Each method sees 41 beams. A hit means a range strictly below 20 cm. Each beam maintains independent history starting empty. Raw reports every hit. Consecutive requires two adjacent hits in time. Voting requires two hits in the current and preceding two frames. LIF decays its voltage by exp(−Δt/0.50 s), adds one per hit and spikes at 1.60, resetting to zero. Only the LIF outputs are neural spikes. Beam event totals count positive beam-frame outputs and do not measure energy.

The 18 cm window is positive. A miss means no alarm anywhere in that window over all 40 frames. At 23 or 27 cm any alarm counts as one false-alarm episode. Delay is measured from the first recorded scan to the first alarm on detected positives. It excludes sensor acquisition, processing time and braking. This stationary benchmark cannot establish safe reaction times for moving obstacles.
