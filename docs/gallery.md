# Demonstration gallery

[Interactive course](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/evaluation.html#wake) · [Corridor replay](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html)

![Single-room simulated finishes](../assets/figures/029-finish.svg)

Run `(cd EXP029 && python3 course029.py)` to regenerate the counts. The corridor comparison reuses EXP011.

[Gazebo trajectory](../EXP006C/reference/trial3.csv) · [Trial notes](../EXP006C/TRIAL3.md) · [Moving panel protocol](../EXP025B/README.md)

EXP025B recording unavailable publicly. Follow the protocol's stationary check before considering any simulator drive. No physical runs documented.

![Conceptual signal flow](../assets/animations/pipeline-flow.svg)

[Static fallback](../assets/diagrams/pipeline.svg). The animation illustrates order only.

## Three-minute technical demonstration

| Time | Show | Explain |
|---|---|---|
| 0–40 s | [Single neuron](../EXP001/results/overview.png) | Predict threshold crossing, then compare theory and simulation. |
| 40–85 s | [Wall and 5 cm start](../EXP004/README.md) | Trace a left input to right-wheel braking. Pause at the failed start. |
| 85–125 s | [Gazebo trial](../EXP006C/TRIAL3.md) | Point out the transition from neural direction choice to odometry control. |
| 125–180 s | [Wake comparison](../EXP029/reference/summary.csv) | Report the finish denominator, excluded timeouts and event proxy. Explain what a wattmeter would add. |

For a video, record these views with the experiment label and playback speed visible. Label any trajectory reconstruction as a replay. No recording is embedded here.
