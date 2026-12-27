# EXP-030 · Continuous spiking wheel control in Gazebo

**Status — offline tests only. Live trial pending.** Can the original [EXP004 brain](../EXP004/controller.py) steer through a two-box scene without switching to a scripted passage?

## Reproduce

Use Python 3.12 with NumPy. From EXP030 run `python3 -m unittest discover -v`. A mock FINISH tests logging only.

Use only an isolated Gazebo simulation with no physical robot connected. Graph checks cannot guarantee isolation. Keep the Gazebo pause button available. In Ubuntu 24.04 with ROS 2 Jazzy and TurtleBot3 installed, launch one instance from the first terminal.

```bash
source /opt/ros/jazzy/setup.bash
export TURTLEBOT3_MODEL=burger
export GZ_SIM_RESOURCE_PATH="$(ros2 pkg prefix --share turtlebot3_gazebo)/models:${GZ_SIM_RESOURCE_PATH:-}"
ros2 launch turtlebot3_gazebo empty_world.launch.py
```

In another sourced terminal, from the repository root, inspect `gz model --list`. Only if the world contains ground_plane and burger, run `(cd EXP006D && python3 probe.py --setup near-left)` to add two static boxes. For an existing d_front and d_flank scene skip creation. Inspect the scene and use the [EXP006H reset](../EXP006H/README.md) only if needed. With no other controllers running, enter EXP030.

```bash
python3 continuous030.py --check
```

This checks the scene, ROS bridge and five stationary scans. It creates no velocity publisher. Only after a successful check and visual inspection, start a simulator run explicitly.

```bash
python3 continuous030.py --gazebo-drive
```

Ctrl+C requests a stop. Five zero commands are attempted on exit. Pause Gazebo immediately if commands persist or communication fails. Stop messages cannot be guaranteed after process failure. Do not use on hardware.

## What the trace means

- Scan medians use ±5° windows about +45°, 0° and −45°. These approximate EXP004 rays. The adapter makes no LiDAR-origin correction. The raw 360-beam stop at 0.25 m is independent of those medians.
- Keep one Controller instance. Advance in 20 ms odometry-time ticks with sample-and-hold. A delayed odometry update can require several neural steps. Only the last command is published. The trace marks each send. Sensor skew, stale streams, unexpected graph changes or an odometry gap above 100 ms abort the run.
- Convert wheel requests to forward speed (sum / 2) and yaw rate (right minus left divided by the original virtual track of 0.26 m). A common divisor limits magnitudes to 0.08 m/s and 0.40 rad/s while preserving requested curvature. The physical simulator path may therefore differ from EXP004. There is no extra planner.
- Finish at relative x ≥ 1.25 m. Bounds are −0.20 to 1.35 m in x and ±1.50 m in y. Timeout at 25 simulation seconds or 120 wall seconds. This measures progress only. Contact is unmeasured.

## Audit each attempt

Local results contain summary.json and, when frames exist, trajectory.csv. Within EXP030 run `python3 verify030.py results/RUN_ID` using the printed directory. Recompute spikes, wheel requests and scaled commands from the recorded three inputs. This verifies controller consistency only. Publishing does not establish receipt. Record scene, outcome, elapsed time, minimum sampled range, command count and motor spikes. Keep failed attempts. For mirrored comparison repeat from a fresh world with near-right. Screen-record the Gazebo window separately.

## Mirrored offline check

Run `python3 preview030.py` in EXP030. This uses EXP006D noiseless ray intersections every 200 ms and EXP002 ideal motion at 20 ms with no transport or acceleration delay. Only the two boxes are sensed. One deterministic start per side, no Gazebo physics.

| Flank | Outcome | Time (s) | Forward x (m) | Minimum sampled range (m) |
|---|---|---:|---:|---:|
| Near left | Travel bound | 23.68 | 0.980 | 0.296 |
| Near right | Travel bound | 23.80 | 0.998 | 0.292 |

Both paths turn away and exceed the lateral bound before reaching the finish line. The reactive controller has no goal-heading correction. Treat the directional response, stopping policy and course completion as separate observations. Do not remove the bound to manufacture a finish.
