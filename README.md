![Neuromorphic TurtleBot Navigation by Pushkkal Gupta](assets/branding/hero-banner.svg)

# A TurtleBot that dodges obstacles using spikes

**How does a distance reading become a wheel command?** Start with a single neuron, follow a spike through the steering circuit, then watch a simulated TurtleBot3 turn around an obstacle. The final comparison asks how much encoding the robot can skip while preserving its commands.

[Open the simulation](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/#exp4) · [Four-week guide](docs/workplan.md) · [All experiments](docs/experiment-index.md) · [Run the tests](docs/reproducibility.md) · [Evidence](docs/evidence-registry.md)

## Four weeks, four demonstrations

| Week | Scientific question | What to inspect |
|---|---|---|
| **01** · Neuron and motion | Why does increasing current shorten the firing interval? | [Voltage and spikes](EXP001/results/overview.png) · [Robot motion](EXP002/README.md) |
| **02** · Encoding and steering | Can spike timing distinguish ranges with equal counts? | [Spike trains](EXP003/reference/examples.csv) · [Wall avoidance and close-start failure](EXP004/README.md) |
| **03** · Gazebo | Which decisions come from spikes, odometry and safety checks? | [TurtleBot3 passage](EXP006C/TRIAL3.md) · [Sector comparison](EXP006H/README.md) |
| **04** · Evaluation | Does the robot finish, how long does it take, and how many spikes does it use? | [Matched course](EXP029/README.md) · [Graphs and demo](docs/gallery.md) |

**Suggested extension implemented** · Wake on danger. In one simulated room the gate suppressed **27.82%** of encoded inputs while preserving wheel commands in all 60 matched runs.

## What changed on the course?

| Controller | Finished | Timed out | Sampled contacts | Mean finish time | Encoded inputs | Motor spikes |
|---|---:|---:|---:|---:|---:|---:|
| Threshold rule | 27 | 33 | 0 | 11.53 s | — | — |
| Spiking baseline | 36 | 24 | 0 | 8.97 s | 102,435 | 5,605 |
| Gated spiking | 36 | 24 | 0 | 8.97 s | 73,941 | 5,605 |

Times include finishes only. Each controller ran 20 starts at three noise levels. The spiking controllers timed out 24 times even though no sampled contact was recorded.

[EXP-029 summary](EXP029/reference/summary.csv) · [Course and scoring](EXP029/course029.py)

![Encoded input comparison](assets/figures/029-inputs.svg)

The 28,494 skipped events measure encoder activity. Electrical energy remains unmeasured. Equal totals alone cannot establish identical trajectories. In a separate [shared-planner comparison](EXP027/reference/summary.csv), raw and hybrid controllers each finished 112/120.

## How steering works

![Neural path from LiDAR to steering](assets/diagrams/pipeline.svg)

A close left obstacle excites the right braking neuron. Slowing the right wheel turns the robot right. The [worked example](docs/workplan.md) traces this response and explains why close starts can still fail.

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

| Study | Experiments |
|---|---|
| Neuron, robot and encoder | 001–003 |
| Steering and recovery | 004, 004B, 005 |
| Gazebo transfer and sector studies | 006B–006H |
| Controller comparisons and failure analysis | 007–009, 010A–010C, 011–015 |
| Moving and thin obstacles | 016–020 |
| Clutter, adaptation and crossings | 021–025, 025B |
| Timing, replay and wake gating | 026–029 |
| Continuous neural control in Gazebo | [030 · live trial pending](EXP030/README.md) |

Each EXP folder holds its protocol and code. The [atlas](docs/experiment-index.md) links variants. See [weekly notes](docs/week-1.md), [original guide](https://github.com/pushkkal0201-bit/Neuromorphic-turtlebot-navigation/blob/21fee112d4f858f1cd9aae4c25dff69f3c5f8e15/README.md), [audit](docs/reports/audit-inventory.md) and [QA](docs/reports/qa.md).

</details>

## Open questions

How often do timeouts persist in unseen rooms? Can repeated clutter suppress a genuine approach? See [limitations](docs/limitations.md) and [next tests](docs/roadmap.md).

Pushkkal Gupta · University of Lucknow. IIT Delhi research internship under the guidance of Ashutosh Sharma. AI assistance included implementation and documentation.

[Citation](CITATION.cff) · [Contributing](CONTRIBUTING.md) · [Changes](CHANGELOG.md). No licence confirmed. Seek permission before reuse.
