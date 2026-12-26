# Week 1 research record

**Pushkkal Gupta · 21–26 December 2026 · IIT Delhi winter internship**

[Read the four-page report](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/Week1_TurtleBot.pdf) · [Explore the replay](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html) · [Return to the project](../README.md)

## What to demonstrate

1. Open the corridor replay. It starts on a fresh case with 1 cm noise, the one paired case where the spike correction recovered a finish. Switch between Hybrid and Spike and scrub through the closest approach.
2. Compare all cases at 3 cm and 4 cm. The original and spiking versions finished the same number at both levels.
3. Open the original simulations and inspect the 5 cm start in EXP-004. Explain why the controller needs an independent stop check.

## Evidence and limitations

Offline figures come from the [experiment snapshot](https://github.com/pushkkal0201-bit/Neuromorphic-turtlebot-navigation/tree/6be0b5c1caa250273e3870b424e68fcfe09cef4e). Gazebo observations come from local ROS 2 Jazzy and TurtleBot3 Burger runs. The numbers below are run summaries. The two EXP-010C drives are distinct from the synthetic corridor trajectories in the interactive viewer.

| EXP-010C run ID | Flank | Turn | Final x, y (m) | Minimum gap proxy | Scans | Inputs | Motor spikes |
|---|---|---|---|---:|---:|---:|---:|
| 1798273228993039775 | Right | Left | 1.25, 1.65 | 21.04 cm | 117 | 351 | 6 |
| 1798273426656317361 | Left | Right | 1.25, −1.65 | 20.93 cm | 116 | 355 | 7 |

Neither drive reversed or changed its target. The comparison measures two simulated passes. No physical robot or electrical power measurements were involved. EXP-006A labels the setup notes here and links to the follow-up sensor check.

## Experiment notes

### [EXP-001 · Single-neuron validation](../EXP001/README.md)

**Offline.** 8 tests passed. Firing rose from 36.101 Hz at 2 nA to 138.889 Hz at 5 nA.

The leaky integrate-and-fire model stayed silent at 1.5 nA. At 5 nA the continuous solution predicts 140.184 Hz. The time step affects spike timing.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e001)

### [EXP-002 · Motion and range sensing](../EXP002/README.md)

**Offline.** Straight driving reached contact at 5.18 s.

Three simulated rays tracked distance as the robot approached a box. A scripted turn separated wheel motion from autonomous decisions.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e002)

### [EXP-003 · Distance as spike timing](../EXP003/README.md)

**Offline.** Latency coding gave the lowest mean distance error at every tested noise level.

A 20 ms counting window gave too few distinct rates. Timing the first spike preserved more distance detail under the tested conditions.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e003)

### [EXP-004 · Closed-loop steering](../EXP004/README.md)

**Offline.** The spiking controller avoided contact in 5/6 starts and the rule in 4/6.

Both failed at a 5 cm start. This motivated a separate close-range guard.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e004)

### [EXP-004B · Close-range recovery](../EXP004/RECOVERY.md)

**Offline.** Stop-and-pivot reduced contacts from 6 to 0 over 30 matched starts.

All guarded runs travelled at least 0.50 m. This measured avoidance over 12 seconds, without a destination.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e004B)

### [EXP-005 · Randomized starts](../EXP005/README.md)

**Offline.** The rule recorded 10 contacts in 120 cases. Each spiking variant recorded one.

Recovery activated nine times without changing contact outcomes. The rule lacked the same steering memory, so this comparison cannot isolate spike encoding.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e005)

### [EXP-006A · TurtleBot3 setup and sensing](../EXP006B/README.md)

**Gazebo.** A 0.20 m forward move reduced the front reading from about 0.85 to 0.65 m.

Checked scan, odometry and velocity topics in ROS 2 Jazzy. A later scene check moved the obstacle and rotated the robot to verify that the measured bearing changed.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e006A)

### [EXP-006B · Read-only steering preview](../EXP006B/README.md)

**Gazebo.** The simulated robot stayed still. All 20 scans suggested LEFT at about 0.65 m.

Both sides were clear. The repeated direction tests the tie rule and sensor connection, without testing motion.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e006B)

### [EXP-006C · Single-box pass](../EXP006C/README.md)

**Gazebo.** Trial 3 reached FINISH in 20.4 s of simulation time. Final velocity was zero.

The network chose LEFT and odometry guided the pass. Earlier attempts exposed scene and sensor issues. One finish establishes feasibility.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e006C)

### [EXP-006D · Far-range decision errors](../EXP006D/README.md)

**Offline + Gazebo.** Raw ranges finished 101/120 cases. Fixed ticks and the SNN each finished 80/120.

On the far-left Gazebo scene, all 20 fixed decisions disagreed with raw ranges. At the nearer position all agreed. The loss appeared before the motor neurons.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e006D)

### [EXP-006E · Adaptive latency scale](../EXP006E/README.md)

**Offline.** Four alternative encoders restored 101/120 finishes versus 80/120 with the fixed code.

On the logged far-left scans, all four variants matched the raw decision 20/20 times. This was a replay of stationary scans.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e006E)

### [EXP-006F · Angular coverage](../EXP006F/README.md)

**Offline.** Seven and nine sectors finished 120/120 in each of two sets. Five finished 113/120 on the new set.

Seven was the smallest tested configuration with full completion on both sets. Additional sectors increase event counts.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e006F)

### [EXP-006G · Stationary angular sweep](../EXP006G/README.md)

**Gazebo.** Seven sectors selected away from the obstacle on 120/120 scans versus 80/120 for three.

Six angles each supplied 20 stationary scans. The three-sector rule tied on 80 scans, so a default turn could look correct on one side.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e006G)

### [EXP-006H · Mirrored two-box drives](../EXP006H/README.md)

**Gazebo.** Seven sectors finished 6/6 drives. Three finished 4/6 and stopped early at +30° and +60°.

The comparison used ±30°, ±45° and ±60°. Count only completed attempts with usable samples. A scene setup timeout supplied no drive data.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e006H)

### [EXP-007 · Selective sensory activation](../EXP007/README.md)

**Offline.** Selective activation matched all 120 seven-sector command sequences with 26.28% fewer encoded inputs.

The count fell from 78,120 to 57,592. Processing the raw scan still has a cost. No electrical power was measured.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e007)

### [EXP-008 · Multi-obstacle robustness](../EXP008/README.md)

**Offline.** The path gate finished 114/180 test cases versus 108/180 for selective activation.

The six additional finishes came from one mirrored geometry at three noise levels. Event savings from the earlier benchmark did not transfer.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e008)

### [EXP-009 · Dynamic heading selection](../EXP009/README.md)

**Offline.** Dynamic steering finished 163/180 versus 137/180 for the path gate on this test set.

The planner can reverse once early and adjust heading during the pass. Five corridor cases regressed, motivating a separate replay.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e009)

### [EXP-010A · Generalization and stop audit](../EXP010A/README.md)

**Offline.** Dynamic and same-side steering both finished 185/192. The path gate finished 168/192.

Both newer policies finished 142/144 novel cases. This set shows no extra completion benefit from permitting a reversal.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e010A)

### [EXP-010B · Far-flank stationary preview](../EXP010B/README.md)

**Gazebo.** Adaptive and raw steering each chose away on 40/40 scans. Fixed SNN steering did so on 20/40.

The fixed code tied on all 40 scans and defaulted left. The two-scan preview chose away on 20/20 pairs from two scenes.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e010B)

### [EXP-010C · Dynamic mirrored drives](../EXP010C/README.md)

**Gazebo.** Both drives finished. Estimated minimum gaps were 21.04 cm and 20.93 cm.

The right obstacle produced a left turn with 351 inputs and 6 motor spikes. The left obstacle produced a right turn with 355 inputs and 7 motor spikes. Neither run reversed.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e010C)

### [EXP-011 · Matched controller comparison](../EXP011/README.md)

**Offline.** Raw and hybrid steering finished the same 112/120 cases. Commands matched exactly in 53 pairs.

All eight incomplete pairs were corridors with 3 cm noise. Of 16 stops, 15 crossed the raw 20 cm threshold. Clean scans at those poses exceeded 25 cm. The other stop was heading-related.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e011)

### [EXP-012 · Temporal steering in narrow corridors](../EXP012/README.md)

**Offline.** Spiking correction finished 54/84 fresh cases versus 53/84 for the baseline. Both finished 32/40 replays.

The one gain came at 1 cm noise. At 3 and 4 cm the two policies tied. Median steering reduced proximity stops but increased blocked runs. Keep the baseline while testing the cause.

[Open in the lab](https://spike-motion-lab-pg.exuberantstingray64.chatgpt.site/review.html#e012)

## Next controlled test

Replay the incomplete corridor runs, separating proximity stops from blocked headings. Measure the duration and angular spread of low readings while leaving the existing unfiltered stop check in place. Compare matched controllers on new noise draws and include unsuccessful trials in the report.
