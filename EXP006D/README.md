# EXP-006D · Does spiking change the first turn?

**Offline result.** On 120 two-box layouts the SNN and the encoded rule made the same initial decision every time. Comparing unencoded distances finished 21 more runs. This experiment tests the first turn of the hybrid controller. It does not measure continuous neural steering or energy use.

![Completed runs by layout and turn selector](reference/comparison.svg)

| Layout | Raw distance | Encoded rule | SNN |
|---|---:|---:|---:|
| Near the diagonal | 40/40 | 40/40 | 40/40 |
| Far along the diagonal | 40/40 | 20/40 | 20/40 |
| Offset from the diagonal | 21/40 | 20/40 | 20/40 |
| **Total** | **101/120** | **80/120** | **80/120** |

[Summary CSV](reference/summary.csv) · [Controller](../EXP004/controller.py) · [Gazebo precursor](../EXP006C/TRIAL3.md)

## Reproduce from the repository root

Keep the previous experiment folders in place. The offline run uses Python and NumPy only.

```bash
cd EXP006D
python3 -m unittest discover -v
python3 benchmark.py
```

Compare results/summary.csv with reference/summary.csv. Full trial records, including the random seed for each matched case, are in results/trials.csv. Rerunning replaces these two local outputs.

## What changes between controllers?

1. **Raw** compares the two side medians in metres.
2. **Ticks** compares the latency codes without running motor neurons.
3. **SNN** uses the original EXP006B preview and EXP004 controller.

All three observe median ranges in ±5° sectors centred at +45°, 0° and −45°. All start with a close frontal obstacle, both sides beyond 1 m and the same initial measurements. Every selector favours left on ties. In this range the front triggers the turn, and the side events do not apply additional braking. The SNN picks the braking side by comparing latency codes before either motor neuron fires. The agreement follows from this design.

The original EXP006C Trial controls the turn, settling, diagonal pass and stop in every arm. Neural suggestions after the initial decision do not steer the pass. A close-range veto stops the run. This benchmark uses synthetic 5 Hz scans, instantaneous command execution and planar kinematics. It excludes ROS timing, rendering and wheel slip.

## Inspect a failure

In case **far-00-left**, the left sector measured 2.471 m and the right measured 3.500 m. Subtracting the 0.15 m radius and clipping the gap at 2 m maps both to tick 190. Both encoded selectors turned left towards the second box and stopped at the forward-gap check. The raw rule turned right and finished. Across the far group this happened on all 20 left placements. Off-axis boxes often fell outside the narrow sectors, limiting all three methods.

## Protocol and limitations

- Seed 625 generates 20 geometries per layout and mirrors each across the x axis. The 120 cases are structured stress tests with correlated mirror pairs. Do not extrapolate their completion rates to general navigation.
- The robot starts at (0.20, 0) m. Both boxes are 0.40 m square. The front box sits at (1, 0) m. The second box lies at 1.48–1.83 m and 42–48° for near, 2.57–2.71 m and 44–46° for far, or 1.45–1.70 m and 28–34° for offset, with mirrored bearings on the right.
- Cast 360 rays from 3.2 cm behind the centre. Give the three selectors the same Gaussian noise draws per time and ray (1 cm standard deviation). A missed ray maps to 3.5 m during sector extraction.
- FINISH requires x ≥ 1.45 m with the original heading and forward checks. No sampled contact occurred using a 0.15 m circular proxy. Unfinished runs stopped early. There were 19 close-range stops for raw. Each encoded variant had 20 close-range and 20 forward-gap stops. This is a single manoeuvre with two obstacles, not a route planner.

## Optional stationary Gazebo validation

This check adds two static boxes and compares first decisions. It sends no velocity commands. Use only a fresh empty Gazebo world with one stationary Burger at the origin, no other models except ground_plane, and no command publisher. Keep the GUI running. Start a second Ubuntu terminal in this folder.

```bash
source /opt/ros/jazzy/setup.bash
python3 probe.py --setup far-left
```

The probe translates both boxes by −0.20 m in x to preserve relative geometry from the origin. Twenty fresh scans evaluate independent first-frame decisions in the same scene. Expect raw RIGHT and the two encoded methods LEFT. These are repeated observations of one scene, not 20 navigations. Check the box positions visually. The probe leaves them in place. Use python3 probe.py without --setup to sample again. For another configuration, fully restart the simulation and choose near-left, near-right or far-right.

The Gazebo probe requires local verification. No live EXP-006D results have been recorded here.
