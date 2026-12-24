# EXP-006B · Read-only steering preview

Run with Gazebo playing, one simulated Burger and the ROS bridge running. In Ubuntu 24.04 with ROS 2 Jazzy and NumPy, start at the repository root.

```bash
source /opt/ros/jazzy/setup.bash
cd EXP006B
python3 -m unittest discover -v
python3 observe.py
```

The tests use synthetic scans, including a mock subscription. The observer reads 20 usable scans or times out after 45 wall seconds. It never publishes velocity commands. Each session creates a timestamped CSV under results/. Test output is separate from the live lines following READ ONLY.

## Interpretation

- L/F/R are median sensor ranges in metres within 5 degrees of +45, 0 and −45 degrees. Positive infinity maps to range_max. Missing sectors reset the preview. A clear reading of 3.50 m may mean no return.
- EXP004 latency coding and the two motor neurons feed the EXP004B guard. LEFT means the proposed left wheel speed is lower. Equal clear sides favour left on initial front obstruction.
- Scan header timestamps drive 20 ms neural steps. Intervening steps hold the previous sample. Gaps over 500 ms or a clock reversal restart the controller. The CSV records the final step per accepted scan, including spikes for that step only. The front tick unit is 0.1 ms.
- These are approximations. The Burger LiDAR origin differs from the EXP002 robot centre, and the original 15 cm radius, wheel model and thresholds remain uncalibrated for Gazebo. No command delay, vehicle motion or collision avoidance is evaluated here.

For a stationary box about 0.65 m ahead and both sides open, expect a proposed LEFT turn. Check actual ranges and steering before any closed-loop experiment.
