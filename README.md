# Neuromorphic TurtleBot Navigation

Can a TurtleBot3 use fewer neural spikes to avoid obstacles without reacting too late? This project investigates how to turn Three simulated range rays into spike trains and use those spikes to steer a differential-drive robot.

**Current milestone · [EXP-004](EXP004/README.md)** — Three range rays now drive two spiking motor neurons in a closed loop. In six selected 12-second scenarios the spiking controller avoided contact in five and the rule-based controller in four. Both collided from a 5 cm start. [Explore the trial metrics](EXP004/reference.csv).

[View the encoding benchmark](EXP003/reference/overview.png) · [Run the robot replay](EXP002/README.md)

[Run EXP-001](#quick-start) · [Inspect the model](EXP001/src/neurons/lif.py) · [Read the derivation](EXP001/docs/theory.md) · [Explore the results](EXP001/docs/findings.md)

## EXP-001 · When does a neuron fire?

A distance encoder needs a useful operating range. If the input is too weak, a nearby obstacle may produce no spikes. If the first spike arrives too late, the robot may have little time to turn. This experiment measures both firing rate and time to first spike under constant input.

![Voltage traces, spike times, firing rates against theory and timestep errors for a single LIF neuron](EXP001/results/overview.png)

**Reading the figure.** At 1.5 nA the grey trace approaches the threshold without firing (A). Stronger input shortens the gaps between spikes (B). The simulated rates follow the analytical curve (C). The error depends on how frequently the simulator checks for a spike (D).

| Current (nA) | First spike (ms) | Spikes in 1 s | Simulated (Hz) | Theory (Hz) | Relative error |
|---:|---:|---:|---:|---:|---:|
| 0.5 | — | 0 | 0 | 0 | — |
| 1.0 | — | 0 | 0 | 0 | — |
| 1.5 | — | 0 | 0 | 0 | — |
| 2.0 | 27.7 | 36 | 36.101 | 36.067 | 0.093% |
| 3.0 | 13.9 | 71 | 71.942 | 72.135 | 0.267% |
| 5.0 | 7.2 | 138 | 138.889 | 140.184 | 0.924% |

**Why 71 spikes and 71.942 Hz?** At 3 nA the interval is 13.9 ms. The 72nd spike falls at 1,000.8 ms, just outside the recording window. The rate uses the reciprocal of the mean interval. Relative error is undefined when the theoretical rate is zero.

[Baseline CSV](EXP001/results/baseline.csv) · [Parameter sweep CSV](EXP001/results/sensitivity.csv) · [Timestep comparison CSV](EXP001/results/timestep.csv)

## Model and validation

The membrane voltage evolves toward an equilibrium set by the input current.

$$
\tau_m \frac{dV}{dt} = -(V-V_{\mathrm{rest}}) + RI
$$

The baseline uses a resting and reset voltage of −65 mV, a threshold of −50 mV, a resistance of 10 MΩ, a membrane time constant of 20 ms and no refractory hold. The voltage resets after each spike.

The equilibrium reaches threshold at **1.5 nA**. At exactly that current the voltage approaches threshold asymptotically. Above it, the continuous model gives the following interval between spikes, measured in milliseconds.

$$
V_\infty = V_{\mathrm{rest}} + RI, \qquad
T = t_{\mathrm{ref}} + \tau_m \ln\left(\frac{V_\infty - V_{\mathrm{reset}}}{V_\infty - V_{\mathrm{th}}}\right), \qquad
f = \frac{1000}{T}\ \mathrm{Hz}
$$

Two findings guide the next experiments.

- **Spike timing depends on the simulation step.** Exponential integration gives the exact voltage between spikes for constant input, but the simulator checks for crossings only at step boundaries. Euler can cross early and partly offset that delay. The [timestep sweep](EXP001/results/timestep.csv) compares both methods from 0.01 to 1 ms.
- **A longer reset hold reduces repeat firing.** At 3 nA, increasing the hold from 0 to 5 ms lowered the rate from 71.94 to 52.91 Hz. The first spike still arrived at 13.9 ms. A follow-up test should check whether a second obstacle signal arrives during that hold.

## Quick start

Use Python 3.11 or 3.12 with NumPy and Matplotlib. EXP-001 runs on a CPU without ROS 2, Gazebo or robot hardware.

### Windows · Command Prompt

```cmd
git clone https://github.com/pushkkal0201-bit/Neuromorphic-turtlebot-navigation.git
cd Neuromorphic-turtlebot-navigation
python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r EXP001\requirements.txt
cd EXP001
python -m unittest discover -s tests -v
python run_experiment.py
start results\overview.png
```

### Linux or macOS

```bash
git clone https://github.com/pushkkal0201-bit/Neuromorphic-turtlebot-navigation.git
cd Neuromorphic-turtlebot-navigation
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r EXP001/requirements.txt
cd EXP001
python -m unittest discover -s tests -v
python run_experiment.py
```

The [eight tests](EXP001/tests/test_lif.py) cover resting voltage, the firing boundary, the subthreshold trajectory, first-spike timing and reset, refractory hold, monotonicity, convergence and invalid inputs. The [experiment script](EXP001/run_experiment.py) prints six baseline rows and rewrites the three CSVs and figure in `EXP001/results/`. Save a copy before changing parameters.

## Closed-loop simulation

```mermaid
flowchart TD
    A["LiDAR ranges"] --> B["Latency encoding and event routing"]
    B --> C["LIF neurons"]
    C --> D["Spike counts over a short window"]
    D --> E["Left and right wheel speeds"]
    E --> F["Robot motion in simulation"]
    F --> A
```

The controller uses a hand-coded routing rule and two LIF neurons to brake the wheels. A later comparison will test whether the controller can reduce its activity in open space while responding promptly to a new obstacle.

| Milestone | Question | Status |
|---|---|---|
| [EXP-001 · Single neuron](EXP001/README.md) | How closely do simulated spikes follow theory? | Validated |
| [EXP-002 · 2D motion and sensing](EXP002/README.md) | Do wheel commands and range measurements agree with geometry? | Validated |
| [EXP-003 · Distance encoding](EXP003/README.md) | How much distance information fits in one frame? | Offline benchmark |
| [EXP-004 · Closed-loop steering](EXP004/README.md) | Can the robot avoid contact using spike counts? | Simulation tested |
| EXP-005 · TurtleBot3 | Does the controller transfer to ROS 2 and Gazebo? | Planned |
| EXP-006 · Adaptive activation | Can activity drop without increasing collisions or delays? | Proposed |

For navigation trials, compare a rule-based controller, an always-active spiking controller and an adaptive controller on matched courses. Record collisions, completion time, minimum clearance and response latency. Track spike counts and active time separately. Measuring energy savings would require power measurements.

## Research record

[Experiment notes](EXP001/docs/findings.md) · [Reproduction log template](EXP001/docs/logbook.md) · [Baseline commit](https://github.com/pushkkal0201-bit/Neuromorphic-turtlebot-navigation/commit/8641906cbdf881a004bcbac25b3c448ae6fb7096)

Pushkkal Gupta reproduced EXP-001 locally using an AI-assisted implementation. Later experiments cover scripted motion, offline encoding and closed-loop steering. Generalization, goal reaching and energy use remain open questions.
