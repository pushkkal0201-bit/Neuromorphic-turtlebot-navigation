# EXP-027 · Final evaluation and interactive replay

Both controllers finished the same 112 of 120 paired cases (93.3%).
The spiking components changed commands in 67 pairs. The paired mean change
in minimum clearance was −0.01768 cm and the median was zero. A tie on this
suite does not establish equivalent performance outside it.

## Reproduce

From EXP027, run with Python 3 and NumPy. No ROS connection or private files are required.

```bash
python3 -m unittest discover -v
python3 final027.py
```

Open results/EXP027.html in a browser. Select a family and pair, press Replay,
or drag the timeline. Show a stop selects the first incomplete pair.
Largest gap difference selects the largest absolute change in minimum
clearance. Both views share a scale and a 0.2 s time step. The circles are
the 15 cm radius disk model. Each path ends at its last sampled pose.

## Evidence and interpretation

- [EXP-011](../EXP011/README.md) supplies the design and reference trials.
  The script reruns both controllers on the same boxes and step-indexed
  noise, records simulator poses and checks trial fields and command equality.
  All eight incomplete pairs were corridors with 3 cm noise. Cases reuse
  mirrored and repeated layouts, so the [paired summaries](reference/summary.csv)
  are descriptive. This reproduction adds no independent validation set.
- [EXP-020](../EXP020/README.md) and [EXP-023](../EXP023/README.md) supply
  previously computed detector summaries. These are separate scenarios
  with different denominators. They are read and range-checked, not rerun.
  Motion LIF reduced false frames relative to motion pair at the cost of
  four fewer hits in EXP-020. The repaired approach detector still delayed
  ten detections relative to fixed in the EXP-023 zero-gap condition.
- [EXP-026](../EXP026/README.md) regenerates the synthetic activity counts.
  Run its benchmark separately for local latency. Event counts cannot
  establish power consumption.
- [EXP-025B](../EXP025B/README.md) is a separate Gazebo demonstration with
  raw braking and neural confirmation. This dashboard contains only
  offline simulation. It does not drive a robot or load private recordings.

Next validation should prioritize unseen corridor geometry and thin targets,
then measure physical power before making energy claims.
