# Neuromorphic TurtleBot Navigation

**Event-driven perception, hybrid obstacle avoidance and state-preserving wake-on-danger control**

Research project by [Pushkkal Gupta](https://github.com/pushkkal0201-bit), B.Tech Artificial Intelligence, University of Lucknow, under research mentorship at IIT Delhi.

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![ROS 2](https://img.shields.io/badge/ROS%202-Jazzy-22314E?logo=ros)
![Gazebo](https://img.shields.io/badge/Gazebo-Simulation-E27602)
![Research](https://img.shields.io/badge/Research-Experimental-0F766E)

[Interactive research lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/) · [Evaluation dashboard](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html) · [Week 1 report](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/Week1_TurtleBot.pdf) · [Quick start](#quick-start)

## Contents

[Results](#latest-benchmark-exp-029) · [Architecture](#controller-architecture) · [Experiment atlas](#experiment-atlas) · [Quick start](#quick-start) · [Final benchmark reproduction](#reproduce-the-final-wake-on-danger-benchmarks) · [Limitations](#limitations-and-next-tests)

## Research at a glance

| 29 numbered experiment series | 38 experiment directories | 235 audit evidence entries |
|:---:|:---:|:---:|
| LIF modelling to closed-loop navigation | Includes intermediate variants | Prior read-only audit inventory |

**Research question:** Can spike timing and selective neural activation contribute to obstacle avoidance without sacrificing navigation performance?

This project investigates a hybrid controller in a Python simulator and Gazebo with a simulated TurtleBot3 Burger. Spiking components contribute steering and perception; geometric planning and separate raw-range stop checks remain important conventional components.

| Selected result | Evidence | Interpretation |
|---|---|---|
| **27.82% fewer input tokens** | [EXP-029](EXP029/reference/summary.csv) | Same documented wheel commands in 60 gated/ungated pairs |
| **80% fewer input tokens** | [EXP-028](EXP028/reference/summary.csv) | Scripted sequences, deliberately 80% clear frames |
| **33/34 lost detections recovered** | [EXP-023](EXP023/README.md) | Correction of clutter-history suppression on regression cases |
| **112/120 finishes for both controllers** | [EXP-011](EXP011/reference/trials.csv) | No finish-rate advantage with a shared planner |
| **10 to 1 sampled contacts** | [EXP-005](EXP005/reference/summary.csv) | Exploratory matched layouts; controllers differ architecturally |

> **Evidence boundary:** Event counts are not electrical energy measurements. Offline sampled contact outcomes do not establish physical safety. The research is experimental, not a validated autonomous navigation product.

## Research roadmap and workplan alignment

| Mentor workplan theme | Implementation evidence | Remaining validation |
|---|---|---|
| LIF neuron and 2D robot | EXP-001–002 | Independent reproduction |
| Spike encoding and steering | EXP-003–005 | Matched-memory conventional baseline |
| ROS 2 / Gazebo integration | EXP-006B–H, 010B–C, 024–025B | Broader live trials and archived recordings |
| Comparative evaluation and demo | EXP-011, 026–029 | Unseen environments, final mentor review |
| Suggested extension: wake-on-danger | EXP-007, 028–029 | Hardware power profiling |

## Research progression

```mermaid
flowchart LR
 A["001–003<br/>Foundations"] --> B["004–010<br/>Navigation"]
 B --> C["011–015<br/>Failure diagnosis"]
 C --> D["016–020<br/>Motion perception"]
 D --> E["021–025B<br/>Adaptive recovery"]
 E --> F["026–029<br/>Efficiency and evaluation"]
```

## Wake-on-danger mechanism

```mermaid
flowchart TD
 A["Range readings every 20 ms"] --> B{"Hysteresis gate"}
 B -->|"Wake at 1.20 m or nearer"| C["Encode and process neural events"]
 B -->|"Sleep at 1.35 m or farther"| D["Skip encoding; preserve passive leak and brake history"]
 C --> E["Wheel commands"]
 D --> E
 E --> A
```

Between thresholds the previous activation state is retained. This describes EXP-028/029, not every controller in the repository.

## Latest benchmark: EXP-029

The matched-course experiment compares three controllers over 60 shared starting-pose/noise combinations (180 runs total).

| Controller | Finished | Contacts | Timeouts | Mean time on shared finishes |
|---|---:|---:|---:|---:|
| Threshold rule | 27/60 (45%) | 0 | 33 | 11.53 s |
| SNN | 36/60 (60%) | 0 | 24 | 8.85 s |
| Gated SNN | 36/60 (60%) | 0 | 24 | 8.85 s |

The time comparison uses only the 27 cases completed by all three controllers. Gating reduced input tokens from 102,435 to 73,941 while preserving wheel commands in all 60 matched pairs. This is a reduction in encoded events, not measured energy consumption.

The simple threshold baseline lacks the SNN's memory and smoothing, so the completion difference cannot be attributed to spike timing alone. The experiment is offline and uses a single room; physical safety and generalization remain unverified.

[Protocol and reproduction](EXP029/README.md) · [Reference summary](EXP029/reference/summary.csv)

### Input activity in the matched course

```text
Ungated SNN   102,435 | #################### |
Gated SNN      73,941 | ##############      |
Avoided        28,494   (27.82%)
```

Both SNN variants produced 5,605 motor spikes. The bars represent input tokens, not power or runtime.

## Week 1 findings

| Question | Observation | Evidence |
|---|---|---|
| Can the robot steer away on both sides? | Both mirrored Gazebo drives finished, with estimated minimum gaps of 21.04 and 20.93 cm. | [EXP-010C run summaries](docs/week-1.md#evidence-and-limitations) |
| Does the hybrid controller finish more cases? | Raw and hybrid steering finished the same 112/120 cases. Their full command sequences matched in 53. | [EXP-011 paired trials](EXP011/reference/trials.csv) |
| Does temporal steering improve corridor completion? | Spiking correction gained one finish, 54/84 versus 53/84. The gain was at 1 cm noise. | [EXP-012 by noise](EXP012/reference/summary.csv) |
| Can the controller encode fewer events? | Selective activation reduced input events by 26.28% on the EXP-007 set. Electrical energy was not measured. | [EXP-007 counts](EXP007/reference/summary.csv) |

**Recommendation.** Keep the original hybrid baseline for demonstrations. In the fresh corridor cases the temporal median reduced proximity stops from 25 to 9, but blocked outcomes increased from 6 to 27. The replay lets you inspect all 496 offline trials, including stops.

## Controller architecture

```mermaid
flowchart TD
    A["LiDAR scan"] --> B["Sector distances"]
    B --> C["Adaptive spike timing"]
    C --> D["Spiking motor response"]
    A --> E["Geometric heading scores"]
    D --> F["Turn and pass controller"]
    E --> F
    O["Odometry"] --> F
    F --> G["Motion and stop checks"]
    A --> G
    G --> H["Velocity or stop"]
    H --> I["Simulated TurtleBot"]
    I --> A
    I --> O
```

The diagram describes the later hybrid system. The first four experiments below show how the individual parts developed. Gazebo drives require explicit opt-in. The offline benchmarks do not publish velocity commands.

## Reproduce the corridor comparison

Run from the repository root in an environment with Python 3.11 or 3.12 and NumPy.

```bash
cd EXP012 && python3 -m unittest discover -v && python3 noise012.py && python3 verify012.py
```

Expect nine tests and verification of 496 trials, 124 paired cases, 36 summary rows and 40 earlier baselines. [Inspect the protocol](EXP012/README.md) or [audit EXP-011 stops](EXP011/reference/stops.csv).

## Experiment atlas

All numbered experiments and intermediate variants, grouped by research theme. Expand a group to explore its protocols and evidence.

<details>
<summary><strong>Foundations and recovery · 6 studies</strong></summary>

- [EXP-001 · LIF neuron](EXP001/README.md) — Analytical and numerical firing-rate validation.
- [EXP-002 · Robot simulator](EXP002/README.md) — Differential-drive geometry and sensing.
- [EXP-003 · Encoding](EXP003/README.md) — Rate, latency and population codes.
- [EXP-004 · Steering](EXP004/README.md) — Original six-start comparison.
- [EXP-004B · Recovery](EXP004/RECOVERY.md) — Stop-and-pivot intervention.
- **[EXP-005 · Randomized benchmark](EXP005/README.md)** — Across 120 matched starts, the rule controller made contact 10 times. Both SNN variants made contact once, in the same trial. [Inspect all 360 runs](EXP005/reference/trials.csv).

</details>

<details>
<summary><strong>Navigation and sensor integration · 13 studies</strong></summary>

- **[EXP-006B · Stationary sensor check](EXP006B/README.md)** — Preview steering on live Gazebo scans without publishing velocity commands.
- **[EXP-006C · Gazebo Trial 3](EXP006C/TRIAL3.md)** — A simulated TurtleBot3 Burger turned left and passed one box in 20.4 seconds of simulation time. The SNN selected the direction and an odometry-based controller executed the manoeuvre. [Trajectory CSV](EXP006C/reference/trial3.csv)
- **[EXP-006D · Two-box comparison](EXP006D/README.md)** — In 120 matched offline cases, the SNN and a rule operating on the same latency codes made identical initial turns. The raw-distance rule finished 101 cases and both encoded approaches finished 80. [See the grouped results](EXP006D/reference/summary.csv)
- **[EXP-006E · Adaptive latency encoding](EXP006E/README.md)** — Full-range linear and adaptive codes both finished 101/120 paired offline cases. The original fixed code finished 80/120. [Compare reconstruction errors](EXP006E/reference/noise.csv)
- **[EXP-006F · Angular coverage](EXP006F/README.md)** — Seven sectors were the smallest tested set to finish all 120 original and 120 new offline cases. [Compare first-turn event counts and finishes](EXP006F/reference/summary.csv)
- **[EXP-006G · Stationary Gazebo sweep](EXP006G/README.md)** — Compare three and seven sectors on 20 live scans at each of six obstacle angles. The script moves only the simulated side box.
- **[EXP-006H · Closed-loop Gazebo trial](EXP006H/README.md)** — Compare three- and seven-sector steering with odometry feedback, local trajectory logs and browser replay. Live trials require explicit start.
- **[EXP-007 · Selective sensory activation](EXP007/README.md)** — On 120 paired offline layouts, the selective controller matched all seven-sector velocity commands with 26.28% fewer input events. [Results by angle](EXP007/reference/summary.csv)
- **[EXP-008 · Multi-obstacle robustness](EXP008/README.md)** — Across 180 held-out offline cases the path gate finished 114 versus 108 for EXP-007 selective activation. All six additional finishes came from one mirrored geometry at three noise levels. [Grouped results](EXP008/reference/summary.csv)
- **[EXP-009 · Dynamic steering](EXP009/README.md)** — Dynamic steering finished 163/180 fresh offline cases versus 137/180 for the EXP-008 path gate. Five previously successful corridor cases regressed. [Grouped results](EXP009/reference/summary.csv)
- **[EXP-010A · Generalization and stop diagnostics](EXP010A/README.md)** — Unchanged dynamic and same-side policies each finished 185/192 new offline cases versus 168 for the path gate. [Inspect the seven stops](EXP010A/reference/stops.csv)
- **[EXP-010B · Stationary Gazebo preview](EXP010B/README.md)** — Compare fixed and adaptive steering on the same live scans and replay the EXP-009 planner in stationary scan pairs.
- **[EXP-010C · Dynamic Gazebo trial](EXP010C/README.md)** — Check a mirrored far-flank scene, then explicitly start one bounded drive with the EXP-009 planner and an odometry replay.

</details>

<details>
<summary><strong>Failure diagnosis and motion perception · 10 studies</strong></summary>

- **[EXP-011 · Multi-obstacle benchmark](EXP011/README.md)** — Raw and hybrid steering finished the same 112 of 120 paired offline cases. Replay isolates noisy corridor stops.
- **[EXP-012 · Noisy corridor steering](EXP012/README.md)** — A leaky spiking correction gained one finish in 84 fresh cases. It matched baseline completion at 3 and 4 cm noise.
- **[EXP-013 · Corridor stop audit](EXP013/README.md)** — A single beam crossed the threshold in 29 of 33 proximity stops. The audit reproduces all 124 hybrid runs and tests 3,300 new scans at frozen poses. The stop policy is unchanged.
- **[EXP-014 · Stationary Gazebo LiDAR probe](EXP014/README.md)** — Compare a broad panel and a narrow target at three nominal distances. Offline tests use mocked Gazebo services. Live measurements require an explicit start.
- **[EXP-015 · Temporal proximity detection](EXP015/README.md)** — Compare four detectors on 720 synthetic episodes and replay local EXP-014 scans. Two consecutive hits yielded 135 false alarms versus 138 for LIF in 480 negative episodes.
- **[EXP-016 · Moving targets](EXP016/README.md)** — In 720 offline episodes, per-beam temporal detectors missed 480 of 948 sampled encounters. The clean replay examines how targets cross between rays.
- **[EXP-017 · Neighbouring LiDAR beams](EXP017/README.md)** — A four-of-seven spatial rule detected 917/948 sampled encounters in the EXP-016 replay, including 269/300 single-scan encounters. Connected LIF matched detection with more false alarm frames.
- **[EXP-018 · Thin moving obstacles](EXP018/README.md)** — For 4 mm disks, connected LIF detected 273/612 sampled encounters versus 266/612 with a conventional two-scan fallback, with 39 additional false alarm frames.
- **[EXP-019 · Motion across LiDAR beams](EXP019/README.md)** — On 4 mm crossings, motion-aware LIF detected 215/324 against 72/324 for connected LIF and 216/324 for a conventional motion window. The motion-aware LIF recorded fewer false frames than the conventional window.
- **[EXP-020 · Moving targets in clutter](EXP020/README.md)** — Across 1,728 synthetic episodes, motion LIF detected 2,066/2,808 sampled targets versus 2,070 for motion pair, with 470 fewer false alarm frames.

</details>

<details>
<summary><strong>Adaptive perception and final evaluation · 10 studies</strong></summary>

- **[EXP-021 · Adaptive firing thresholds](EXP021/README.md)** — On fresh synthetic layouts, adaptive motion LIF detected the same 2,078 targets as fixed motion LIF with 16.1% fewer false alarm frames.
- **[EXP-022 · Clutter history and missed approaches](EXP022/README.md)** — Adaptive LIF detected 307/390 sampled encounters immediately after clutter versus 330/390 with blank history. A separate test reproduced spikes after target exit.
- **[EXP-023 · Recovering approaches after clutter](EXP023/README.md)** — The combined correction recovered 33 of 34 lost detections after immediate clutter and reduced false frames by 11.8% versus fixed LIF on the EXP-021 replay.
- **[EXP-024 · Stationary Gazebo observation](EXP024/README.md)** — Read-only LiDAR probe and EXP-014 recording replay. On 216 fresh synthetic episodes the corrected detector caught 236/350 sampled targets with 949 false frames versus 1,144 for fixed LIF.
- **[EXP-025 · Moving target observation](EXP025/README.md)** — Stage one compares LiDAR detector timing as a temporary target passes a stationary Burger. Offline tests cover synthetic crossings and mocked cleanup.
- **[EXP-025B · Yielding to a moving panel](EXP025B/README.md)** — A Gazebo-only trial combines raw-range braking and neural confirmation before a short right turn and exit. Includes offline tests and local trajectory export.
- **[EXP-026 · Detector efficiency](EXP026/README.md)** — Compares per-scan processing times and verifies beam outputs on matched synthetic streams with optional private replay.
- **[EXP-027 · Final evaluation and replay](EXP027/README.md)** — Reproduces 120 matched navigation pairs and generates a standalone interactive dashboard with detector comparisons.
- **[EXP-028 · Wake on danger](EXP028/README.md)** — Tests silence in open space, reactivation and retained braking history in three scripted sequences.
- **[EXP-029 · Matched course](EXP029/README.md)** — Compares contacts, timeouts, finish times and spike counts across 180 offline runs. Gating removed 27.82% of SNN input tokens with unchanged wheel commands.

</details>

## Close-range recovery

[**EXP-004B**](EXP004/RECOVERY.md) adds a stop-and-pivot rule to the spiking controller. Across 30 paired starts in the same simulated room, contacts fell from **6 to 0**. All 30 guarded runs travelled at least 0.50 m. The test measures collision avoidance over 12 seconds. It does not assess arrival at a goal.

[Run the experiment](EXP004/RECOVERY.md#reproduce) · [Compare all 60 runs](EXP004/recovery_reference.csv)

## Navigation results

[EXP-004](EXP004/README.md) compares three controllers across six hand-picked starts in one room. Each run starts with both wheels at 0.30 m/s and ends at first contact or 12 seconds. **Clear** means the robot avoided contact for the full trial. Times indicate first contact.

| Initial pose | Straight | Rule-based | Spiking |
|---|---:|---:|---:|
| Head-on | 5.18 s | Clear | Clear |
| Left offset | 5.74 s | Clear | Clear |
| Right offset | 5.74 s | Clear | Clear |
| Wall | 2.84 s | Clear | Clear |
| Corner | 4.02 s | 9.60 s | Clear |
| 5 cm gap | 0.18 s | 0.54 s | 0.48 s |
| **Runs without contact** | **0/6** | **4/6** | **5/6** |

| What to watch | What the measurements show |
|---|---|
| **Corner** | The spiking controller travelled 2.80 m and kept at least 15.1 cm of clearance. The rule-based controller made contact at 9.60 s. |
| **Head-on** | Both avoided contact. The rule-based controller kept a larger minimum gap, 28.9 cm versus 22.3 cm. |
| **5 cm gap** | The spiking controller made contact 60 ms earlier than the rule-based controller. Even with one wheel fully braked at −0.13 m/s and the other at 0.30 m/s, the centre still moves forward at 0.085 m/s. |

[Inspect all 18 trials in the reference CSV](EXP004/reference.csv) · [Read the experimental protocol](EXP004/README.md)

The six starts illustrate specific behaviours. They cannot establish a general success rate. The controllers also differ in routing, memory and smoothing, so the corner result alone cannot tell us how much spiking contributed.

## Quick start

### Original EXP-004 simulation

Use Python 3.11 or 3.12 on a CPU. Keep EXP001 through EXP004 together. The simulator runs locally without a GPU, ROS 2, Gazebo or a physical robot.

```sh
git clone https://github.com/pushkkal0201-bit/Neuromorphic-turtlebot-navigation.git
cd Neuromorphic-turtlebot-navigation
```

**Windows Command Prompt**

```cmd
python -m venv .venv
call .venv\Scripts\activate.bat
```

**Linux or macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**On either platform**, install the dependencies, run the steering tests and generate the replay.

```sh
python -m pip install -r EXP004/requirements.txt
cd EXP004
python -m unittest discover -v
python run.py
```

Open `results/index.html` in a browser. Select **Corner**, press **Play** and compare the paths at **9.60 s**. Switch to **5 cm gap** and watch the braking spikes alongside the robot's motion.

The replay displays recorded trajectories. To try a different pose, edit `STARTS` in [trial.py](EXP004/trial.py) and rerun the script. Save any previous outputs first. Each run replaces the summary and 18 trajectory CSVs in `EXP004/results/`. Compare your summary with [reference.csv](EXP004/reference.csv).

## How the robot steers

This section describes the original EXP-004 controller.

```mermaid
flowchart TD
    A["Three range rays"] --> B["Encode distance as spike timing"]
    B --> C["Route events by direction"]
    C --> D["Left brake neuron"]
    C --> E["Right brake neuron"]
    D --> F["Count spikes over five frames"]
    E --> F
    F --> G["Apply wheel speeds one frame later"]
    G --> H["Update robot pose"]
    H --> A
    H --> I["Check body clearance for evaluation"]
    style B fill:#ccfbf1,stroke:#0f766e,color:#134e4a
    style D fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    style E fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
```

1. **Sense.** Every 20 ms, rays at +45°, 0° and −45° measure distance from the robot centre. Each emits one event between 1 and 19 ms. Earlier events indicate smaller gaps.
2. **Choose a turn.** A close left event activates the right brake and vice versa. A front event arriving by 6.9 ms selects the clearer side, with ties going left. The choice persists until the front event reaches 9.1 ms to limit rapid switching.
3. **Integrate.** Two LIF neurons process the routed events in time order. They retain voltage between frames and use a 60 ms membrane time constant.
4. **Brake.** Each wheel uses its neuron's spike count $n$ over the last five frames (100 ms). The next frame's wheel speed is $v = 0.30 - 0.43 \min(1,n/5)$ m/s.

The simulator checks the entire circular body for contact. Steering sees only the three rays, which can miss obstacles between beams. A positive front range can therefore coexist with side contact.

## Experiment guide

| Experiment | Research question | Evidence |
|---|---|---|
| [001 · Neuron dynamics](EXP001/README.md) | When does a neuron fire? | [Theory](EXP001/docs/theory.md) · [Baseline](EXP001/results/baseline.csv) |
| [002 · Motion and sensing](EXP002/README.md) | Does sampled contact agree with geometry? | [Scripted replay instructions](EXP002/README.md) |
| [003 · Sensory encoding](EXP003/README.md) | How much distance information survives encoding? | [Benchmark](EXP003/reference/benchmark.csv) · [Spike times](EXP003/reference/examples.csv) |
| [004 · Closed-loop steering](EXP004/README.md) | Can spikes steer the robot away from obstacles? | [Trial metrics](EXP004/reference.csv) |
| [004B · Close-range recovery](EXP004/RECOVERY.md) | Can the robot stop, pivot and resume motion? | [Paired trials](EXP004/recovery_reference.csv) |
| [005 · Randomized trials](EXP005/README.md) | Does recovery help on new layouts? | [Summary](EXP005/reference/summary.csv) |

### EXP-001 · Neuron dynamics

The simulated firing rates were within 1% of the analytical predictions at all three tested currents above threshold.

![Voltage traces, spike times, firing rates against theory and timestep errors for a single LIF neuron](EXP001/results/overview.png)

<details>
<summary><strong>Inspect the neuron model, equations and validation data</strong></summary>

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

#### Model and validation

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

[Neuron implementation](EXP001/src/neurons/lif.py) · [Unit tests](EXP001/tests/test_lif.py) · [Findings](EXP001/docs/findings.md)

</details>

### EXP-002 · Motion and sensing

The front ray starts 1.70 m from the obstacle. Subtracting the 0.15 m body radius leaves 1.55 m of travel. At 0.30 m/s, contact should occur at **5.167 s**. The simulator detects it at **5.18 s**, within one 20 ms sample. A second run pivots from 3 to 5 seconds on a fixed schedule, providing a reference trajectory for testing the encoders.

### EXP-003 · Sensory encoding

At both **10 cm** and **65 cm**, the neuron fires twice in 20 ms. The first spike arrives at **7.5 ms** and **9.9 ms**, respectively. Timing preserves a distinction that counting loses.

![Spike rasters, decoded gaps, noise sensitivity and approach replay](EXP003/reference/overview.png)

The benchmark compares 10,000 seeded random gaps over 0–2 m. Each encoder receives the same Gaussian noise samples. The table reports mean absolute error against the clean gap.

| Code | Distinct tokens | Mean error, clean (cm) | Mean error, 5 cm noise (cm) | Mean spikes per clean sample |
|---|---:|---:|---:|---:|
| Rate 20 | 3 | 17.35 | 17.68 | 1.10 |
| Rate 100 | 14 | 3.89 | 5.38 | 7.47 |
| Latency | 181 | 0.28 | 3.95 | 1.00 |
| Population | 8 | 6.21 | 7.07 | 1.00 |

Latency encoding gave the smallest error in this benchmark and supplies the steering input for EXP-004. The codes use different observation windows, timing precision and channel counts. Spike totals alone cannot establish energy savings.

<details>
<summary><strong>Reproduce EXP-001 through EXP-003</strong></summary>

Start in the repository root with the virtual environment active. These commands regenerate local outputs. Copy any results you want to keep before running them.

```sh
python -m pip install -r EXP001/requirements.txt -r EXP002/requirements.txt -r EXP003/requirements.txt
cd EXP001
python -m unittest discover -s tests -v
python run_experiment.py
cd ../EXP002
python -m unittest -v
python run.py --save-only
cd ../EXP003
python -m unittest discover -v
python run.py
cd ..
```

Run EXP-002 without `--save-only` to open the interactive motion replay.

</details>

## Reproduce the final wake-on-danger benchmarks

From the repository root with the Python environment active:

```bash
cd EXP028
python3 -m unittest discover -v
python3 wake028.py
cd ../EXP029
python3 -m unittest discover -v
python3 course029.py
```

Compare generated summaries against the committed reference CSVs. These are offline experiments and do not publish ROS velocity commands. Local outputs may be replaced; preserve previous results first.

## Limitations and next tests

- Freeze controllers and test unseen rooms and noisy corridors; retain timeouts in the analysis.
- Match conventional steering memory and smoothing before attributing gains to spikes.
- Preserve immediate raw braking while investigating thin-target misses and clutter-induced suppression.
- Archive live Gazebo scans, trajectories and contact evidence; distinguish range proxies from body clearance.
- Measure CPU time, memory and electrical energy separately on defined hardware.
- Conduct a literature review before asserting publication-level novelty.

The research logbook reports 343 passing experiment tests; the prior repository audit inventoried 343 test methods but did not independently execute them. The logbook also reports a 1.94 ms median combined-detector runtime on a Ryzen 5 3450U; raw timing records are not committed. These are reported local results, not independently reproduced measurements.

## Research record

**[Pushkkal Gupta](https://github.com/pushkkal0201-bit)** · [Reproduction log template](EXP001/docs/logbook.md) · [Baseline commit](https://github.com/pushkkal0201-bit/Neuromorphic-turtlebot-navigation/commit/8641906cbdf881a004bcbac25b3c448ae6fb7096)

The project uses AI-assisted implementations. Local reproductions include the EXP-011 and EXP-012 reference checks. The experiments use hand-designed control rules. Training, goal-directed navigation, physical TurtleBot3 validation and electrical measurements remain open.
