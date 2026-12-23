# Derivation and numerical method

Assume a passive membrane with constant injected current. Time is in ms, voltage in mV, resistance in MΩ and current in nA. Multiplying MΩ by nA gives mV.

$$
\tau_m \frac{dV}{dt}=-(V-V_{rest})+RI.
$$

Collect constant terms into the equilibrium voltage $V_\infty=V_{rest}+RI$. Subtract this equilibrium and define $u=V-V_\infty$. Then $du/dt=-u/\tau_m$. Integrating gives $u(t)=u(0)e^{-t/\tau_m}$. Starting at reset gives

$$
V(t)=V_\infty+(V_{reset}-V_\infty)e^{-t/\tau_m}.
$$

With rest and reset at −65 mV, threshold at −50 mV, resistance 10 MΩ and time constant 20 ms, the boundary current is $(-50+65)/10=1.5$ nA. Below it the equilibrium is too low. At equality the voltage approaches threshold asymptotically and never fires in finite time.

For a higher current set $V(t)=V_{th}$ and solve for the charging time. The full interval includes a reset hold after each spike.

$$
T=t_{ref}+\tau_m\ln\frac{V_\infty-V_{reset}}{V_\infty-V_{th}},\qquad f=1000/T\;\mathrm{Hz}.
$$

The first spike requires only the charging time. At 2 nA, the equilibrium is −45 mV and the first crossing is $20\ln(4)=27.7259$ ms.

## Two numerical methods

Both use $V_{k+1}=V_k+g(V_\infty-V_k)$. Forward Euler approximates the slope over a short interval with $g=\Delta t/\tau_m$. Exponential integration solves the subthreshold equation exactly over each step with $g=1-e^{-\Delta t/\tau_m}$. Both detect events only at grid points and reset immediately. The recorded voltage at a spike is the reset value. The raster stores each event separately.

The exponential update can still detect a spike late. Euler can overshoot, partially cancelling that delay. A smaller step generally reduces the error bound, although individual errors need not decrease monotonically.
