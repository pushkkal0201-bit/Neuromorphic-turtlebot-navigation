# EXP-004B · Close-range recovery

[Navigation overview](../README.md) · [Baseline](README.md) · [Runner](recovery.py) · [Paired results](recovery_reference.csv)

**Can the robot avoid contact from a 5 cm gap and still drive away?** The original controller turns while advancing. This experiment adds a temporary wheel override that lets the robot rotate in place.

| 12-second trials without contact | Original SNN | SNN with recovery |
|---|---:|---:|
| Original six starts | 5/6 | 6/6 |
| Additional close starts | 19/24 | 24/24 |
| **Combined** | **24/30** | **30/30** |

All 30 guarded trials also travelled at least 0.50 m. This exploratory threshold screens for a stationary robot. A circular path can still pass it.

## The 5 cm start

The initial 20 ms command moves the robot 6 mm. The baseline makes contact at 0.48 s. With recovery enabled, the robot stops at 0.02 s and begins pivoting at 0.04 s. Forward motion resumes 0.70 s after the stop. The robot travels 2.08 m over 12 s with a minimum body clearance of 2.64 cm.

## Controller

```mermaid
stateDiagram-v2
    [*] --> Drive
    Drive --> Stop: Front gap at most 10 cm
    Stop --> Pivot: One stopped frame
    Pivot --> Drive: Front gap at least 30 cm
```

Subtract the 15 cm body radius from the front ray to estimate the forward gap. At entry, choose the side with the longer ray, preferring left on ties. Command zero speed for one frame, then opposite wheel speeds of ±0.13 m/s until release. The SNN continues updating throughout. All commands retain the original one-frame delay. Only the evaluator sees true body clearance.

## Reproduce

From the repository root with Python 3.11 or 3.12 and an active virtual environment, run

```sh
python -m pip install -r EXP004/requirements.txt
cd EXP004
python recovery.py
```

The runner checks every baseline trajectory against the original simulator and stops on differences in pose, clearance, contact or sample count. It replaces 60 trajectory files and a summary in `results/recovery/`. The original replay and reference metrics remain separate.

The design combines the six original starts with a grid of five body gaps (3, 5, 8, 12 and 20 cm) and five headings (−30°, −15°, 0°, 15° and 30°). The 5 cm, 0° pose appears only once. Grid starts use y = 1 m and x = 2.05 m minus the initial gap.

| Summary field | Interpretation |
|---|---|
| contact, seconds | First sampled contact or the 12 s limit |
| min_gap_m | Minimum signed body clearance in metres |
| path_m | Total centre travel in metres |
| stops | Number of applied stop frames |
| first_resume_s | Time from first applied stop to positive centre speed. Blank if either event is absent |
| moving_clear | No contact and at least 0.50 m travelled |

The final trajectory row records the command available at termination. No movement follows that sample.

## Interpretation and next test

The improvement comes from adding a hand-coded recovery rule. These deterministic trials share one room, ideal rays and instantaneous wheel-speed changes. They provide no estimate of hardware reliability or goal completion. The front ray may miss a side obstacle. Repeat on unseen layouts with noisy rays, wheel acceleration limits and a matched non-spiking controller.

AI-assisted simulation and reference run. No physical robot was used.
