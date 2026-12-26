"""Offline range gate for the EXP004 wheel controller."""
import csv
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'EXP004'))
from controller import Controller, CRUISE, WINDOW, latency

WAKE = 1.20
SLEEP = 1.35


class Brain:
    def __init__(self, gated):
        self.net = Controller()
        self.gated = gated
        self.awake = not gated

    def step(self, z):
        if len(z)!=3 or any(not math.isfinite(x) or x<0 for x in z):
            raise ValueError('Expected three finite nonnegative ranges')
        d = min(z)
        self.awake = not self.gated or d <= WAKE or (self.awake and d < SLEEP)
        if self.awake:
            wheels, tokens, outputs = self.net.step(z)
            return wheels, len(tokens), sum(map(len,outputs))
        # Even the wake boundary is beyond the front release tick (91).
        # Suppress encoding while retaining leak and the five-frame brake history.
        self.net.turn = None
        wheels = []
        for motor, hist in zip(self.net.motors, self.net.history):
            motor.step([])
            hist.append(0)
            wheels.append(CRUISE-.43*min(1.,sum(hist)/WINDOW))
        return tuple(wheels), 0, 0


def study():
    for scenario,z in [('front',(2.,.55,2.)),('left',(.37,2.,2.)),('right',(2.,2.,.37))]:
        base, gate = Brain(False), Brain(True)
        for phase,n,scan in [('open',100,(2.,)*3),('near',50,z),('clear',100,(2.,)*3)]:
            inputs = saved = motor = 0
            for _ in range(n):
                a,b = base.step(scan),gate.step(scan)
                if a[0]!=b[0] or a[2]!=b[2]:
                    raise ValueError('Motor mismatch')
                inputs += a[1]
                saved += a[1]-b[1]
                motor += b[2]
            yield [scenario,phase,n,inputs,inputs-saved,motor]


def save(folder,rows):
    (folder/'results').mkdir(exist_ok=True)
    file = folder/'results/summary.csv'
    with file.open('w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(rows)
    if file.read_text()!=(folder/'reference/summary.csv').read_text():
        raise ValueError('Summary differs from reference')
    print(file.read_text())


if __name__=='__main__':
    save(HERE,[['scenario','phase','frames','baseline_inputs','gated_inputs','motor_each'],*study()])
