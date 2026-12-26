"""Streaming EXP023 approach and EXP019 pair, for the 5 Hz EXP025B trial."""
from pathlib import Path
import sys
import time
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent/"EXP025"))
import crossing025 as c

r = c.r


class Stream:
    def __init__(self):
        self.voltage = np.zeros(360)
        self.fast = np.zeros(360)
        self.previous = np.full(360, np.inf)
        self.k = 0

    def step(self, z):
        # The caller validates scan geometry, timing and ranges.
        hit = z < r.io.LIMIT
        last = self.previous < r.io.LIMIT
        count = r.neighbours(hit[None,:])[0]
        falling = hit & np.isfinite(self.previous) & (z+.002 <= self.previous)
        release = (r.neighbours(falling[None,:])[0] >= 3) | (hit & last)
        level = r.a.threshold(self.fast, z)
        level[release] = r.io.THRESHOLD
        if self.k:
            adjacent = r.a.s.m.pool(self.voltage*last, 12)
            self.voltage = np.where(hit, np.maximum(self.voltage, adjacent), self.voltage)
            dt = self.k*.2 - (self.k-1)*.2
            self.voltage *= np.exp(-dt/r.io.TAU)
        self.voltage += hit*(1+.2*(count-1))
        spikes = hit & (self.voltage >= level)
        self.voltage[spikes] = 0
        band = (z >= r.io.LIMIT) & (z < .26)
        retain = np.exp(-.2/.4)
        self.fast = np.where(band, retain*self.fast+(1-retain), np.exp(-.2/.1)*self.fast)
        pair = hit & ((count >= 4) | r.a.s.m.pool(last,12))
        self.previous = z.copy()
        self.k += 1
        # The original trial primed both models but logged no first-frame events.
        if self.k == 1:
            return np.zeros(360,bool), np.zeros(360,bool)
        return spikes, pair


def replay(path):
    """Read-only local check of exact beam outputs and prefix processing cost."""
    with np.load(path, allow_pickle=False) as data:
        x = data["ranges"]
    if x.ndim != 2 or x.shape[1] != 360 or not 2 <= len(x) <= 130:
        raise ValueError("Expected 2 to 130 scans of 360 beams")
    grid = np.arange(len(x))*.2
    r.io.validate(x, grid)
    stream = Stream()
    old, new = [], []
    for i,z in enumerate(x):
        start = time.perf_counter_ns()
        actual = stream.step(z)
        new.append((time.perf_counter_ns()-start)/1e6)
        if not i:
            continue
        prefix, t = x[:i+1], grid[:i+1]
        start = time.perf_counter_ns()
        expected = (r.detect(prefix,t)["approach"][-1],r.a.detect(prefix,t,"motion_pair")[-1])
        old.append((time.perf_counter_ns()-start)/1e6)
        if not np.array_equal(actual,expected):
            raise ValueError(f"Detector mismatch at scan {i+1}")
    print(f"Verified {len(x)} scans including priming. Both detector outputs match.")
    for label, values in (("Original",old),("Streaming",new[1:])):
        print(f"{label} detector ms/scan | median {np.median(values):.3f} | max {max(values):.3f}")
    print("Offline detector timing only. No ROS connection or motion.")
