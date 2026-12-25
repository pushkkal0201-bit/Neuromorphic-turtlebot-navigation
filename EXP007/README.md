# EXP-007 · When are seven input events worth sending?

The selective policy matched every velocity command from the seven-sector controller on 120 paired offline layouts while emitting **26.28% fewer input events**. Expanding only on an initial tie saved more events but changed every trajectory's command sequence.

| Policy | Finishes | Correct first turns¹ | Exact command matches² | Mean minimum gap | Input events | Motor spikes |
|---|---:|---:|---:|---:|---:|---:|
| Fixed 3 | 97 | 80 | 0 | 12.69 cm | 32,154 | 1,145 |
| Fixed 7 | 120 | 120 | 120 | 16.74 cm | 78,120 | 1,425 |
| Initial tie only | 120 | 120 | 0 | 15.10 cm | 33,440 | 585 |
| Selective | 120 | 120 | 120 | 16.74 cm | 57,592 | 1,425 |

¹ Away from the side obstacle. Some runs finished after turning toward it.  
² Count of runs with identical complete sequences of linear and angular commands to fixed 7.

[Results by angle](reference/summary.csv) · [Gazebo controller used for the offline model](../EXP006H/README.md)

## Reproduce

From EXP007 with Python 3 and NumPy installed, run

```bash
python3 -m unittest discover -v && python3 study.py
```

The program writes results/trials.csv and results/summary.csv. It runs without ROS, publishes no commands and leaves the Gazebo controller unchanged.

## Decision rule

1. At the first scan, predict whether the ±45° sector ticks tie using the three-sector scale. If tied, include ±30° and ±60° and recompute the shared scale before emitting seven events. Otherwise emit three. This gate operates on ranges before spike emission. There is no second encoding frame.
2. During forward motion, the tie-only policy always uses three sectors. The selective policy uses seven whenever the existing full-scan minimum is at most 0.55 m. The side correction activates near 0.50 m. The extra 5 cm allows for quantization.
3. The EXP006H controller retains its independent full-scan stop, geometric clearance check, heading feedback and time bounds. Rotation after the first choice and terminal frames emit no new sensory events.

The selective policy used seven sectors for 6,028 of 11,160 active frames. Sending four fewer events in the other 5,132 frames saved 20,528 events. The gate expanded on 80 initial ties. Each policy processed the same full LiDAR scan format. Event totals exclude preprocessing, checking for a tie, and controller overhead. Neither sensor acquisition cost nor electrical power was measured.

## Paired offline protocol

Seed 7007 generates 20 mirrored pairs at each of 30°, 45° and 60°. The first pair at each angle uses a 1.70 m radius. The remaining pairs use a uniform radius of 1.58–1.86 m and a uniform bearing offset within ±3°. The front box remains at (0.8, 0) m. All four controllers start at the origin and receive the same per-ray noise sequence within a case (1 cm standard deviation). Ranges evolve with each controller's own trajectory. The planar model integrates at 0.2 s intervals with perfect odometry. All 23 fixed-three failures were close stops and remain in the aggregates. Its lower total includes shorter runs.

## Where the gate can fail

With obstacles on both sides, a clear preference at ±45° can hide a nearer obstacle at another angle. The regression suite includes a counterexample where the three-sector view chooses right and the seven-sector view chooses left. The 120 layouts have only one flank box. Evaluate two-flank scenes before claiming broader equivalence. Gazebo validation of selective activation is still pending.
