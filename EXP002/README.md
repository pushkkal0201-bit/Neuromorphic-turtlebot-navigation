# EXP-002 | Differential drive and three range sensors

From the repository root in Windows CMD run

```cmd
cd EXP002 && ..\.venv\Scripts\python.exe -m unittest -v && ..\.venv\Scripts\python.exe run.py
```

Use Python 3.11 or 3.12 with Matplotlib. To install dependencies in an existing project environment, run `..\.venv\Scripts\python.exe -m pip install -r requirements.txt` from EXP002. No GPU needed. Add --save-only to run.py to export CSV and PNG files without opening a window. Each run replaces the outputs in results. Keep copies before changing the model.

## Lab exercise

The replay starts at 3 s. Drag the slider, press Play or select Switch run. The dashed line is the planned path through the recorded run. The dark trail shows the path so far. Shading in the chart marks the pivot. The slider follows simulation time and playback speed depends on your PC.

1. At 0 s the robot centre is at (0.5, 1) facing east. The obstacle begins at x = 2.2 m. The front sensor measures 1.7 m, while the robot's front edge is 1.55 m away.
2. Predict the range after 3 s travelling at 0.3 m/s. Compare the prediction to the orange curve.
3. Watch the pivot from 3 to 5 s. At 5 s the robot faces north. The front ray now sees the wall at 2 m. Sharp range changes occur as rays move on or off the circular obstacles.
4. Switch to straight drive. Predict contact time using 1.55 / 0.3. Contact is first detected at 5.18 s, within one 20 ms sample of the analytical 5.1667 s. That 4 mm overlap is a sampling artifact. The model stops on detection and does not model impacts.

## Implementation

Read robot.py first. Wheel speeds are linear in m/s. Their mean is forward speed. Right minus left divided by the 0.26 m track width gives angular velocity in rad/s. The pose update integrates a circular arc for constant wheel speeds. Opposite wheel velocities turn the robot in place. The collision check uses the full circular body and all obstacles independently of the three ideal rays at +45, 0 and −45 degrees. These are teaching parameters, not calibrated TurtleBot3 specifications.

Tests cover straight, pivot and arc motion, ray geometry, clearance and both trajectories. The scripted turn is independent of sensor input. No spiking controller is present. Next replace the clock trigger with a decision driven by readings. Three rays can miss objects between beams.

## Logbook prompts

Record date, command, test outcome, measured front ranges at 0, 3 and 5 seconds, predicted and sampled contact time, a screenshot and one limitation. Explain why the sensor can still report a positive distance at contact. Credit AI-assisted code and distinguish reference results from local observations.
