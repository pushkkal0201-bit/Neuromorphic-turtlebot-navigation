# EXP-006C · A left turn past a single box

[Trajectory data](reference/trial3.csv) · [Run the experiment](README.md) · [Controller](dodge.py)

On 25 December 2026, the simulated TurtleBot3 Burger reached FINISH on the third attempt. ROS 2 Jazzy bridged the Gazebo Harmonic simulation. The box was 0.40 m square in plan, centred at (1.00, 0.00) m.

## What controlled the robot?

At the first scan the front sector measured 0.621 m. Both sides returned 3.50 m after range capping. The spiking controller's tie rule favoured left. The program committed to that direction, rotated using odometry, then commanded 0.10 m/s along a diagonal. Later neural proposals were logged. The pass used fixed steering with sensor checks.

| Measurement | Trial 3 |
|---|---:|
| First and last odometry positions (m) | (0.235, 0.000) → (1.459, 1.311) |
| Elapsed scan time | 20.4 s |
| Odometry path length | 1.794 m |
| Lowest recorded LiDAR return | 0.271 m at 8.8 s |
| Peak absolute scan–odometry timestamp difference in logged rows | 0.160 s |
| Logged scans | 103 |
| Final Gazebo position (m) | (1.439, 1.310) |
| Subsequent reported linear and angular velocity | Zero |

The x ≥ 1.45 m finish test uses odometry. Gazebo's subsequent x coordinate was 1.439 m, about 2 cm behind the last odometry estimate. The nearest laser return measures distance from the sensor. A contact sensor was not logged.

## Audit the result

Source run ID 1798204080254169028. Subtract the first stamp_ns from the last and divide by one billion for elapsed simulation seconds. Sum Euclidean distances between successive x,y pairs for travel. The 103 rows preserve only the last neural frame per scan. They contain 14 left and zero right spikes. Replaying the controller with the preceding scan held between samples reconstructs 108 left and zero right spikes over 1,021 frames.

The first attempt stopped after the turn when the front reading stayed low. The second stopped during the pass on a sensor timing check. The third reached the odometry threshold. These debugging attempts do not establish a success rate. Future runs should record contact events and compare against a matched non-spiking turn selector.
