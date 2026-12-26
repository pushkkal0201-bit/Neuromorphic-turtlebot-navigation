# EXP-024 · Stationary Gazebo observation and fresh synthetic validation

This probe subscribes to /scan and /odom, records a stationary batch and applies the [EXP-023](../EXP023/README.md) detectors offline to the same scans. It never publishes velocity, changes a model or launches Gazebo. Live readings and replay summaries stay under the ignored results directory.

## Fresh synthetic results

| Detector | Hits / 350 sampled targets | False frames / 6,006 |
|---|---:|---:|
| Fixed motion LIF | 236 | 1,144 |
| Original adaptive | 236 | 858 |
| Corrected approach rule | 236 | 949 |

The corrected rule reduced false alarm frames by 195 versus fixed, with 91 more than the original adaptive detector. Equal totals alone do not establish equal performance on each target. These 216 episodes reuse EXP-020 geometry with new seeds 48–59, clutter, three paths, three rates and two conditions (2 cm noise with or without 20% missing rays). Ten of 360 target encounters fell between scans. [Reference summary](reference/summary.csv)

## Run from EXP024

Keep the earlier experiment folders available. Offline tests use Python 3 and NumPy 1.20+ and exercise synthetic scans, a mock subscriber and generated recording fixtures.

```bash
python3 -m unittest discover -v
python3 probe024.py --validate
```

With ROS 2 Jazzy sourced and the existing unpaused Burger, ground_plane, d_front and d_flank scene, run

```bash
python3 probe024.py --live
```

The probe reuses EXP-014 stationary checks including odometry, velocity publishers, front range and side windows. It needs 40 consecutive 360-ray scans at 5 Hz in simulation time. Timestamp rounding tolerance is one microsecond. If the stream has gaps the probe stops. A front box near 64 cm is beyond the 20 cm threshold. Zero alarms are expected if all beams stay clear. A successful run demonstrates data flow only.

For near-target controls supply your local EXP014 results directory containing summary.csv and the three scan files. For example, set RECORDING to the full directory path and run

```bash
python3 probe024.py --recording "$RECORDING"
```

The replay checks the EXP-014 metadata, runs full scans with a fresh state per distance, and scores 41-ray windows around beams 90 and 269. Raw counts frames with a reading under 20 cm. Alarm counts frames with at least one spike, which can be intermittent after neuron reset. Unsupported counts individual beam spikes without a current hit. Inspect the 18 cm windows for detections and the 23 and 27 cm windows for unwanted alarms. This is a stationary evaluation. It does not validate autonomous movement or a transition from clutter to a target.
