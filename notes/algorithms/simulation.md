# Simulation and the stationary distribution

Implemented as the `panel` method in
[`distribution.py`](../../src/econlab/distribution.py); the deterministic alternative is
distribution iteration in [stationary equilibrium](stationary_equilibrium.md).

## 1. The state process

Under a saving policy $\sigma$, a household's state follows a Markov process with
transition kernel $P^\sigma$:

$$
k_{t+1}=\sigma(k_t,z_t),\qquad z_{t+1}\sim P_z(\cdot\mid z_t).
$$

To simulate is to draw a path: apply the policy, draw the next shock, repeat.
Simulation serves two purposes: long-run quantities such as capital supply
$K^s=\int k\,d\mu(k,z)$, and finding where in the state space households actually are.

## 2. Stationary distribution, ergodic set and ergodicity

- A stationary distribution is unchanged by one period: $\mu=\mu P^\sigma$.
- The ergodic set is where the process lives in the long run, the support of $\mu$.
- For an ergodic process, a long time average converges almost surely to the
  cross-sectional average, $\frac1T\sum_{t=1}^Tk_t\to\int k\,d\mu(k,z)$.

In the Aiyagari model with $\beta(1+r)<1$ and bounded income, assets stay in a bounded
range, which is usually far below the grid's upper end $k_{\max}$. Grid methods update
every node, but most nodes then serve almost no one.

## 3. Simulation order

Within each period follow the timing of the problem:

1. **Decide, then draw.** Compute $k_{t+1}=\sigma(k_t,z_t)$ with the current state only,
   then draw $z_{t+1}$ from row $z_t$ of $P_z$. A policy that sees $z_{t+1}$ has foresight
   the model does not allow.
2. **Burn-in.** Start all households at the borrowing limit with $z_0\sim\pi$ and discard
   the first periods to reduce dependence on the initial state.
3. **Time outside, households inside.** Advance all households together, one period at a
   time; this is required when households share a time-varying aggregate state.

Saving between grid nodes uses the policy's [function approximation](function_approximation.md).
Draw $z_{t+1}$ by the inverse-CDF rule: with a uniform $u$, choose the first $j'$ with
$\sum_{i\le j'}P_z(z_i\mid z_t)\ge u$.

## 4. Two routes to $\mu$

| | Monte Carlo panel | Distribution iteration |
| --- | --- | --- |
| Method | Follow $H$ independent households; average across them after burn-in | Push the grid probability vector forward, $d_{t+1}=d_tP^\sigma$ |
| Error | Sampling error of order $H^{-1/2}$; bias from a short burn-in | No sampling error; grid approximation error |
| Scales to | Many state variables | Low-dimensional grids |

The panel estimate of $K^s$ averages the cross-sectional mean over the periods after
burn-in. Report its standard error, approximated by the cross-sectional standard
deviation of assets divided by $\sqrt H$, and the largest simulated asset level.

**Common random numbers.** Inside the outer bisection on aggregate capital, draw the
uniforms once from a recorded seed and reuse them at every trial $K$. Fresh draws make
the excess supply $G(K)$ noisy and the bisection chases noise.

Defaults: $H=10{,}000$ households, $1{,}500$ periods, burn-in $500$, seed $12345$.

## 5. Checks

1. Every simulated asset level stays inside the grid (the approximation raises otherwise).
2. The simulated productivity frequencies approach $\pi$.
3. The panel $K^s$ agrees with distribution iteration at the same policy within a few
   standard errors.
4. Two different seeds give estimates that differ by about the reported standard error.
