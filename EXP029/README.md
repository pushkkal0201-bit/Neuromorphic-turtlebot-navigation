# EXP-029 · One course, three controllers

From EXP029 run `python3 -m unittest discover -v && python3 course029.py`.
Python and NumPy suffice. The program saves per-run records in results/trials.csv
and checks results/summary.csv against the [reference](reference/summary.csv).

| Mode | Finishes | Contacts | Timeouts | Mean on finishes | Input tokens | Motor spikes |
|---|---:|---:|---:|---:|---:|---:|
| Threshold rule | 27 | 0 | 33 | 11.53 s | 0 | 0 |
| EXP-004 SNN | 36 | 0 | 24 | 8.97 s | 102,435 | 5,605 |
| Gated SNN | 36 | 0 | 24 | 8.97 s | 73,941 | 5,605 |

On the 27 cases all three finished, mean times were 11.53 s for the rule
and 8.85 s for each SNN. Both SNNs finished nine additional cases. Gating
saved 28,494 input tokens (27.82%) with identical commands in all 60 pairs.
The rule uses direct comparisons, so zero spikes says nothing about CPU cost.

## Protocol and limits

The EXP-002 room measures 4 × 3 m and contains two circular obstacles.
Start at x = 0.50 m facing +x with 20 starting heights spaced 6.5 cm
apart from 0.42 m. Each start uses 0, 3 and 8 cm Gaussian range noise
with the same standardized draws per beam and step. Negative readings clamp
to zero. All policies use three rays, 20 ms steps and one step of actuation
delay. The rule copies EXP-004 front and side thresholds of 0.80 and 0.68 m.
The finish line is x = 2.90 m. Stop at first sampled contact, finish or
15 seconds, in that priority order. Contact is binary per run. Timeouts
are incomplete trials, excluded from finish times. Counts span each run
until termination.

This is an exploratory single-room comparison. The simple rule lacks the
SNN's steering memory and smoothing. EXP-011 used a shared geometric planner
and a different course. Its equal finish rates answer a different question.
No Gazebo movement, electrical measurement or physical safety claim is involved.
