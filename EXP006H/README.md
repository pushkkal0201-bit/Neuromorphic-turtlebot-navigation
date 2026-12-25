# EXP-006H · Gazebo closed-loop steering

Run one trial at a time in the isolated EXP006G Gazebo world on Ubuntu 24.04 with ROS 2 Jazzy. Keep physical robots disconnected. This program can publish velocity on /cmd_vel. A ROS graph check cannot guarantee physical isolation.

## First trial

From EXP006H, leave the simulation running and use a terminal focused on this command. Keep the Burger stationary at the origin with both EXP006G boxes present.

```bash
source /opt/ros/jazzy/setup.bash && python3 -m unittest discover -v && python3 drive.py --check && python3 drive.py --gazebo-drive --angle 30 --sectors 7
```

The check only reads state. The drive command positions d_flank 1.7 m from the origin at +30°, checks alignment and starts motion. Expect a right turn. Ctrl+C requests a stop. The program attempts five zero commands on exit. If communication fails or the process is killed, pause Gazebo directly. The Burger and side box remain at their final poses for inspection.

## Matched comparison

After inspecting the stopped robot, reset its simulated pose explicitly. The reset leaves the boxes in place. Each run takes a new odometry origin, since teleporting the model may leave wheel odometry unchanged.

```bash
python3 drive.py --reset-scene
```

Then repeat the same angle with the three-sector baseline.

```bash
python3 drive.py --gazebo-drive --angle 30 --sectors 3
```

Reset before each subsequent run. Compare both counts at ±30°, ±45° and ±60°. Keep all stops in the record. Scene geometry is matched but live sensor noise and message timing can differ.

## Controller and measurements

- The first frame uses EXP006F adaptive latency and a left tie break. Odometry closes the turn loop to approximately 0.8 radians. No translation is commanded during rotation.
- During the pass, each scan uses a new frame of adaptive side events. A side within roughly 0.50 m fires the opposite wheel brake neuron and adds a steering correction away from that side. Heading feedback and speed limits bound the command. This hybrid controller uses the same rule for both sector counts.
- The full scan, front sector, timing checks and pose bounds can veto motion. Command limits are 0.10 m/s and 0.40 rad/s. FINISH requires forward progress to x ≥ 1.25 m in the starting odometry frame. A correct initial turn and a finish are separate outcomes.
- Each local results folder includes the original flank pose and summary.json. If commands were logged, trajectory.csv and replay.html show the sampled path and spike counts. Open the replay in a browser and select Record WebM if supported. This is an odometry reconstruction. Use a screen recorder for actual Gazebo footage.
- Gap estimates use a 0.15 m disk and nominal box positions with relative odometry. OVERLAP_PROXY indicates estimated overlap. Neither that estimate nor the minimum laser reading is a contact sensor. Independent Gazebo contact validation remains open.

Tests cover synthetic scans, simulated trajectories, logging and a mocked ROS interruption. Actual Gazebo runs must be evaluated separately.
