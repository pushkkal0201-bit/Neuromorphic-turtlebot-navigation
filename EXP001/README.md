# EXP-001 · When does a neuron begin firing?

This self-contained experiment tests a single leaky integrate-and-fire neuron under constant current. It uses no training data, GPU, robot, or randomness. The supplied results are reference runs. Record your own reproduction separately.

## Reproduce in Windows CMD

Extract EXP001 inside the repository so that EXP001 contains run_experiment.py. From the repository root with the project virtual environment active, run

```cmd
cd EXP001 && python -m unittest discover -s tests -v && python run_experiment.py && start results\overview.png
```

If imports fail, run `python -m pip install -r requirements.txt` inside EXP001. Reference environment used Python 3.12.16, NumPy 2.3.5 and Matplotlib 3.10.8. The script regenerates the four files in results. Copy that folder before changing parameters.

## Reading order

1. Read docs/theory.md and predict which inputs should produce spikes.
2. Open src/neurons/lif.py. Trace one update at 2 nA. Voltage starts at −65 mV and rises to −64.9 mV after 0.1 ms.
3. Inspect tests/test_lif.py. The timing test uses an independent expression for the 2 nA crossing.
4. Run run_experiment.py and compare your table to docs/findings.md.
5. Complete docs/logbook.md in your own words. Keep experimental settings with each plot.

The figure displays the original six baseline currents. For custom sweeps, use the CSV files and update plot labels if changing baseline settings.
