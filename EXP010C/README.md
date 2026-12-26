# EXP-010C · Dynamic steering in Gazebo

Does the EXP-009 controller finish a pass after the stationary EXP-010B preview? Run one trial per side. Record the first turn, any reversal, terminal state and minimum estimated clearance. These two scenes alone cannot establish a general success rate.

## Start with the far-right scene

Use an isolated Gazebo world with no hardware connected and no other velocity publishers. Keep the EXP-010B scene running with the Burger at the origin facing +x, d_front at (0.8, 0) and d_flank at (1.86676, −1.86676) m. Both boxes are axis-aligned, 0.4 × 0.4 × 0.5 m. The script checks poses and scans and leaves scene setup to the operator.

From the repository root in Ubuntu with ROS 2 Jazzy and NumPy installed, run the offline tests and read-only check.

```bash
source /opt/ros/jazzy/setup.bash && cd EXP010C && python3 -m unittest discover -v && python3 live.py --check --side right
```

Expect a LEFT preview. Only after verifying the scene, start one simulated drive.

```bash
python3 live.py --gazebo-drive --side right
```

Ctrl+C requests a stop. Pause Gazebo if command delivery fails. Before another trial, inspect the scene and restore the robot to its start pose. For the mirror, place d_flank at (1.86676, +1.86676) and use `--side left` for both commands. Expect RIGHT. The side argument checks geometry and supplies the clearance proxy. The controller selects its turn from the scan.

## Method and outputs

EXP-010B initializes the adaptive spiking decision and geometric gate. EXP-009 scores candidate headings, permits one early reversal and adjusts steering during the pass. EXP-006H enforces the turn, clearance and finish checks. The speed limits are 0.10 m/s and 0.40 rad/s. The run stops on stale data, invalid poses or a blocked pass. The script attempts five zero commands on exit.

After stopping, see `results/<timestamp>/summary.json` and, when samples exist, `trajectory.csv` and `replay.html`. The replay uses relative odometry and nominal box positions. The gap is a geometric estimate. Event counts cover controller inputs and motor spikes, excluding diagnostic computations. They do not measure electrical energy.

Offline tests compare both mirrored command sequences with EXP-009 on synthetic scans and mock the ROS interface. Live Gazebo outcomes require a separate run.
