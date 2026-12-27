# Offline verification

On Windows enter Ubuntu with `wsl -d Ubuntu-24.04`. From a Linux shell at repository root follow the [environment setup](../README.md) through installation. Then run

```bash
python tools/offline.py
python tools/generate_figures.py
python tools/verify_documentation.py
git diff --exit-code -- assets/figures
```

Discovery runs in a disposable copy without local results. Each process starts in the experiment folder to isolate module names. EXP028 and EXP029 regenerate in that copy. Chart generation rewrites tracked SVGs only in the figure directory and refreshes its manifest. Use a clean checkout.

For separate simulator sessions source `/opt/ros/jazzy/setup.bash`, export `TURTLEBOT3_MODEL=burger` and launch `ros2 launch turtlebot3_gazebo empty_world.launch.py`. Confirm fresh /scan and /odom before using the [stationary guide](../EXP024/README.md). CI excludes simulator sessions.
