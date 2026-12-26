# EXP-016 · Moving targets and beam persistence

A target can stay close while changing LiDAR beams between scans. In this offline benchmark, every temporal method missed 480 of 948 sampled encounters. **Keep raw proximity monitoring independent of temporal confirmation.** This study sends no motion commands.

| Detector | Sampled encounters detected | False frames / 27,450 | Median delay on detections | Active one frame after exit / 804 | Beam events |
|---|---:|---:|---:|---:|---:|
| Raw | 948/948 | 619 | 0 ms | 202 | 94,465 |
| Consecutive | 468/948 | 85 | 200 ms | 59 | 69,975 |
| Two of three | 468/948 | 392 | 200 ms | 303 | 78,487 |
| LIF | 468/948 | 71 | 200 ms | 45 | 37,873 |

## What caused the misses?

- **Sampling.** Of 1,008 encounters, 60 occurred entirely between scan timestamps at 1.60 m/s. All methods lacked an in-range sample for those encounters. They are excluded from the 948 denominator.
- **Short exposures.** The temporal methods missed all 300 one-frame and 90 two-frame encounters. They also missed 90 of 558 exposures lasting at least three frames.
- **Angular motion.** In clean data, all 60 LIF misses lasting two or more frames had no beam below 20 cm in two consecutive scans. This separate diagnostic includes two-frame cases. It is distinct from the 60 between-scan encounters.
- **Tradeoff.** Fewer active outputs can reflect missed targets or voltage resets. These counts do not measure energy. A useful follow-up is to test evidence sharing across nearby angles while preserving the immediate stop check.

## Protocol

A fixed point scanner samples 360 instantaneous rays at 5 Hz for 41 frames. Circular targets of radius 2 cm approach, cross, recede, pass and return, or cross on opposite sides. Radial centre distances are clipped to 18–60 cm. Transverse paths pass at 19 cm centre distance. The multiple-target paths are offset by one sample and avoid mutual occlusion. Intermittent means a return pass with a clear interval.

Five trajectories × four speeds (0.15, 0.45, 1.20, 1.60 m/s) × 12 equally spaced scan phases × three Gaussian range noise levels (0, 1, 3 cm) give 720 episodes. Each phase and trajectory uses matched noise draws across levels and identical input across the four unchanged EXP-015 methods. Episodes with two targets or two passes contribute two encounters. Counts are paired and share conditions.

Truth uses disk surface distance strictly below 20 cm at each timestamp. The scoring region is the target's front or rear half-plane. A hit requires any alarm there during the sampled encounter. False frames are alarms in that region while the target is outside the limit. Delay starts at the first positive sample, excluding unsampled time and braking. Post-exit activity includes noise and detector memory. Receding targets start nearby. Approach trials have no exit. In the summary, frames group 3 means three or more. Only LIF beam events are spikes.

## Run offline

From the repository root with Python and NumPy installed, run

```bash
cd EXP016 && python3 -m unittest discover -v && python3 motion016.py && python3 verify016.py
```

Local results contain encounters.csv, summary.csv and overlap.csv. Verification checks paired identities, recomputes the aggregate and regenerates the clean overlap diagnostic. No Gazebo runs or physical robot trials are included.

[Summary](reference/summary.csv) · [Clean overlap audit](reference/overlap.csv) · [Detector definitions](../EXP015/README.md)
