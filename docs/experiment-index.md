# Experiment atlas

Quick access to 39 directories and the embedded recovery study. [Follow the four-week teaching sequence](workplan.md) or jump directly to a protocol.

[001](../EXP001/README.md) · [002](../EXP002/README.md) · [003](../EXP003/README.md) · [004](../EXP004/README.md) · [004B](../EXP004/RECOVERY.md) · [005](../EXP005/README.md) · [006B](../EXP006B/README.md) · [006C](../EXP006C/README.md)

[006D](../EXP006D/README.md) · [006E](../EXP006E/README.md) · [006F](../EXP006F/README.md) · [006G](../EXP006G/README.md) · [006H](../EXP006H/README.md) · [007](../EXP007/README.md) · [008](../EXP008/README.md) · [009](../EXP009/README.md)

[010A](../EXP010A/README.md) · [010B](../EXP010B/README.md) · [010C](../EXP010C/README.md) · [011](../EXP011/README.md) · [012](../EXP012/README.md) · [013](../EXP013/README.md) · [014](../EXP014/README.md) · [015](../EXP015/README.md)

[016](../EXP016/README.md) · [017](../EXP017/README.md) · [018](../EXP018/README.md) · [019](../EXP019/README.md) · [020](../EXP020/README.md) · [021](../EXP021/README.md) · [022](../EXP022/README.md) · [023](../EXP023/README.md)

[024](../EXP024/README.md) · [025](../EXP025/README.md) · [025B](../EXP025B/README.md) · [026](../EXP026/README.md) · [027](../EXP027/README.md) · [028](../EXP028/README.md) · [029](../EXP029/README.md) · [030](../EXP030/README.md)

Questions are retrospective hypotheses. Each protocol supplies its setup, variants, metrics and scenario. Commands below run offline tests from the root. Live runs need the protocol-specific setup. E numbers unavailable throughout.

## I · Foundations

### EXP-001 · Does current raise firing rate? Compare Euler and analytic intervals.

36.10 versus 36.07 Hz at 2 nA. Constant current is a calibration task.

[001](../EXP001/README.md) · [baseline.csv](../EXP001/results/baseline.csv) · [sensitivity.csv](../EXP001/results/sensitivity.csv) · [timestep.csv](../EXP001/results/timestep.csv) · [run_experiment.py](../EXP001/run_experiment.py) · [__init__.py](../EXP001/src/__init__.py) · [__init__.py](../EXP001/src/neurons/__init__.py) · [lif.py](../EXP001/src/neurons/lif.py) · [__init__.py](../EXP001/tests/__init__.py) · [test_lif.py](../EXP001/tests/test_lif.py) · [001-interval_rate_Hz.svg](../assets/figures/001-interval_rate_Hz.svg) · [001-theory_Hz.svg](../assets/figures/001-theory_Hz.svg)

`(cd EXP001 && python3 -m unittest discover -v)`

### EXP-002 · Can differential drive reproduce straight and turning paths?

Scripted movement verifies geometry. Steering still ignores the ranges.

[002](../EXP002/README.md) · [robot.py](../EXP002/robot.py) · [run.py](../EXP002/run.py) · [test_robot.py](../EXP002/test_robot.py)

`(cd EXP002 && python3 -m unittest discover -v)`

### EXP-003 · Which distance codes preserve differences in a short window?

10 and 65 cm give equal 20 ms counts but different event times. Compare decoding under noise.

[003](../EXP003/README.md) · [encoding.py](../EXP003/encoding.py) · [benchmark.csv](../EXP003/reference/benchmark.csv) · [examples.csv](../EXP003/reference/examples.csv) · [run.py](../EXP003/run.py) · [test_encoding.py](../EXP003/test_encoding.py) · [003-mae_cm.svg](../assets/figures/003-mae_cm.svg)

`(cd EXP003 && python3 -m unittest discover -v)`

## II · Steering

### EXP-004 · Can two LIF motors steer from three rays?

Five of six starts avoid contact for 12 s. Both feedback policies hit on the 5 cm start. Recovery is a separate override in recovery.py.

[004](../EXP004/README.md) · [controller.py](../EXP004/controller.py) · [recovery.py](../EXP004/recovery.py) · [recovery_reference.csv](../EXP004/recovery_reference.csv) · [reference.csv](../EXP004/reference.csv) · [run.py](../EXP004/run.py) · [test_controller.py](../EXP004/test_controller.py) · [trial.py](../EXP004/trial.py)

`(cd EXP004 && python3 -m unittest discover -v)`

### EXP-004B · Does a close-range pivot prevent contact?

[Recovery protocol](../EXP004/RECOVERY.md) · [Data](../EXP004/recovery_reference.csv). Compare paired starts with the override. Fewer contacts do not establish arrival. Run `(cd EXP004 && python3 recovery.py)`.

### EXP-005 · Does a recovery override improve the SNN on matched starts?

Each SNN has one contact in 120 runs versus ten for the rule. No extra contact benefit from recovery.

[005](../EXP005/README.md) · [chart.py](../EXP005/chart.py) · [summary.csv](../EXP005/reference/summary.csv) · [trials.csv](../EXP005/reference/trials.csv) · [run.py](../EXP005/run.py) · [test_benchmark.py](../EXP005/test_benchmark.py) · [005-contacts.svg](../assets/figures/005-contacts.svg)

`(cd EXP005 && python3 -m unittest discover -v)`

## III · Simulation

### EXP-006B · Do stationary scans produce consistent steering previews?

The supplied front-obstacle preview repeated LEFT. A preview cannot demonstrate travel.

[006B](../EXP006B/README.md) · [observe.py](../EXP006B/observe.py) · [test_observe.py](../EXP006B/test_observe.py)

`(cd EXP006B && python3 -m unittest discover -v)`

### EXP-006C · Can the robot pass a box in Gazebo?

One reported passage followed interrupted attempts. Timing and scene state matter.

[006C](../EXP006C/README.md) · [dodge.py](../EXP006C/dodge.py) · [trial3.csv](../EXP006C/reference/trial3.csv) · [test_dodge.py](../EXP006C/test_dodge.py) · [test_timing.py](../EXP006C/test_timing.py) · [timing.py](../EXP006C/timing.py)

`(cd EXP006C && python3 -m unittest discover -v)`

### EXP-006D · Where do encoded turns differ from raw turns?

80 versus 101 finishes in 120 offline trials. Tick decisions matched the SNN, implicating encoding.

[006D](../EXP006D/README.md) · [benchmark.py](../EXP006D/benchmark.py) · [probe.py](../EXP006D/probe.py) · [summary.csv](../EXP006D/reference/summary.csv) · [test_compare.py](../EXP006D/test_compare.py)

`(cd EXP006D && python3 -m unittest discover -v)`

### EXP-006E · Does changing the scale preserve distance ordering?

Four alternatives matched 101 raw finishes on the same cases. No independent validation.

[006E](../EXP006E/README.md) · [noise.csv](../EXP006E/reference/noise.csv) · [summary.csv](../EXP006E/reference/summary.csv) · [run.py](../EXP006E/run.py) · [test_encoding.py](../EXP006E/test_encoding.py)

`(cd EXP006E && python3 -m unittest discover -v)`

### EXP-006F · Does coverage change the first decision?

Seven sectors finished 120/120 on each offline set. Coverage costs more input events.

[006F](../EXP006F/README.md) · [coverage_study.py](../EXP006F/coverage_study.py) · [summary.csv](../EXP006F/reference/summary.csv) · [test_study.py](../EXP006F/test_study.py)

`(cd EXP006F && python3 -m unittest discover -v)`

### EXP-006G · Does the directional advantage persist on stationary scans?

Seven sectors chose away across six tested angles. Repeated scans share poses.

[006G](../EXP006G/README.md) · [sweep.py](../EXP006G/sweep.py) · [test_sweep.py](../EXP006G/test_sweep.py)

`(cd EXP006G && python3 -m unittest discover -v)`

### EXP-006H · Does each controller pass both mirrored layouts?

Reported seven-sector runs finished all six. Three sectors stopped at +30 and +60 degrees. One pass per condition.

[006H](../EXP006H/README.md) · [drive.py](../EXP006H/drive.py) · [test_drive.py](../EXP006H/test_drive.py)

`(cd EXP006H && python3 -m unittest discover -v)`

## IV · Comparison

### EXP-007 · Can selective sectors mimic fixed seven?

The selective mode matched commands on 120 layouts with 26.278% fewer inputs. Test harder worlds.

[007](../EXP007/README.md) · [summary.csv](../EXP007/reference/summary.csv) · [study.py](../EXP007/study.py) · [test_study007.py](../EXP007/test_study007.py) · [007-inputs.svg](../assets/figures/007-inputs.svg)

`(cd EXP007 && python3 -m unittest discover -v)`

### EXP-008 · Does that reduction transfer?

On the test split selective used 4.08% more inputs. More sectors alone did not solve narrow passages.

[008](../EXP008/README.md) · [summary.csv](../EXP008/reference/summary.csv) · [robustness.py](../EXP008/robustness.py) · [test_robustness.py](../EXP008/test_robustness.py) · [verify.py](../EXP008/verify.py)

`(cd EXP008 && python3 -m unittest discover -v)`

### EXP-009 · Does one bounded reversal help?

Dynamic finished 163/180 versus 139 for same-side steering on the test split. Check transfer.

[009](../EXP009/README.md) · [benchmark009.py](../EXP009/benchmark009.py) · [navigation.py](../EXP009/navigation.py) · [summary.csv](../EXP009/reference/summary.csv) · [test_dynamic.py](../EXP009/test_dynamic.py) · [verify.py](../EXP009/verify.py)

`(cd EXP009 && python3 -m unittest discover -v)`

### EXP-010A · Do heading changes help on new layouts?

Both dynamic and same-side finished 185/192. No added advantage on this set.

[010A](../EXP010A/README.md) · [diagnose.py](../EXP010A/diagnose.py) · [generalize.py](../EXP010A/generalize.py) · [audit.csv](../EXP010A/reference/audit.csv) · [stops.csv](../EXP010A/reference/stops.csv) · [summary.csv](../EXP010A/reference/summary.csv) · [test_generalize.py](../EXP010A/test_generalize.py) · [verify.py](../EXP010A/verify.py)

`(cd EXP010A && python3 -m unittest discover -v)`

### EXP-010B · Does the first decision respect mirrored far targets?

Fixed ticks tied in both reported poses. Adaptive decisions selected away on each side.

[010B](../EXP010B/README.md) · [stationary.py](../EXP010B/stationary.py) · [test_stationary.py](../EXP010B/test_stationary.py)

`(cd EXP010B && python3 -m unittest discover -v)`

### EXP-010C · Can the robot execute the selected pass?

Two reported mirrored finishes with no flips. Too few for general success estimates.

[010C](../EXP010C/README.md) · [live.py](../EXP010C/live.py) · [test_live.py](../EXP010C/test_live.py)

`(cd EXP010C && python3 -m unittest discover -v)`

### EXP-011 · What changes when only the spiking decisions change?

Both finished the same 112/120. Their commands differed in 67 pairs. Audit the corridor stops.

[011](../EXP011/README.md) · [paired.py](../EXP011/paired.py) · [stops.csv](../EXP011/reference/stops.csv) · [summary.csv](../EXP011/reference/summary.csv) · [trials.csv](../EXP011/reference/trials.csv) · [test_paired.py](../EXP011/test_paired.py) · [verify011.py](../EXP011/verify011.py) · [011-finished.svg](../assets/figures/011-finished.svg)

`(cd EXP011 && python3 -m unittest discover -v)`

### EXP-012 · Can temporal correction recover difficult cases?

Spike correction gained one finish on 84 fresh cases. Inspect low readings.

[012](../EXP012/README.md) · [noise012.py](../EXP012/noise012.py) · [summary.csv](../EXP012/reference/summary.csv) · [trials.csv](../EXP012/reference/trials.csv) · [test_noise012.py](../EXP012/test_noise012.py) · [verify012.py](../EXP012/verify012.py)

`(cd EXP012 && python3 -m unittest discover -v)`

### EXP-013 · Do clean scans reproduce the close stops?

None of 33 frozen poses crossed cleanly. Conditioning on stops biases frequency estimates.

[013](../EXP013/README.md) · [audit013.py](../EXP013/audit013.py) · [audit.csv](../EXP013/reference/audit.csv) · [summary.csv](../EXP013/reference/summary.csv) · [test_audit013.py](../EXP013/test_audit013.py) · [verify013.py](../EXP013/verify013.py)

`(cd EXP013 && python3 -m unittest discover -v)`

### EXP-014 · Can real simulated targets produce isolated rays?

The reported 18 cm thin target gave 40 isolated readings. Adjacent support alone would lose it.

[014](../EXP014/README.md) · [stationary014.py](../EXP014/stationary014.py) · [test_stationary014.py](../EXP014/test_stationary014.py)

`(cd EXP014 && python3 -m unittest discover -v)`

### EXP-015 · Does temporal confirmation reduce false alarms?

LIF gave 138 versus 221 raw false episodes out of 480. Median delay rose 200 ms.

[015](../EXP015/README.md) · [detect015.py](../EXP015/detect015.py) · [summary.csv](../EXP015/reference/summary.csv) · [test_detect015.py](../EXP015/test_detect015.py)

`(cd EXP015 && python3 -m unittest discover -v)`

## V · Detection

### EXP-016 · Does the target stay on one beam?

Same-ray LIF detected 468/948 sampled encounters. Between-scan targets need separate accounting.

[016](../EXP016/README.md) · [motion016.py](../EXP016/motion016.py) · [overlap.csv](../EXP016/reference/overlap.csv) · [summary.csv](../EXP016/reference/summary.csv) · [test_motion016.py](../EXP016/test_motion016.py) · [verify016.py](../EXP016/verify016.py) · [016-detected.svg](../assets/figures/016-detected.svg) · [016-false_frames.svg](../assets/figures/016-false_frames.svg)

`(cd EXP016 && python3 -m unittest discover -v)`

### EXP-017 · Can spatial support recover brief encounters?

Spatial detection recovered 917/948 overall but missed 31 single-frame encounters.

[017](../EXP017/README.md) · [summary.csv](../EXP017/reference/summary.csv) · [spatial017.py](../EXP017/spatial017.py) · [test_spatial017.py](../EXP017/test_spatial017.py) · [verify017.py](../EXP017/verify017.py) · [017-detected.svg](../assets/figures/017-detected.svg) · [017-false_frames.svg](../assets/figures/017-false_frames.svg)

`(cd EXP017 && python3 -m unittest discover -v)`

### EXP-018 · How sensitive is detection to width?

Connected detection gained ten and lost one versus spatial pair, with 268 extra false frames.

[018](../EXP018/README.md) · [summary.csv](../EXP018/reference/summary.csv) · [test_thin018.py](../EXP018/test_thin018.py) · [thin018.py](../EXP018/thin018.py) · [verify018.py](../EXP018/verify018.py) · [018-detected.svg](../assets/figures/018-detected.svg) · [018-false_frames.svg](../assets/figures/018-false_frames.svg)

`(cd EXP018 && python3 -m unittest discover -v)`

### EXP-019 · Does pooling across angles support motion?

On 4 mm crossings motion LIF detected 215/324 versus 72 for connected. Clutter needs testing.

[019](../EXP019/README.md) · [motion019.py](../EXP019/motion019.py) · [summary.csv](../EXP019/reference/summary.csv) · [test_motion019.py](../EXP019/test_motion019.py) · [verify019.py](../EXP019/verify019.py) · [019-detected.svg](../assets/figures/019-detected.svg) · [019-false_frames.svg](../assets/figures/019-false_frames.svg)

`(cd EXP019 && python3 -m unittest discover -v)`

### EXP-020 · What happens under clutter and dropout?

Motion LIF missed four more sampled targets in aggregate than motion pair but flagged 470 fewer clear frames.

[020](../EXP020/README.md) · [summary.csv](../EXP020/reference/summary.csv) · [stress020.py](../EXP020/stress020.py) · [test_stress020.py](../EXP020/test_stress020.py) · [verify020.py](../EXP020/verify020.py) · [020-false.svg](../assets/figures/020-false.svg) · [020-hits.svg](../assets/figures/020-hits.svg)

`(cd EXP020 && python3 -m unittest discover -v)`

## VI · Adaptation

### EXP-021 · Can adaptive thresholds reduce alarms?

479 fewer false frames than fixed, with equal total hits. History can still delay response.

[021](../EXP021/README.md) · [adaptive021.py](../EXP021/adaptive021.py) · [summary.csv](../EXP021/reference/summary.csv) · [targets.csv](../EXP021/reference/targets.csv) · [test_adaptive021.py](../EXP021/test_adaptive021.py) · [verify021.py](../EXP021/verify021.py) · [021-false.svg](../assets/figures/021-false.svg) · [021-hits.svg](../assets/figures/021-hits.svg)

`(cd EXP021 && python3 -m unittest discover -v)`

### EXP-022 · What if a new target follows clutter?

Original adaptation lost 34 detections at zero gap versus fixed. Test release rules.

[022](../EXP022/README.md) · [history022.py](../EXP022/history022.py) · [summary.csv](../EXP022/reference/summary.csv) · [test_history022.py](../EXP022/test_history022.py) · [verify022.py](../EXP022/verify022.py) · [022-lost.svg](../assets/figures/022-lost.svg)

`(cd EXP022 && python3 -m unittest discover -v)`

### EXP-023 · Does faster release recover them?

33 regained at zero gap. Ten detections later than fixed. Development replay only.

[023](../EXP023/README.md) · [summary.csv](../EXP023/reference/summary.csv) · [repair023.py](../EXP023/repair023.py) · [test_repair023.py](../EXP023/test_repair023.py) · [verify023.py](../EXP023/verify023.py) · [023-lost_fixed.svg](../assets/figures/023-lost_fixed.svg)

`(cd EXP023 && python3 -m unittest discover -v)`

### EXP-024 · Are stationary observations consistent with the synthetic check?

Live clear window had zero reported alarms. Narrow replay alarms on 20/40 frames illustrate intermittent firing.

[024](../EXP024/README.md) · [probe024.py](../EXP024/probe024.py) · [summary.csv](../EXP024/reference/summary.csv) · [test_probe024.py](../EXP024/test_probe024.py) · [024-false.svg](../assets/figures/024-false.svg) · [024-hits.svg](../assets/figures/024-hits.svg)

`(cd EXP024 && python3 -m unittest discover -v)`

### EXP-025 · When does a crossing panel first trigger detectors?

Reported 200 ms lag versus raw. The robot was stationary.

[025](../EXP025/README.md) · [crossing025.py](../EXP025/crossing025.py) · [test_crossing025.py](../EXP025/test_crossing025.py)

`(cd EXP025 && python3 -m unittest discover -v)`

### EXP-025B · Can the robot brake, wait and depart?

Two timing aborts and a finish. Recorded replay reported. No panel collision geometry.

[025B](../EXP025B/README.md) · [stream025.py](../EXP025B/stream025.py) · [test_yield025.py](../EXP025B/test_yield025.py) · [yield025.py](../EXP025B/yield025.py)

`(cd EXP025B && python3 -m unittest discover -v)`

## VII · Efficiency

### EXP-026 · How expensive are detector calls?

Pair ran faster than approach on the recorded laptop benchmark. Host timing is not electrical power.

[026](../EXP026/README.md) · [bench026.py](../EXP026/bench026.py) · [summary.csv](../EXP026/reference/summary.csv) · [test_bench026.py](../EXP026/test_bench026.py)

`(cd EXP026 && python3 -m unittest discover -v)`

### EXP-027 · Can the paired trajectories be reproduced?

240 trials checked against EXP-011. This is a reproduction, not another dataset.

[027](../EXP027/README.md) · [final027.py](../EXP027/final027.py) · [summary.csv](../EXP027/reference/summary.csv) · [test_final027.py](../EXP027/test_final027.py) · [027-identical.svg](../assets/figures/027-identical.svg)

`(cd EXP027 && python3 -m unittest discover -v)`

### EXP-028 · Can the encoder be silent when clear?

450 versus 2,250 scripted inputs. The schedule dictates the clear fraction.

[028](../EXP028/README.md) · [summary.csv](../EXP028/reference/summary.csv) · [test_wake028.py](../EXP028/test_wake028.py) · [wake028.py](../EXP028/wake028.py) · [028-gated_inputs.svg](../assets/figures/028-gated_inputs.svg)

`(cd EXP028 && python3 -m unittest discover -v)`

### EXP-029 · Does the gate preserve motion under feedback?

28,494 fewer inputs over 60 paired runs with identical wheel commands. One fixed room only.

[029](../EXP029/README.md) · [course029.py](../EXP029/course029.py) · [summary.csv](../EXP029/reference/summary.csv) · [test_course029.py](../EXP029/test_course029.py) · [029-finish.svg](../assets/figures/029-finish.svg) · [029-inputs.svg](../assets/figures/029-inputs.svg) · [029-motor.svg](../assets/figures/029-motor.svg) · [029-timeout.svg](../assets/figures/029-timeout.svg)

`(cd EXP029 && python3 -m unittest discover -v)`

## VIII · Continuous controller transfer

### EXP-030 · Can the original wheel decoder steer throughout the Gazebo pass?

[Protocol](../EXP030/README.md) · [Adapter](../EXP030/continuous030.py) · [Replay audit](../EXP030/verify030.py) · [Tests](../EXP030/test_continuous030.py)

Compare mirrored two-box layouts with the same stateful neural controller. Log bounded commands and stops. Mocked tests cover the adapter. Live completion and physical contact remain unverified.

`(cd EXP030 && python3 -m unittest discover -v)`
