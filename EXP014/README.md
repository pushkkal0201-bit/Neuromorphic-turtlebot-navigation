# EXP-014 · Stationary Gazebo LiDAR measurements

Can a narrow target produce an isolated low beam? Compare temporal persistence on a stationary simulated TurtleBot3 Burger. This is a sensor experiment. No velocity publisher, controller changes or robot reset are included.

## Run in Ubuntu with ROS 2 Jazzy

Keep the default Gazebo world running and unpaused with ground_plane, burger at the origin pointing along +x, d_front near (0.8, 0), and d_flank in its distant EXP-010C position. Stop any velocity publishers. Run from the repository root.

```bash
source /opt/ros/jazzy/setup.bash && cd EXP014 && python3 -m unittest discover -v && python3 stationary014.py --check
```

The check reads the scene and sensor streams. After it passes, explicitly start the target sweep.

```bash
python3 stationary014.py --measure
```

The script adds one uniquely named static Gazebo model with two visual panels per distance. It attempts removal in a finally block and checks that the side windows clear. If interrupted or a service times out, inspect the model list before retrying. Only the generated exp014_ model should be removed if cleanup fails. The existing scene objects stay in place.

## Design and interpretation

The left panel is 160 mm wide and the right panel is 4 mm wide. Both face the scanner at nominal distances of 27, 23 and 18 cm. Positioning uses the Burger pose and approximate laser mount transform. These are sensor distances, not body clearance. The panels have no collision geometry. After settling, each distance contributes 40 simultaneous scans with 360 ranges each.

The summary reports detections below 35 cm in each 41-ray window, centre-beam mean and sample deviation for detected values, median beam count, scans with any reading below 20 cm, scans with exactly one such reading, and the longest same-ray streak in scan frames. A missed narrow panel is a detection result. Check the broad control and the narrow hit count before interpreting persistence.

The sensor model, beam alignment and renderer can affect detection. Width is confounded with side. A follow-up should swap sides. This does not reproduce the entire EXP-013 noise distribution or establish a safe filtering rule. No live results are claimed until the Gazebo measurements are collected.

Local outputs go to results under a timestamped directory with three raw scan CSVs and summary.csv. The unit tests use synthetic data and mocked subprocesses.
