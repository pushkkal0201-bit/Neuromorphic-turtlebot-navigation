# Inventory · 21fee112d4f858f1cd9aae4c25dff69f3c5f8e15

Scope covers the root guide, weekly report, experiment snapshot and private logbook cross-check. GitHub comparison from ab1e73d showed README changes only. EXP004B lives in EXP004. EXP027 reuses EXP011 data. No authoritative E001–E235 mapping located in these sources. No licence confirmed. Private PDFs and simulator recordings are excluded.

Python 3.12 offline discovery in separate working directories. Methods counted by syntax, passes from independent local unittest logs. Live ROS 2 Jazzy, Gazebo and TurtleBot3 operations excluded. Historical simulator runs are user reports. Repeated module names and sys.path insertions require process isolation.

|Folder|Methods|Passed before|Path edits|Inputs and outputs in snapshot|
|---|---:|---:|---|---|
| EXP001 | 8 | 8 |  | README.md, docs/findings.md, docs/logbook.md, docs/theory.md, requirements.txt, results/baseline.csv, results/sensitivity.csv, results/timestep.csv, run_experiment.py, src/__init__.py, src/neurons/__init__.py, src/neurons/lif.py, tests/__init__.py, tests/test_lif.py |
| EXP002 | 9 | 9 |  | README.md, robot.py, run.py, test_robot.py |
| EXP003 | 10 | 10 | encoding.py | .gitignore, README.md, encoding.py, reference/benchmark.csv, reference/examples.csv, reference/overview.png, requirements.txt, run.py, test_encoding.py |
| EXP004 | 12 | 12 | controller.py | .gitignore, README.md, RECOVERY.md, controller.py, recovery.py, recovery_reference.csv, reference.csv, replay.html.in, requirements.txt, run.py, test_controller.py, trial.py |
| EXP005 | 4 | 4 | run.py | .gitignore, README.md, chart.py, reference/summary.csv, reference/trials.csv, requirements.txt, run.py, test_benchmark.py |
| EXP006B | 7 | 7 | observe.py | .gitignore, README.md, observe.py, test_observe.py |
| EXP006C | 10 | 10 | dodge.py | .gitignore, README.md, TRIAL3.md, dodge.py, reference/trial3.csv, test_dodge.py, test_timing.py, timing.py |
| EXP006D | 8 | 8 | benchmark.py | .gitignore, README.md, benchmark.py, probe.py, reference/comparison.svg, reference/summary.csv, test_compare.py |
| EXP006E | 8 | 8 | run.py | .gitignore, README.md, reference/noise.csv, reference/summary.csv, run.py, test_encoding.py |
| EXP006F | 8 | 8 | coverage_study.py | .gitignore, README.md, coverage_study.py, reference/summary.csv, test_study.py |
| EXP006G | 8 | 8 | sweep.py | .gitignore, README.md, sweep.py, test_sweep.py |
| EXP006H | 9 | 9 | drive.py | .gitignore, README.md, drive.py, replay.html.in, test_drive.py |
| EXP007 | 9 | 9 | study.py | .gitignore, README.md, reference/summary.csv, study.py, test_study007.py |
| EXP008 | 8 | 8 | robustness.py | .gitignore, README.md, reference/summary.csv, robustness.py, test_robustness.py, verify.py |
| EXP009 | 10 | 10 | navigation.py | .gitignore, README.md, benchmark009.py, navigation.py, reference/summary.csv, results.log, test_dynamic.py, verify.py |
| EXP010A | 7 | 7 | generalize.py | .gitignore, README.md, diagnose.py, generalize.py, reference/audit.csv, reference/stops.csv, reference/summary.csv, test_generalize.py, verify.py |
| EXP010B | 8 | 8 | stationary.py | .gitignore, README.md, stationary.py, test_stationary.py |
| EXP010C | 9 | 9 | live.py | .gitignore, README.md, live.py, test_live.py |
| EXP011 | 8 | 8 | paired.py | .gitignore, README.md, paired.py, reference/stops.csv, reference/summary.csv, reference/trials.csv, test_paired.py, verify011.py |
| EXP012 | 9 | 9 | noise012.py | .gitignore, README.md, noise012.py, reference/summary.csv, reference/trials.csv, test_noise012.py, verify012.py |
| EXP013 | 8 | 8 | audit013.py | .gitignore, README.md, audit013.py, reference/audit.csv, reference/summary.csv, test_audit013.py, verify013.py |
| EXP014 | 10 | 10 | stationary014.py | .gitignore, README.md, stationary014.py, test_stationary014.py |
| EXP015 | 9 | 9 |  | .gitignore, README.md, detect015.py, reference/summary.csv, test_detect015.py |
| EXP016 | 10 | 10 | motion016.py | .gitignore, README.md, motion016.py, reference/overlap.csv, reference/summary.csv, test_motion016.py, verify016.py |
| EXP017 | 10 | 10 | spatial017.py | .gitignore, README.md, reference/summary.csv, spatial017.py, test_spatial017.py, verify017.py |
| EXP018 | 10 | 10 | thin018.py | .gitignore, README.md, reference/summary.csv, test_thin018.py, thin018.py, verify018.py |
| EXP019 | 10 | 10 | motion019.py | .gitignore, README.md, motion019.py, reference/summary.csv, test_motion019.py, verify019.py |
| EXP020 | 10 | 10 | stress020.py | .gitignore, README.md, reference/summary.csv, stress020.py, test_stress020.py, verify020.py |
| EXP021 | 10 | 10 | adaptive021.py | .gitignore, README.md, adaptive021.py, reference/summary.csv, reference/targets.csv, test_adaptive021.py, verify021.py |
| EXP022 | 11 | 11 | history022.py | .gitignore, README.md, history022.py, reference/summary.csv, test_history022.py, verify022.py |
| EXP023 | 10 | 10 | repair023.py | .gitignore, README.md, reference/summary.csv, repair023.py, test_repair023.py, verify023.py |
| EXP024 | 9 | 9 | probe024.py | .gitignore, README.md, probe024.py, reference/summary.csv, test_probe024.py |
| EXP025 | 11 | 11 | crossing025.py | .gitignore, README.md, crossing025.py, test_crossing025.py |
| EXP025B | 17 | 17 | stream025.py, yield025.py | .gitignore, README.md, stream025.py, test_yield025.py, yield025.py |
| EXP026 | 9 | 9 | bench026.py | .gitignore, README.md, bench026.py, reference/summary.csv, test_bench026.py |
| EXP027 | 9 | 9 | final027.py | .gitignore, README.md, dashboard.in, final027.py, reference/summary.csv, test_final027.py |
| EXP028 | 5 | 5 | wake028.py | .gitignore, README.md, reference/summary.csv, test_wake028.py, wake028.py |
| EXP029 | 6 | 6 | course029.py | .gitignore, README.md, course029.py, reference/summary.csv, test_course029.py |

Repeated names include __init__, run, test_encoding, verify.

No matching GitHub classic token, AWS access key or private key markers in scoped scan. No file above 1 MiB observed in that snapshot. Legacy EXP001 overview absent locally. External URL freshness, historical image contrast, full tree completeness and excluded binaries remain unverified. See final QA for link checks.
