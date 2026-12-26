# EXP-025 · Observing a moving target with a stationary Burger

Stage one tests whether the EXP-023 detectors respond to a moving Gazebo visual. The observer subscribes to /scan and /odom. It never commands the Burger. Only the crossing mode adds a temporary visual model and removes it afterward. No collision geometry is attached to the panel.

## Run

Use the EXP-024 scene with ground_plane, burger near the origin, d_front at about 0.64 m sensor range and d_flank clear of the near side window. Leave Gazebo unpaused. Stop other velocity publishers. From EXP025 with earlier experiments present run

```bash
source /opt/ros/jazzy/setup.bash
python3 -m unittest discover -v
python3 crossing025.py --check
python3 crossing025.py --crossing
```

The offline tests use simulated arrays and mocked services. The check inspects the scene and collects eight stationary scans. Crossing repeats these checks and spawns a red 4 cm wide panel with gravity disabled. The [Gazebo velocity controller](https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1VelocityControl.html) sets the panel's initial speed to 0.08 m/s along the robot's forward axis. It starts 60 cm behind the scanner and 19 cm to its left, with nominal closest surface at 18 cm.

The probe captures 80 consecutive 5 Hz scans, then attempts removal of its unique exp025_ model even on interruption. If cleanup cannot be confirmed, inspect the printed name in Gazebo before repeating. A process kill or simulator crash can prevent cleanup.

## Read the output

The probe requires near returns to pass from above 120 degrees through the 90-degree region to below 60 degrees. If the panel fails to move or does not yield a sub-20 cm return, the program stops without reporting a successful comparison. Check plugin availability, scan continuity and rendering. The left window must remain free of unrelated close objects.

- first_ms measures simulation time from the first raw left-window return under 20 cm to the first detector alarm. A miss means no alarm during capture.
- alarm_frames counts scans containing a spike. A persistent target can cause intermittent spikes after reset.
- unsupported counts spikes on beams with no current sub-20 cm measurement.

Local scans, the bearing trace and detector summary stay under results/. Scoring runs after capture. This measures sensor-relative timing only. It does not establish physical contact, avoidance success, braking latency or independent ground truth.
