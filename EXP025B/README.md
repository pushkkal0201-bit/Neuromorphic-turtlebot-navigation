# EXP-025B · Yielding to a moving panel in Gazebo

A simulated Burger creeps forward as the [EXP-025 panel](../EXP025/README.md) overtakes it on the left. It brakes, waits for the panel to pass, then turns right and advances a short distance. This is a controlled yielding manoeuvre. The panel has no collision geometry. The trial cannot demonstrate physical collision avoidance.

## Before the trial

Use only the isolated Gazebo world from EXP-025 with no hardware connected to the ROS graph. Keep the simulation running, with no other velocity publisher. The existing ground plane, Burger near the origin, d_front and d_flank are required. Keep earlier experiment folders alongside EXP025B.

```bash
source /opt/ros/jazzy/setup.bash
python3 -m unittest discover -v
python3 yield025.py --check
```

The tests use synthetic scans and mocked ROS endpoints. The check verifies the scene, LiDAR, stationary odometry and bridge endpoints. Neither initiates movement. After the check passes, start recording and explicitly request a single simulated trial.

```bash
python3 yield025.py --gazebo-drive
```

Ctrl+C requests a stop. The script sends five zero commands on exit and attempts removal of only its own temporary panel. A process kill or bridge failure can prevent cleanup. Pause Gazebo if the robot moves unexpectedly. Inspect the scene after a stop. A completed run leaves the Burger at its final pose.

## Decision logic

- Two rear-left observations start a 0.02 m/s creep. Missing tracks and approach limits stop the run. Raw range at or below 0.25 m triggers a hold before the neural threshold of 0.20 m. Below 0.15 m the trial terminates.
- The [corrected detector](../EXP023/README.md) runs on the measured scan history. A left-side spike during passage, subsequent front-left observation and three stopped scans with range above 0.36 m are required to turn. Missing confirmation prevents the exit manoeuvre. The conventional motion pair rule runs on the same scans for comparison only.
- The turn is clockwise at 0.32 rad/s to approximately 0.68 rad. After a settling scan, the exit travels about 0.14 m at 0.045 m/s. The script checks range, odometry, simulation timestamps, wall time, bridge endpoints and decision time. A check failure can stop the run early.

## Evidence

Local results include trajectory.csv, summary.json, scans.npz and path.svg. Coordinates use odometry relative to the starting pose. The gap proxy subtracts 0.15 m from the smallest LiDAR range, ignoring exact footprint, sensor offset and noise. It is an estimate only. Detector delays use the first left-side raw return below 20 cm as zero. Brake-to-still time uses the first subsequent scan with measured speed below 0.005 m/s. Timing resolution is 200 ms. FINISH indicates the commanded exit distance was reached. Verify final rest separately.

A synthetic 5 Hz fixture tests the state sequence and interruption handling. Live Gazebo performance remains to be measured.

## Diagnosing an interrupted run

Run the following from EXP025B, replacing RUN_ID with a saved trial directory name.

```bash
python3 yield025.py --replay results/RUN_ID/scans.npz
```

This offline mode reads saved ranges only. It uses no ROS connection. It compares the two streaming detectors with the original full-history calculation for every scan after first-frame priming and reports detector-only timings. It assumes the original uniform 5 Hz grid. Offline timing cannot reconstruct missed callbacks or prove what caused a previous stall.

The live path retains only the detector state needed for the next update. Raw scans are still buffered for export. Motion limits and stop thresholds are unchanged. The watchdog distinguishes startup (8 seconds), lack of scan progress (1.5 seconds after starting), and total drive time (150 seconds). These are wall-clock limits. The 26-second simulation limit is separate.

For new runs, inspect last_timing in summary.json for callback ages, simulation stamps, time since the last processed scan and spin duration. The trajectory CSV records decision time, sensor ages, skew and whether a command was published. A successful publish does not confirm execution. The gap between processed scans includes calculation, callback handling and waiting for the simulator.
