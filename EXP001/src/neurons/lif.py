"""Constant-current LIF. Units are mV, ms, MOhm, nA, Hz."""
from dataclasses import dataclass
from math import exp, log1p, isfinite
import numpy as np

@dataclass(frozen=True)
class LIF:
    rest: float = -65
    reset: float = -65
    threshold: float = -50
    resistance: float = 10
    tau: float = 20
    refractory: float = 0

    def __post_init__(self):
        if not all(map(isfinite, vars(self).values())) or min(self.tau,self.resistance)<=0 or self.refractory<0 or self.threshold<=max(self.rest,self.reset):
            raise ValueError("Invalid LIF parameters")

    @property
    def critical_current(self):
        return (self.threshold-self.rest)/self.resistance

    def interval(self, current):
        """Continuous interspike interval in ms, including the reset hold."""
        excess = self.rest + self.resistance*current - self.threshold
        if excess <= 0:
            return np.inf
        return self.refractory + self.tau*log1p((self.threshold-self.reset)/excess)

    def simulate(self, current, duration=1000, dt=0.1, method="euler"):
        """Start at reset. Check threshold at the end of each step."""
        if not all(map(isfinite, (current, duration, dt))) or not 0 < dt <= min(duration,self.tau):
            raise ValueError("Require finite inputs and 0 < dt <= min(duration,tau)")
        if method not in ("euler","exponential"):
            raise ValueError("Unknown integrator")
        n, hold = round(duration/dt), round(self.refractory/dt)
        if abs(n*dt-duration)>1e-8 or abs(hold*dt-self.refractory)>1e-8:
            raise ValueError("Duration and refractory period must be multiples of dt")
        target = self.rest + self.resistance*current
        gain = dt/self.tau if method=="euler" else 1-exp(-dt/self.tau)
        voltage = np.empty(n+1)
        voltage[0] = self.reset
        spikes = []
        blocked_until = 0
        for k in range(1,n+1):
            if k <= blocked_until:
                voltage[k] = self.reset
                continue
            v = voltage[k-1] + gain*(target-voltage[k-1])
            # A trajectory approaching threshold from below never crosses at equality.
            if target > self.threshold and v >= self.threshold:
                spikes.append(k*dt)
                blocked_until = k+hold
                v = self.reset
            voltage[k] = v
        return np.arange(n+1)*dt, voltage, np.array(spikes)
