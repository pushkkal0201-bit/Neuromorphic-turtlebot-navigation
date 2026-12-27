![Neuromorphic TurtleBot Navigation by Pushkkal Gupta](assets/branding/hero-banner.svg)

# Neuromorphic TurtleBot Navigation

Can a robot skip spike encoding in open space without changing its steering? In a single simulated room, gating reduced encoded inputs by **27.82%**. Both spiking controllers finished 36 of 60 runs. Both timed out 24 times.

[Results](docs/results.md) · [Experiment atlas](docs/experiment-index.md) · [Demonstrations](docs/gallery.md) · [Reproduce](docs/reproducibility.md) · [Evidence](docs/evidence-registry.md) · [Workplan](docs/workplan.md)

`Python`  `NumPy`  `ROS 2 Jazzy`  `Gazebo`  `TurtleBot3 Burger`

## What changed on the course?

| Controller | Finished | Timed out | Sampled contacts | Encoded inputs | Motor spikes |
|---|---:|---:|---:|---:|---:|
| Threshold rule | 27 | 33 | 0 | — | — |
| Spiking baseline | 36 | 24 | 0 | 102,435 | 5,605 |
| Gated spiking | 36 | 24 | 0 | 73,941 | 5,605 |

[EXP-029 summary](EXP029/reference/summary.csv) · [Course and scoring](EXP029/course029.py)

![Encoded input comparison](assets/figures/029-inputs.svg)

The 28,494 skipped events measure encoder activity. Electrical energy remains unmeasured. Equal totals alone cannot establish identical trajectories. In a separate [shared-planner comparison](EXP027/reference/summary.csv), raw and hybrid controllers each finished 112/120.

## How steering works

![Neural path from LiDAR to steering](assets/diagrams/pipeline.svg)

The [gate](EXP028/wake028.py) wakes at or below 1.20 m and sleeps at or above 1.35 m. Between thresholds it remembers its state. During silence the membrane still leaks and brake history advances. Other experiments add geometric planning and raw safety overrides.

[Architecture](docs/architecture.md) · [Methodology](docs/methodology.md) · [Research overview](docs/research-overview.md)

## Reproduce a result

From the repository root in Bash with Python 3.12 installed

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cd EXP029
python -m unittest discover -v && python course029.py
```

Compare output with the linked summary. Offline tests require no running robot. For a read-only ROS session see [EXP-024](EXP024/README.md).

<details>
<summary>Research progression and repository map</summary>

I · neuron and sensing → II · navigation → III · Gazebo → IV · comparative trials → V · detection → VI · adaptation → VII · efficiency.

Each EXP folder holds its protocol and code. The [atlas](docs/experiment-index.md) links variants. See [weekly notes](docs/week-1.md), [original guide](https://github.com/pushkkal0201-bit/Neuromorphic-turtlebot-navigation/blob/21fee112d4f858f1cd9aae4c25dff69f3c5f8e15/README.md), [audit](docs/reports/audit-inventory.md) and [QA](docs/reports/qa.md).

</details>

## Open questions

How often do timeouts persist in unseen rooms? Can repeated clutter suppress a genuine approach? See [limitations](docs/limitations.md) and [next tests](docs/roadmap.md).

Pushkkal Gupta · University of Lucknow. IIT Delhi research internship under the guidance of Ashutosh Sharma. AI assistance included implementation and documentation.

[Citation](CITATION.cff) · [Contributing](CONTRIBUTING.md) · [Changes](CHANGELOG.md). No licence confirmed. Seek permission before reuse.
