# EXP-022 · Does recent clutter suppress a genuine approach?

**Yes, in these synthetic replays.** The unchanged [EXP-021 adaptive detector](../EXP021/README.md) caught 330 sampled encounters after a blank history and 307 after immediate replacement of clutter. The same 23 lost encounters received identical target scans in both conditions. Of these losses, 19 occurred without noise. The fixed motion LIF detector caught 341 in every condition.

| Prior history | Fixed hits / 390 | Adaptive hits / 390 | Adaptive losses vs blank | Later vs blank | Earlier vs blank | Unsupported clear frames |
|---|---:|---:|---:|---:|---:|---:|
| Blank | 341 | 330 | 0 | 0 | 0 | 7 |
| Clutter until target appears | 341 | 307 | 23 | 58 | 5 | 6 |
| 200 ms gap | 341 | 309 | 21 | 56 | 5 | 4 |
| 600 ms gap | 341 | 322 | 8 | 30 | 3 | 13 |

Timing comparisons include encounters detected in both histories. No prior-clutter condition gained a detection over blank. Against fixed LIF in the immediate condition, adaptive LIF lost 34 detections and was late in 83 more by up to 200 ms. Of the 34 losses, 30 occurred when the target approached only as close as 19 cm.

## Two reproducible failure modes

1. **Suppressed hit.** A noise-free 6 mm disk at 5 Hz, 0.05 m/s, 19 cm closest surface and phase 0 gives two in-range scans. Fixed and blank-history adaptive LIF fire on the second. Immediate clutter history raises the adaptive threshold and the detector misses both.
2. **A spike after the target leaves.** At 10 Hz, a noise-free 28 mm disk at 0.18 m/s, 19 cm closest surface and phase 2 triggers adaptive LIF on the first clear scan after exit even with blank history. Subthreshold voltage can survive until the threshold falls. The initial verifier rejected this outcome. The revised audit counts it explicitly and a regression test reproduces it. The 30 unsupported clear frames across all histories had no current ray below 20 cm. These counts exclude false alarms with a noisy subthreshold range.

The adaptive detector should remain offline pending further testing. A current-hit requirement could suppress unsupported spikes, but would not by itself recover missed targets. No existing controller, raw stop or ROS topic was changed.

## Protocol

A synthetic 360-ray scanner observes the same approach and retreat under four histories. In the two seconds before target appearance, either all returns are absent or 19 forward rays report 23 cm until the specified blank gap. The history is noise-free. A disk then appears just outside 20 cm and moves radially in and out, with the same target readings in each replay. Blank history can still lead to adaptation during approach.

The 432 cases cross diameters of 6, 14 and 28 mm, scan rates of 5, 10 and 20 Hz, speeds of 0.05, 0.18 and 0.4 m/s, closest surfaces of 16 and 19 cm, Gaussian noise of 0 or 1 cm and four paired time and bearing offsets. Of these, 42 passed between scans. The 390 sampled cases count a detection if any alarm occurs during the geometric encounter. Delay starts at the first sampled positive frame. The four histories are matched replays, not independent trials. This measures detector output only. It does not estimate collision probability or stopping distance.

## Reproduce

From EXP022 with Python 3, NumPy 1.20+ and sibling EXP015 through EXP021 folders run

```bash
python3 -m unittest discover -v
python3 history022.py
python3 verify022.py
```

The verifier replays all histories, checks identical target inputs and fixed responses, and compares local CSVs against the [reference summary](reference/summary.csv). The lost, gained, later and earlier columns compare adaptive to fixed. Columns ending in _vs_blank compare adaptive to itself with blank history. Tests passing means the observed failures are reproducible.
