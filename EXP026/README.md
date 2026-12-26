# EXP-026 · Per-scan detector cost

How much CPU time does each detector take on the same 360-ray input?
This offline benchmark measures elapsed processing time with a monotonic clock.
It makes no ROS connection and sends no commands.

From EXP026 with NumPy installed, run

```bash
python3 -m unittest discover -v
python3 bench026.py
# Optional private replay of an EXP-025B 5 Hz recording
python3 bench026.py --recording ../EXP025B/results/RUN_ID/scans.npz
```

## Design

Four seeded streams have 96 frames each at an assumed 5 Hz. The clear
stream has no returns. Targets move five rays per scan across the circular
boundary. They spend six frames at 23 cm and eighteen at 17 cm per cycle.
Thin and panel use one and twelve rays. Clutter uses four target rays plus
independent 19 cm returns with probability 0.04 per ray.

Each method sees the same float64 inputs. Raw applies a 20 cm cutoff.
Pair uses EXP-019 motion pairing. Approach uses EXP-023 spiking confirmation.
Dual runs the actual EXP-025B stream and produces both masks together.
The first frame primes state. All remaining beam masks must match their
batch references exactly before timing. This checks implementation agreement,
not real-world detection accuracy. NPZ replay assumes regular sampling.

Eight passes rotate method order and reset state. Each synthetic timing row
pools 760 calls after warm-up. Local results/timing.csv gives median and
95th percentile in microseconds. Timing includes the Python step call and
excludes file access, validation, initialization, ROS and robot control.

## Synthetic results

Scans with at least one output among 95 scored scans per stream

| Stream | Raw | Pair | Approach |
|---|---:|---:|---:|
| Clear | 0 | 0 | 0 |
| Thin | 72 | 68 | 36 |
| Panel | 72 | 72 | 72 |
| Clutter | 95 | 95 | 94 |

[Reference counts](reference/summary.csv) also include individual beam events.
In clutter, approach emitted 846 events versus 1,156 for pair, yet the
methods differed by only one active frame in aggregate. Lower activity
can also reflect missed thin returns. Event counts and elapsed time cannot
establish energy savings. Timings depend on the host and stay local.
