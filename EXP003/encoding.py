"""Frame-based range encoders. Distances in metres and times in ms."""
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from EXP001.src.neurons.lif import LIF
from EXP002.robot import RADIUS, DT

FRAME = round(DT * 1000)
SPAN = 2.0
BINS = 8
GRID = np.linspace(0, SPAN, 2001)  # millimetre calibration grid
NEURON = LIF()
NAMES = ('Rate 20', 'Rate 100', 'Latency', 'Population')


def current(gap):
    return 5.0 - (5.0 - NEURON.critical_current) * gap / SPAN


def train(gap):
    """One reset at time zero. The first 20 ms are a prefix of the 100 ms trial."""
    return NEURON.simulate(current(gap), duration=100, dt=.1,
                           method='exponential')[2]


def codebook():
    """Each token is observable using only the indicated code."""
    trains = [train(d) for d in GRID]
    codes = {
        'Rate 20': np.array([np.count_nonzero(s <= FRAME) for s in trains]),
        'Rate 100': np.array([len(s) for s in trains]),
        'Latency': np.rint(10 + 180 * GRID / SPAN).astype(int),
        'Population': np.minimum((GRID * BINS / SPAN).astype(int), BINS-1),
    }
    return {name: Encoder(name, token) for name, token in codes.items()}


class Encoder:
    def __init__(self, name, tokens):
        self.name = name
        self.tokens = tokens
        # Estimate the mean calibration distance associated with each token.
        self.levels, inverse = np.unique(tokens, return_inverse=True)
        self.means = np.bincount(inverse, weights=GRID) / np.bincount(inverse)
        self.decoded = self.means[inverse]

    def read(self, gap):
        gap = np.asarray(gap, dtype=float)
        if not np.isfinite(gap).all():
            raise ValueError('Range must be finite')
        index = np.rint(np.clip(gap, 0, SPAN)*1000).astype(int)
        token = self.tokens[index]
        spikes = token if self.name.startswith('Rate') else np.ones_like(token)
        return token, self.decoded[index], spikes
