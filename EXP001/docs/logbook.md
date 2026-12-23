# EXP-001 · Independent run

- Date, Python version and code revision
- Prediction for 1.5 nA and why
- Local test result and observed first spike at 2 nA
- Measured count and interval rate at 3 nA
- Explanation for any disagreement with the reference
- Plot location and settings
- One uncertainty to discuss with Ashutosh

## Independent follow-up

Predict whether the first spike and total count will change if the refractory hold increases from 0 to 4 ms at 3 nA. Run from EXP001 in CMD.

```cmd
python -c "from run_experiment import measure, LIF; print(measure(LIF(refractory=4),3))"
```

Record your actual result. Which would you measure to assess rapid response to a new obstacle?
