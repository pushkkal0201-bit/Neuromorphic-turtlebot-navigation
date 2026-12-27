# A TurtleBot that dodges obstacles using spikes

The four weeks below describe the tentative internship plan. They group related experiments by learning objective, independently of the dates on which runs occurred. The project uses a custom Python neuron model. The first simulation is a circular robot with three range rays. The 3D tests use a simulated TurtleBot3 Burger.

## Week 1 · Predict a spike

**Question.** How much current must reach the neuron before it fires repeatedly?

The membrane obeys $\tau_m \frac{dV}{dt}=V_{rest}-V+RI$. With constant input the voltage tends toward $V_\infty=V_{rest}+RI$. If that limit lies above threshold, the time from reset to threshold is

$$T=\tau_m \ln\left(\frac{V_\infty-V_{reset}}{V_\infty-V_{threshold}}\right).$$

For the [calibration model](../EXP001/docs/theory.md), a 2 nA input raises the limiting voltage to −45 mV. With reset at −65 mV, threshold at −50 mV and a 20 ms time constant, the interval is about 27.73 ms. The [reference run](../EXP001/results/baseline.csv) gives 36.10 Hz against 36.07 Hz analytically. At 1.5 nA the voltage approaches threshold asymptotically.

![Firing rate over six input currents](../assets/figures/001-interval_rate_Hz.svg)

**Show** the [voltage and spike plot](../EXP001/results/overview.png) and [2D motion tests](../EXP002/README.md). Predict what equal wheel speeds do before playing the trajectory. Explain why a point sensor can miss an obstacle between rays.

## Week 2 · From a distance reading to a turn

The [encoding examples](../EXP003/reference/examples.csv) show two spikes in 20 ms at both 10 and 65 cm. The first spikes arrive at 7.5 and 9.9 ms. This example shows what a count discards. The [steering implementation](../EXP004/controller.py) uses a separate programmed latency mapping.

For a close obstacle on the left, the right motor neuron receives a braking input. If the right wheel slows, the left wheel travels farther and the robot turns right. The differential-drive yaw rate is $(v_R-v_L)/b$ for wheel separation $b$. One spike in a five-frame history reduces that wheel's request from 0.300 to 0.214 m/s. The history smooths the response but retains braking after the obstacle clears.

**Show** Wall and 5 cm gap in the [2D replay](../EXP004/README.md). The [wall run](../EXP004/reference.csv) lasts 12 s without contact. In the close start, the SNN contacts at 0.48 s and the rule at 0.54 s. Examine the [recovery intervention](../EXP004/RECOVERY.md) and its [broader comparison](../EXP005/reference/summary.csv).

## Week 3 · Identify what drives the Gazebo robot

[Read-only preview](../EXP006B/README.md) → [single-box passage](../EXP006C/TRIAL3.md) → [multiple sectors](../EXP006H/README.md) → [dynamic steering](../EXP010C/README.md).

The simulated LiDAR supplies ranges on `/scan`. In EXP006C the initial neural choice selects a turn. Odometry closes the rotation loop. A fixed pass command then takes over, subject to range and timing checks. The motor interface publishes velocity via `/cmd_vel`. Later neural proposals in that trial do not steer the pass.

**Show** the [trajectory](../EXP006C/reference/trial3.csv) and explain why a scan timeout should interrupt a run. The [crossing study](../EXP025B/README.md) adds a separate interlock. Its reported finish followed two interrupted trials. The repository documents hybrid simulation evidence. [EXP030](../EXP030/README.md) connects the EXP004 wheel decoder throughout a bounded pass. Live validation remains pending.

## Week 4 · Compare controllers fairly

[EXP029](../EXP029/README.md) repeats 20 starting heights at three noise levels per controller. The rule turns at 0.80 m in front or 0.68 m on a side. Each policy receives matched noise draws. The [scorer](../EXP029/course029.py) checks contact first, then the finish line, then the 15 s timeout. A run ends on first sampled contact, so its contact indicator is binary.

**Show** [finishes](../assets/figures/029-finish.svg), [timeouts](../assets/figures/029-timeout.svg) and [input activity](../assets/figures/029-inputs.svg). Explain why finishing time excludes timeouts. Compare the [shared-planner control](../EXP027/reference/summary.csv) before attributing an advantage to spiking.

### Chosen extension · Wake on danger

[EXP028](../EXP028/reference/summary.csv) holds ranges open, near and clear. The three scripted scenarios suppress 1,800 of 2,250 input events. The closed course saves a smaller fraction because the robot encounters different ranges. The gate retains sensing, membrane decay and braking history. Measure joules per completed course on hardware before drawing an energy conclusion.

### Review checklist

- [Experiment atlas](experiment-index.md) and [weekly log](week-1.md) record attempts, outcomes and explanations. Use the [run template](../EXP001/docs/logbook.md) to record the revision, parameters, failure and next question.
- [Demo and short talk](gallery.md) cover successful and failed runs. Public video, weekly presentation attendance and mentor sign-off remain unverified.
- Save a tested commit before changing a controller. Keep raw recordings private and record which run each figure uses.
