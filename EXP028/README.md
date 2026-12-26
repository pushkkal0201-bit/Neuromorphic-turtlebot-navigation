# EXP-028 · Wake on danger

Can we suppress distance tokens in open space without changing wheel commands?
From EXP028 run `python3 -m unittest discover -v && python3 wake028.py` with NumPy.

Each EXP-004 frame normally encodes all three ranges. The gate starts asleep,
wakes when any range is at most 1.20 m and sleeps again when all reach 1.35 m.
This separation prevents rapid switching near one boundary. Both cutoffs use
centre ranges. At 1.20 m the latency tick is already above the front release
threshold of 91 and both side thresholds of 58. Sleeping therefore clears the
turn latch, applies passive voltage decay and advances the brake history with
zeros. Sensing and state updates still run.

Three synthetic sequences each contain 100 clear frames, 50 frames near
a front, left or right target, then 100 clear frames. At 20 ms per frame,
these phases last 2, 1 and 2 seconds. Open ranges are 2 m, near front is
0.55 m and near side is 0.37 m. Each sequence starts with fresh state.

[Phase counts](reference/summary.csv) show 2,250 baseline input tokens and
450 gated tokens. The 80% reduction reflects the deliberately chosen clear
duration. Both controllers fired 150 motor spikes, all in near phases.
Every wheel command matched. These are event counts, not power readings.
See [EXP-029](../EXP029/README.md) for closed-loop testing.
