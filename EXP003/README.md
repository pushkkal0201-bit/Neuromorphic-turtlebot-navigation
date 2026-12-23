# EXP-003 · Distance-to-spike encoding

**Can the robot distinguish 10 cm from 65 cm in one sensor frame?** The LIF neuron emitted two spikes at both distances in 20 ms. Their times differed. At 10 cm it fired at 7.5 and 15.0 ms. At 65 cm it fired at 9.9 and 19.8 ms. Counting alone loses that difference.

![Spike raster, decoded distances, noise sensitivity and replay of the straight approach](reference/overview.png)

## Reproduce the benchmark

Keep EXP001, EXP002 and EXP003 together. From the repository root in Windows Command Prompt, using the existing virtual environment, run

```cmd
cd EXP003 && ..\.venv\Scripts\python.exe -m unittest discover -v && ..\.venv\Scripts\python.exe run.py && start "" results\overview.png
```

For a new environment, install the dependencies with `python -m pip install -r EXP003/requirements.txt` from the root first. With that environment active on Linux or macOS run `cd EXP003 && python -m unittest discover -v && python run.py`.

The runner writes four CSVs and one PNG under results. It regenerates both EXP002 trajectories directly from the simulator. It never modifies the earlier experiments. The [reference metrics](reference/benchmark.csv) and [example spike times](reference/examples.csv) are stored separately.

## Experiment design

Each ray reports a centre range. Subtract the 0.15 m body radius and clip to 0–2 m to get a gap along that beam. This value can differ from the closest obstacle anywhere around the robot. A far obstacle and a clear path beyond 2 m produce the same saturated input.

| Code | Information available to the decoder | Cost or assumption |
|---|---|---|
| Rate 20 | Number of LIF spikes in one 20 ms frame | Decoder waits for frame end |
| Rate 100 | Number of spikes with input held for 100 ms | Five times the observation window, used only for static tests |
| Latency | One spike at 1 + 9d ms for gap d in metres | Requires a shared frame start and 0.1 ms timing resolution |
| Population | One spike at 1 ms in one of eight 25 cm bins | Eight channels per beam, with channel 0 nearest |

Only the count codes use the [EXP001 LIF model](../EXP001/src/neurons/lif.py). Current falls linearly from 5 to 1.5 nA over the 2 m span. Each independent frame starts at reset. The exponential update checks for spikes every 0.1 ms. The other encoders directly schedule events. No timing jitter, packet loss, refractory hold or inter-frame memory is modelled.

For each code, build a lookup table on a 1 mm grid. Decode each token to the mean grid distance producing that token. Use 10,000 independent uniform test gaps with seed 20261223. Add the same Gaussian perturbations to every encoder at standard deviations of 0, 2, 5 and 10 cm before clipping and rounding. Compare the decoded gap with the original clean gap.

## Results

| Code | Distinct tokens | Mean error, clean (cm) | Mean error, 5 cm noise (cm) | Mean spikes per clean sample |
|---|---:|---:|---:|---:|
| Rate 20 | 3 | 17.35 | 17.68 | 1.10 |
| Rate 100 | 14 | 3.89 | 5.38 | 7.47 |
| Latency | 181 | 0.28 | 3.95 | 1.00 |
| Population | 8 | 6.21 | 7.07 | 1.00 |

Errors are mean absolute errors. Latency had the lowest error under these assumptions. The codes have different timing precision, observation budgets and channel counts. Spike count alone cannot establish energy savings.

### What happens at a decision threshold?

Use 0.65 m as a diagnostic cutoff because that was the front gap when the scripted pivot began in EXP002. A miss means the decoded value exceeded the cutoff among truly near readings. A false alarm means it fell at or below the cutoff among truly far readings.

With 5 cm noise, latency missed 3.73% of near readings and produced false alarms on 1.55% of far readings. Population coding missed 0.18% but produced 7.67% false alarms. A low reconstruction error alone cannot select a steering controller.

On the straight replay, the first front sample classified as near occurred at 2.68 s for population coding, 2.92 s for rate coding and 3.00 s for latency coding. The raw gap reached the cutoff at 3.00 s. These are **sample timestamps**. Add the decoding delay before interpreting them as command times. The three rays are replayed independently. The robot still follows the commands from EXP002.

## Read the outputs

- **examples.csv** lists channels and spike times for four gaps. A blank spike list means silence.
- **benchmark.csv** includes mean and 95th-percentile errors, mean event counts and conditional miss and false-alarm percentages.
- **straight.csv and turn.csv** include all three beams per frame. Rate tokens are counts, latency tokens are tenths of a millisecond and population tokens are channel indices. Distances are in metres.
- **overview.png** shows the count limitation, quantization steps, response to noise and a front-beam replay.

## Next question

Add timing jitter to the latency code and measure when its accuracy advantage disappears. Then compare the encoders in closed-loop steering trials. No collision reduction or hardware efficiency claim follows from this offline experiment.

AI-assisted implementation and reference run. Record local test outcomes separately.
