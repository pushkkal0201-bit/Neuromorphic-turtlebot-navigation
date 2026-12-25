# EXP-006G · Stationary Gazebo angle sweep

Does the seven-sector first-turn selector resolve the ties that occur when the side box falls outside the original ±45° sectors?

## Run in Ubuntu 24.04 with ROS 2 Jazzy

Keep the EXP006D simulation running in world `default`. The expected models are ground_plane, burger, d_front and d_flank. The Burger should be stationary at the origin facing +x, with no velocity publisher. Both boxes should be axis-aligned and d_front centred at (0.8, 0, 0.25) m. From EXP006G run

```bash
source /opt/ros/jazzy/setup.bash && python3 -m unittest discover -v && python3 sweep.py --sweep
```

The script subscribes to /scan and /odom. It issues no velocity commands. The explicit sweep flag enables Gazebo pose requests for d_flank only. It prints the initial position and attempts to restore and verify it on exit, including ordinary errors. If forcibly terminated or if Gazebo disconnects, check the box pose manually before another experiment.

## Protocol

- Place the side box at radius 1.70 m from the world origin at +30°, −30°, +45°, −45°, +60° and −60°. Positive angles are left. Confirm each pose via Gazebo.
- Wait for three consecutive scans with a median range of 1.25–1.85 m within ±2° of the requested direction and over 2.5 m at the other five directions. These warm-up scans are excluded. A failed alignment times out and stops the session.
- Record the next 20 fresh synchronized observations per pose. Recheck alignment and flag any drift. Read the actual scan angle increment. Use ±5° sector medians with infinite returns capped at 3.5 m.
- Compare the same scan with the EXP006F three- and seven-sector adaptive first-turn logic. Each decision starts with fresh motor neurons. A tie defaults to left, which can yield a correct turn by chance for a right-side box.

## Read the output

Local results go to results/&lt;timestamp&gt;/scans.csv and summary.csv. The first contains sector medians, tick comparisons and decisions. The second totals turns away from the side box, tied decisions, direction switches, input events and motor spikes. Check that all six rows have 20 aligned scans. Partial files can remain after a stop.

The offline tests include synthetic scans and a mocked ROS session. Live results require running the command in Gazebo. The 120 readings measure repeated decisions in six stationary poses. They cannot establish navigation success, energy use or robustness to other noise levels.
