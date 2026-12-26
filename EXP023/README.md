# EXP-023 · Recovering approaches after clutter

The combined correction recovered **33 of 34** detections lost by the original adaptive detector immediately after clutter. It emitted no spikes on rays lacking a current return below 20 cm. On the separate EXP-021 replay, it retained 352 of the original 479 avoided false frames relative to fixed LIF.

## Results by correction

| Variant | EXP-021 hits / 2,872 | False frames / 49,160 | EXP-022 immediate hits / 390 | Later than fixed | Unsupported beam events across both grids |
|---|---:|---:|---:|---:|---:|
| Fixed | 2,078 | 2,973 | 341 | 0 | 0 |
| Original adaptive | 2,078 | 2,494 | 307 | 83 | 116 |
| Current hit required | 2,078 | 2,480 | 307 | 83 | 0 |
| Add faster recovery | 2,078 | 2,602 | 318 | 67 | 0 |
| Add approach and repeat evidence | 2,078 | 2,621 | 340 | 10 | 0 |

The combined rule reduced false alarm frames by 11.8% versus fixed on [EXP-021](../EXP021/README.md), with 127 more than the original adaptive rule. It caught the same individual targets as fixed there. After immediate clutter, ten detections were later than fixed and three were earlier. The combined and original adaptive variants each yielded 124 false frames out of 18,240 clear frames in that condition.

| [EXP-022](../EXP022/README.md) history | Fixed | Original adaptive | Combined |
|---|---:|---:|---:|
| Blank | 341 | 330 | 340 |
| Immediate replacement | 341 | 307 | 340 |
| 200 ms gap | 341 | 309 | 340 |
| 600 ms gap | 341 | 322 | 340 |

**Remaining miss.** In all four histories, fixed LIF fired 200 ms into case 63 while the combined rule missed it. This is one repeated trajectory, a 6 mm disk at 10 Hz, 0.05 m/s, 19 cm closest surface, 1 cm noise and phase 3. Both methods missed another 49 sampled encounters in each history. The comparison uses the 390 encounters sampled at least once out of 432.

## Implementation

All variants share the EXP-019 motion window and input drive with independent voltage and reset state. The first two reproduce the fixed and adaptive baselines. The three changes accumulate in order.

1. Require a current hit on the firing ray. Only emitted spikes reset the voltage.
2. Keep the 0.4 s history rise time constant for readings in [20, 26) cm. Reduce the decay time constant to 0.1 s outside that band.
3. Restore the fixed threshold of 1.60 for one scan when the same beam has consecutive hits, or at least three of seven neighbouring beams including the centre have current hits with finite previous readings and range decreases of at least 2 mm. This heuristic can respond to noise. It does not estimate object velocity.

A false frame is any alarm on a geometrically clear scan. An unsupported beam event is a spike without a current hit on that ray, even if another beam sees an obstacle. A zero unsupported count follows from the new gate and cannot establish safe navigation. Both grids informed this design. They provide regression evidence only. Test fresh scenes and the remaining miss before enabling robot motion. No ROS commands are sent.

## Reproduce

From EXP023 use Python 3, NumPy 1.20+ and the sibling EXP015 through EXP022 directories.

```bash
python3 -m unittest discover -v
python3 repair023.py
python3 verify023.py
```

Verification replays all 17,280 detector records and checks local CSVs, the [25-row summary](reference/summary.csv) and published baseline counts. Trial indices are zero-based within each dataset. Delays are milliseconds by target in index order, with a dash for no detection. The results directory is ignored by Git.
