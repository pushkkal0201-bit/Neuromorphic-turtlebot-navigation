# EXP-012 · Can temporal steering prevent noisy corridor stops?

**The spike-based steering correction gained one finish in 84 fresh cases.** It matched the original controller on all 40 replayed finish outcomes. The gain came at 1 cm noise. Neither 3 cm nor 4 cm completion improved with the spike correction.

| Steering | EXP-011 replay | Fresh | Clean | 1 cm | 3 cm | 4 cm |
|---|---:|---:|---:|---:|---:|---:|
| Original hybrid | 32/40 | 53/84 | 12/12 | 20/24 | 12/24 | 9/24 |
| Immediate correction | 29/40 | 51/84 | 12/12 | 23/24 | 9/24 | 7/24 |
| Temporal median | 30/40 | 48/84 | 12/12 | 22/24 | 7/24 | 7/24 |
| Leaky spiking correction | 32/40 | 54/84 | 12/12 | 21/24 | 12/24 | 9/24 |

Noise columns cover only the fresh set. No variant exceeded the original 80% completion rate on replay. The fresh set includes a higher noise level and different layouts, so compare controllers within each set.

## Why count both kinds of stops?

On fresh cases the median reduced proximity stops from 25 to 9, but BLOCKED outcomes rose from 6 to 27. Fewer proximity stops alone would give a misleading picture. The spike variant recorded 24 proximity stops and 6 BLOCKED outcomes. Its mean minimum sampled gap fell from 13.35 to 13.20 cm. No controller recorded an overlap at a sampled pose. These results support keeping the original baseline pending further evaluation.

## Protocol

The 40 EXP-011 corridor cases are regression checks. Seed 120026 generates six fresh base corridors with their reflections. Each orientation has one clean run and two noise draws at each of three standard deviations. Four controllers share geometry and the same Gaussian perturbation per ray and time step. The 84 cases reuse layouts and cannot establish a general advantage from one extra finish.

All variants reuse EXP-009 dynamic steering and the original EXP-006H stop checks. The raw scan reaches the stop logic before any additional steering. Only during PASS, the three variants take the 10th percentile range on each side from 35 to 100 degrees off centre. Both sides must be under 60 cm. Steer toward the wider side if the difference exceeds 4 cm when the ranges sum to under 80 cm, otherwise 7.5 cm. The correction is 0.16 rad/s before the existing ±0.20 rad/s limit.

- Immediate uses current side measurements.
- Median uses the last three side measurements, including the current one, with available samples during startup.
- Spike integrates one binary event per eligible frame in the indicated direction. Each of two units retains 60% of its previous voltage, fires at 1.5 and resets to zero. A single isolated event from rest cannot trigger a correction.

The fresh spiking runs used 355 additional input events and 113 correction spikes. These are separate from the original planner's encoded inputs and motor spikes. Counts exclude percentile computation and do not measure power.

## Reproduce offline

From the repository root with Python and NumPy installed, run

```bash
cd EXP012 && python3 -m unittest discover -v && python3 noise012.py && python3 verify012.py
```

No Gazebo or ROS connection is used. Local output goes to `results/`. Verification checks matched case order, all 40 historical baseline records, recomputed summaries and both reference CSVs. Path length averages cover finishes only. Minimum gap averages include stopped runs.

[Summary](reference/summary.csv) · [All 496 trials](reference/trials.csv) · [Previous benchmark](../EXP011/README.md)
