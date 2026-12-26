# EXP-010B · Stationary Gazebo steering preview

Do the original and adaptive encoders distinguish a far obstacle from an open side on the same scan? Does the EXP-009 planner keep that choice when it receives another stationary scan?

## Run

Use the existing EXP006D far-left scene with the Burger stationary at the origin, facing +x. The front box is at (0.8, 0) m and the left box is about 2.64 m away at 45°. Leave Gazebo running. From EXP010B in Ubuntu 24.04 run

```bash
source /opt/ros/jazzy/setup.bash && python3 -m unittest discover -v && python3 stationary.py --side left
```

For an already mirrored far-right scene, use --side right. The probe reads /scan and /odom. It cannot spawn objects, change poses or send velocity commands. It checks stationarity, scan timestamps, pose and sector ranges, and stops for an active velocity publisher. The side argument checks scene consistency and sets the reference label. The controller receives no side label.

## Read the output

The probe runs each first-frame policy on 20 fresh scans. The raw rule uses three distances. The tick rule and original SNN share the fixed encoder, which saturates above 2.15 m measured range. A tie defaults to left. The adaptive seven-sector selector and EXP-008 geometric override produce the initial EXP-009 decision.

Ten non-overlapping pairs exercise the EXP-009 planner at steps zero and one using the measured stationary poses. In a moving trial the second scan would follow a partial rotation. A stationary pair cannot validate that turn, later heading corrections, clearance or completion. Repeated samples from a single scene are correlated. Choosing away from the flank is a directional reference, not proof of a collision-free path.

## Evidence

Each successful run creates a timestamped local folder under results/ containing decisions.csv, pairs.csv and scans.npz. Replay the saved ranges and odometry poses without ROS using

```bash
python3 stationary.py --replay results/RUN_ID/scans.npz
```

Replace RUN_ID with the printed folder name. Earlier EXP006D CSVs contain three sector distances only and cannot reconstruct the additional bearings. Unit tests use synthetic mirrored scenes and a mocked ROS listener. Live data stays local.
