# EXP-004 · Steering from spikes

Can a robot steer using three range measurements without a scheduled turn? This offline 2D experiment connects the motion model from EXP-002 and latency code from EXP-003 to two leaky integrate-and-fire (LIF) motor neurons. Each wheel command changes what the robot senses next.

## Run from the repository root

Keep all four experiment folders together. The Windows command assumes the virtual environment from EXP-001. For a new environment install NumPy with `python -m pip install -r EXP004/requirements.txt`.

```cmd
cd EXP004 && ..\.venv\Scripts\python.exe -m unittest discover -v && ..\.venv\Scripts\python.exe run.py && start "" results\index.html
```

On Linux or macOS with the environment active, use `cd EXP004 && python -m unittest discover -v && python run.py` and open `results/index.html` in a browser. The generated replay is self-contained. The file ending in .in is its source template.

Select **Corner**, press Play and compare the trajectories at 9.60 s. Then select **5 cm gap**. The first example shows a difference between the controllers. The second shows a shared failure. The chart shows braking spikes per frame. Playback visualizes recorded runs. To change a start, edit STARTS in trial.py and regenerate.

## Reference results

Six deliberately selected initial poses in the same room, with identical initial commands, ideal rays and a 12 s time limit. Entries show first contact time or a dash for no contact within the time limit.

| Initial pose | Straight | Rule | Spiking |
|---|---:|---:|---:|
| Head-on | 5.18 s | — | — |
| Left offset | 5.74 s | — | — |
| Right offset | 5.74 s | — | — |
| Wall | 2.84 s | — | — |
| Corner | 4.02 s | 9.60 s | — |
| 5 cm gap | 0.18 s | 0.54 s | 0.48 s |
| **Runs without contact** | **0/6** | **4/6** | **5/6** |

[Reference metrics](reference.csv) include path length, minimum body clearance and total motor spikes. In the head-on trial the spiking robot travelled 3.04 m, fired 132 motor spikes and kept at least 0.223 m clearance. The rule baseline kept 0.289 m. Neither controller reached a specified goal. These cases do not estimate general success rates.

## What drives the wheels?

1. Read three centre ranges at +45°, 0° and −45° every 20 ms. Each beam emits one event at 1–19 ms. Earlier events indicate smaller radial gaps. The encoder is regression-tested against every point in the EXP-003 grid.
2. Buffer one frame. A hand-coded circuit routes a close left event to the right brake and vice versa. A frontal event at or before 6.9 ms selects the clearer side, preferring left on a tie. The choice persists until the front event reaches 9.1 ms. This hysteresis limits rapid switches. The whole frame is available for routing before applying its output.
3. Replay the routed events in time order within each frame. Both motor neurons retain voltage between frames. They use EXP-001 resting, threshold and reset voltages with a 60 ms leak time constant. Between events, voltage relative to rest decays exponentially. Excitatory jumps can trigger a spike and reset.
4. Count each neuron's spikes over five frames, including the current frame. For count n the corresponding wheel receives 0.30 − 0.43 × min(1, n/5) m/s on the next frame. Maximum braking reverses a wheel. The first frame starts at 0.30 m/s on both wheels.
5. Integrate the differential drive. The evaluator checks the circular body against the walls and obstacles at each sample. Only the rays feed steering. Slight negative clearances reflect discrete contact detection.

The comparator uses instantaneous distance thresholds of 0.80 m ahead and 0.68 m to either side, with the same one-frame actuation delay and wheel limits. The spiking controller also has different routing, memory and smoothing. This comparison cannot isolate the effect of spikes.

## Failure and next test

At the 5 cm start, turning alone leaves too little space. Neither controller has a dedicated emergency stop. Test an independent stop condition and a matched non-spiking controller with the same hysteresis before attributing differences to neural dynamics. Next vary poses and noise on held-out courses.

Each run rewrites results/summary.csv and 18 trajectory CSVs. Ranges and clearance are in metres, heading in radians, speeds in m/s and input ticks in 0.1 ms. The final row marks termination with zero commands. Motor spike totals exclude sensory events and do not measure power.

AI-assisted deterministic simulation. No training, ROS integration or physical hardware validation is claimed.
