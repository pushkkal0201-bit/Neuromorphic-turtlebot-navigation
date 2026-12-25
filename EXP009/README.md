# EXP-009 · Dynamic steering under noisy LiDAR

**Dynamic steering finished 163 of 180 fresh offline test cases, compared with 137 for the EXP-008 path gate on the same cases.** It recovered 31 finishes and lost five. All five losses were in corridors. The dynamic controller ended 12 runs with a close stop and five with a blocked path.

| Test policy | Finishes | Mean minimum gap | Input events | Motor spikes |
|---|---:|---:|---:|---:|
| EXP-008 path gate | 137/180 | 13.70 cm | 98,817 | 6,004 |
| Locked | 137/180 | 16.39 cm | 68,798 | 5,018 |
| Same side | 139/180 | 16.86 cm | 67,995 | 5,128 |
| Dynamic | 163/180 | 17.75 cm | 69,473 | 4,902 |

| Scene | Path gate | Dynamic | Gained | Lost |
|---|---:|---:|---:|---:|
| Hidden flank | 42/60 | 60/60 | 18 | 0 |
| Asymmetric passage | 48/60 | 54/60 | 6 | 0 |
| Corridor | 47/60 | 49/60 | 7 | 5 |

The early switch explains the 24 additional finishes over same-side steering. All 24 switches came from just four hidden-flank geometries (pairs 1, 3, 6 and 7) repeated across mirrors and noise levels. Heading updates without switching recovered seven finishes and lost five versus locked steering. These results warrant a larger set of independent geometries.

At 3 cm noise the dynamic policy finished 52/60 versus 38/60 for the path gate. The comparison includes several changes, so it cannot isolate filtering alone. Dynamic used 29.70% fewer input events than the path gate overall, while using more than the same-side variant. The earlier EXP-008 score of 114/180 used different layouts.

## Run locally

From EXP009 with Python 3 and NumPy installed, run

```bash
python3 -m unittest discover -v && python3 benchmark009.py && python3 verify.py
```

This runs the offline planar simulator without ROS or Gazebo. Progress prints every 18 cases. The verifier checks the case inventory, input totals and paired gains and losses. It rebuilds [the summary](reference/summary.csv) from results/trials.csv and checks it against the local and published tables.

## Which decisions can change?

Every controller begins with the [EXP-008 path gate](../EXP008/README.md). All three new variants share a selective input policy and the same set of candidate headings. The initial rotation still aims for about 0.8 radians. The target heading guides the forward pass.

| Policy | Initial left/right choice | Heading during the pass |
|---|---|---|
| Path gate | Original EXP-008 choice | Original 0.8 rad magnitude |
| Locked | Original choice | Hold the target selected at the first scan |
| Same side | Original choice | Update the target on the chosen side |
| Dynamic | One early chance to switch sides | Update the target on the chosen side |

The comparison between locked and same side isolates the heading updates. Comparing dynamic with same side isolates the early switch. Differences from EXP-008 include changes to both planning and input activation.

### Prediction, memory and limits

1. Project current LiDAR returns onto five straight segments on each side with heading magnitudes from 0.68 to 0.92 radians. Each segment extends toward the finish plane with a 12 cm buffer, capped at 2.5 m. Score clearance with penalties for a blocked forward beam and deviation from 0.8 radians. This assumes static obstacles and does not predict moving-object velocities.
2. On the second scan, before substantial rotation, dynamic can reverse the initial choice if the other side's best filtered score exceeds the current side by 0.055. The robot has turned only 0.08 rad at that point. Later updates stay on that side. During the pass, a rolling median of up to three score vectors and a 0.018 switching margin limit rapid changes. Rotation-only scans after the second scan do not enter the filter.
3. Use seven input events on the initial decision. During motion use three unless an extra sector at ±30° or ±60° reads at most 52 cm. Stay wide for two more active scans after the last trigger. The LIF brake spikes adjust the angular velocity around the target. The planner and gate still inspect raw readings. Event counts exclude that work and cannot quantify electrical power.
4. Reuse EXP006H's raw stop checks before applying any heading correction. Scans below 20 cm or disk clearance below 6 cm stop motion. A blocked forward check, elapsed time over 25 s or a pose violation also ends the run. Forward speed is limited to 0.1 m/s and angular speed to 0.4 rad/s while rotating or 0.2 rad/s during forward travel. Replanning occurs before a stop. Stops remain terminal.

## Protocol and limitations

Seed 9001 supplies 36 development cases. Development showed that headings near 1 radian could exceed the time budget, so the candidate set was capped at 0.92 before evaluation. Seed 91377 supplies 180 fresh test cases across hidden flank obstacles, asymmetric passages and short corridors. Each family has 10 base geometries, mirrored and repeated at 0, 1 and 3 cm Gaussian noise. Each paired comparison uses the same noise draws per time step across policies, with range changes due to their own trajectories.

The 180 test cases represent 30 underlying geometries. Mirrored layouts and noise levels are correlated. The simulator uses perfect odometry and 0.2 s integration. Its minimum gap is the smallest sampled distance between a 15 cm disk and the obstacle surfaces, including stopped trials. The finish condition tests forward progress, not arrival at a shared goal pose. No live robot, Gazebo or hardware energy measurements are included.
