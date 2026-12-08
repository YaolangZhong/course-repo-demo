"""Stationary-distribution plug-ins; see notes/algorithms/stationary_equilibrium.md
(distribution iteration) and notes/algorithms/simulation.md (Monte Carlo panel).

Each method takes a household saving policy at fixed prices and returns capital supply
K^s = int k d mu(k, z) together with its own diagnostics.
"""
import numpy as np

from .approximation import LinearInterpolation


def lottery(grid, saving):
    """Two-neighbor weights: saving x in [k_l, k_{l+1}] puts 1-lambda on l and lambda on l+1."""
    if np.any(saving < grid[0]) or np.any(saving > grid[-1]):
        raise ValueError('Saving outside the grid: enlarge the grid')
    l = np.clip(np.searchsorted(grid, saving, side='right') - 1, 0, len(grid) - 2)
    return l, (saving - grid[l]) / (grid[l + 1] - grid[l])


def push_forward(d, l, lam, P):
    """d_{t+1} = d_t P^sigma without forming the (NJ x NJ) matrix: mass moves to two nodes."""
    N, J = d.shape
    new = np.zeros_like(d)
    for j in range(J):
        for j_next in range(J):
            mass = d[:, j] * P[j, j_next]
            new[:, j_next] += np.bincount(l[:, j], mass * (1 - lam[:, j]), minlength=N)
            new[:, j_next] += np.bincount(l[:, j] + 1, mass * lam[:, j], minlength=N)
    return new


class DistributionIteration:
    """Push a grid probability vector forward until it stops changing (no random numbers)."""

    name = 'iteration'

    def __init__(self, dist_tol=1e-12, dist_max_iter=50000):
        self.dist_tol, self.dist_max_iter = dist_tol, dist_max_iter

    def capital_supply(self, model, policy, approximation=None, initial=None):
        grid, P = model.grid, model.chain.P
        l, lam = lottery(grid, policy)
        d = np.full(policy.shape, 1 / policy.size) if initial is None else initial.copy()
        for m in range(1, self.dist_max_iter + 1):
            new = push_forward(d, l, lam, P)
            if np.max(np.abs(new - d)) < self.dist_tol:
                d = new
                residual = float(np.max(np.abs(push_forward(d, l, lam, P) - d)))
                return dict(K_supply=float(np.sum(grid[:, None] * d)), distribution=d,
                            mean_saving=float(np.sum(policy * d)), iterations=m,
                            stationarity_residual=residual, mass=float(d.sum()),
                            min_mass=float(d.min()))
            d = new
        raise RuntimeError('Distribution iteration reached dist_max_iter')


class PanelSimulation:
    """Monte Carlo panel: simulate independent households, average after burn-in.

    The uniforms that drive productivity are drawn once from `seed` (common random
    numbers), so the same draws are reused at every trial price in the outer loop.
    """

    name = 'panel'

    def __init__(self, households=10000, periods=1500, burn_in=500, seed=12345):
        if not 0 < burn_in < periods:
            raise ValueError('Require 0 < burn_in < periods')
        self.households, self.periods, self.burn_in, self.seed = households, periods, burn_in, seed

    def simulate(self, model, policy, approximation=None):
        """Return the panel of assets and productivity indices, shape (periods + 1, households)."""
        chain, grid = model.chain, model.grid
        f_hat = (approximation or LinearInterpolation()).fit(grid, policy)
        rng = np.random.default_rng(self.seed)                 # common random numbers
        uniforms = rng.random((self.periods + 1, self.households))
        cumulative = np.cumsum(chain.P, axis=1)
        z = np.searchsorted(np.cumsum(chain.stationary), uniforms[0])  # z_0 ~ pi
        z = np.minimum(z, len(chain.z) - 1)
        k = np.zeros(self.households)                          # start at the borrowing limit
        assets, shocks = [k], [z]
        rows = np.arange(self.households)
        for t in range(1, self.periods + 1):
            k = f_hat(k)[rows, z]                              # decide with today's (k, z) ...
            z = np.minimum((uniforms[t][:, None] > cumulative[z]).sum(axis=1), len(chain.z) - 1)
            assets.append(k)                                   # ... then draw tomorrow's z
            shocks.append(z)
        return np.array(assets), np.array(shocks)

    def capital_supply(self, model, policy, approximation=None, initial=None):
        assets, shocks = self.simulate(model, policy, approximation)
        kept = assets[self.burn_in + 1:]                       # discard the burn-in periods
        cross_section = kept.mean(axis=1)
        return dict(K_supply=float(cross_section.mean()),
                    cross_section_std=float(cross_section.std()),
                    sampling_std_error=float(kept[-1].std() / np.sqrt(self.households)),
                    max_assets=float(assets.max()), final_assets=assets[-1],
                    final_shocks=shocks[-1])


DISTRIBUTIONS = {'iteration': DistributionIteration, 'panel': PanelSimulation}
