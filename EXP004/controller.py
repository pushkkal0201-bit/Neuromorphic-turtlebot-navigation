"""Two event-driven motor neurons. The only observation is three centre ranges."""
from collections import deque
from math import exp, isfinite
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from EXP001.src.neurons.lif import LIF
from EXP002.robot import RADIUS
from EXP003.encoding import FRAME, SPAN, GRID

CRUISE = .30
MODEL = LIF(tau=60)
WINDOW = 5


def latency(distance):
    """EXP003 latency token, in tenths of a millisecond."""
    if not isfinite(distance) or distance < 0:
        raise ValueError('Expected a finite nonnegative range')
    mm = round(min(SPAN, max(0., distance - RADIUS))*1000)
    return round(10 + 180*float(GRID[mm])/SPAN)


class Motor:
    """LIF with instantaneous synaptic voltage jumps and exponential leak."""
    def __init__(self):
        self.v = MODEL.rest

    def step(self, events):
        last = 0
        spikes = []
        for tick, jump in sorted(events):
            self.decay((tick-last)/10)
            self.v += jump
            if self.v >= MODEL.threshold:
                self.v = MODEL.reset
                spikes.append(tick/10)
            last = tick
        self.decay(FRAME-last/10)
        return spikes

    def decay(self, ms):
        self.v = MODEL.rest + (self.v-MODEL.rest)*exp(-ms/MODEL.tau)


class Controller:
    def __init__(self):
        self.motors = [Motor(), Motor()]
        self.history = [deque(maxlen=WINDOW) for _ in self.motors]
        self.turn = None

    def step(self, ranges):
        left, front, right = map(latency, ranges)
        # Commit to one direction while the front beam is obstructed.
        # Earlier events indicate closer obstacles. Index 0 brakes the left wheel.
        if front <= 69 and self.turn is None:
            self.turn = 0 if left >= right else 1
        elif front >= 91:
            self.turn = None
        events = [[], []]
        for tick, brake in [(left,1),(right,0)]:
            if tick < 58:
                events[brake].append((tick, min(17., (58-tick)*.54)))
        if self.turn is not None:
            events[self.turn].append((front,16.))
        outputs = [motor.step(e) for motor,e in zip(self.motors,events)]
        speeds = []
        for history,spikes in zip(self.history,outputs):
            history.append(len(spikes))
            speeds.append(CRUISE-.43*min(1.,sum(history)/WINDOW))
        return tuple(speeds), (left,front,right), outputs
