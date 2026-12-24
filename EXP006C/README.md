# EXP-006C · Single-box turn and pass

**Gazebo simulation only.** Use a separate ROS domain from physical robots. This program sends TwistStamped commands on /cmd_vel. It does not provide a hardware watchdog. Never connect a physical robot to this experiment.

## Starting scene

Use the EXP-006B scene in a playing Gazebo world. Keep just ground_plane, burger and test_obstacle. The fixed 0.4 m square box is centred at (1, 0) m. Start stationary near (0.20, 0) m facing +x, with a forward scan near 0.65 m. No other velocity publisher should be running. The model check verifies names only. Confirm the actual scene visually first.

From the repository root in Ubuntu 24.04 with ROS 2 Jazzy, NumPy and the TurtleBot3 bridge active, run

```bash
source /opt/ros/jazzy/setup.bash
cd EXP006C
python3 -m unittest discover -v
python3 dodge.py --gazebo-drive
```

Ctrl+C requests a stop. If motion continues, pause Gazebo immediately and end the simulation before resuming. Five zero commands are attempted at shutdown. A process crash, forced kill or lost bridge can prevent delivery. Reset the scene before repeating.

## Interpretation

The EXP-006B preview chooses a direction on the initial scan. Equal open sides favour left. A scripted controller then rotates at 0.40 rad/s to at least 0.77 rad, pauses one scan and advances at 0.10 m/s until odometry reaches x ≥ 1.45 m. The box ends at x = 1.20 m. The trial ends on a diagonal. There is no return to the centreline. Later neural proposals are logged and the recovery state can veto motion, but steering during the pass is fixed.

Review results/run_*.csv for poses, scan ranges, spikes, proposed steering and commanded velocities. FINISH records a commanded stop at the odometry target. Check final velocity and review the GUI for contact separately. Laser range is measured from the sensor, not the robot surface. This demonstration cannot establish a collision-free success rate or isolate the effect of spikes.

Offline tests include synthetic ray intersections with the box and a simple planar motion model at 5 Hz. Gazebo dynamics, latency, bridge behaviour and live stopping require local verification. Stale data, unexpected poses, blocked forward travel, close or invalid returns, and time limits can terminate the trial early.

## Diagnose timing without moving

With the simulation playing, run `python3 timing.py` from EXP006C. It observes /scan and /odom together for 45 wall seconds. It creates no velocity publisher. See results/timing_*.csv. Receipt ages are wall seconds since the latest callback. Signed skew is the scan stamp minus the odometry stamp in simulation seconds. Negative skew means the scan timestamp is earlier. The check uses the latest pair at each poll once both streams are present. A pause can trigger the limits.

The unchanged drive limits are 1.5 s per receipt age and 0.45 s absolute skew. The drive program now includes timing columns in the run CSV and logs abort details in a matching .stop.txt file. A clean stationary check cannot exclude an intermittent problem while moving.
