# Reference findings · EXP-001

Each baseline simulation lasts 1,000 ms with a 0.1 ms Euler step and no reset hold. The starting voltage equals the reset voltage. The time constant is 20 ms.

| Current (nA) | Spikes in 1 s | First spike (ms) | Interval rate (Hz) | Theory (Hz) | Relative error |
|---|---:|---:|---:|---:|---:|
| 0.5 | 0 | — | 0 | 0 | undefined |
| 1.0 | 0 | — | 0 | 0 | undefined |
| 1.5 | 0 | — | 0 | 0 | undefined |
| 2 | 36 | 27.7 | 36.101 | 36.067 | 0.093% |
| 3 | 71 | 13.9 | 71.942 | 72.135 | 0.267% |
| 5 | 138 | 7.2 | 138.889 | 140.184 | 0.924% |

At 3 nA the simulated interval is 13.9 ms. Spike 71 occurs at 986.9 ms and spike 72 at 1,000.8 ms, just outside the window. This explains why the count is 71 while the reciprocal of the mean interval gives 71.94 Hz. Absolute relative error compares the interval rate to continuous theory. The denominator is zero for silent cases, so their CSV error fields are blank.

## Sensitivity at 3 nA

Change one parameter at a time from baseline. The 54 rows of sensitivity.csv include repeated baseline settings as controls.

| Parameter | Settings | Simulated rates (Hz) |
|---|---|---|
| Time constant (ms) | 10, 20, 40 | 144.93, 71.94, 36.10 |
| Threshold (mV) | −55, −50, −45 | 123.46, 71.94, 45.45 |
| Refractory hold (ms) | 0, 2, 5 | 71.94, 62.89, 52.91 |

The first spike stays at 13.9 ms as the hold increases because the hold begins after a spike. A longer membrane time constant also delays the first spike. This difference matters if a robot needs to react promptly while limiting follow-up spikes.

## What to investigate next

The 42 rows of timestep.csv compare seven step sizes, two methods and three currents. At a coarse 1 ms step, an exact subthreshold update can have larger rate error than Euler because both round event times to a grid. See theory.md.

These are deterministic model checks. They provide no measurement of power, robot reaction time or navigation success. Test the next hypothesis with pulses of varying duration and repeated hazards. A hold that conserves spikes on one pulse could cause a second pulse to be missed.
