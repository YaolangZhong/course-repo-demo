"""Aiyagari household primitives, firm prices and the household solver.

See notes/models/aiyagari.md and Section 2 of notes/algorithms/time_iteration.md.
The shock process is a plug-in: any `MarkovChain` from `shocks.py`.
"""
from dataclasses import dataclass

import numpy as np

from .approximation import LinearInterpolation
from .shocks import MarkovChain, given
from .time_iteration import ETA, check_points, iterate

BINARY_CHAIN = given((0.5, 1.5), ((0.9, 0.1), (0.1, 0.9)))


@dataclass(frozen=True)
class Aiyagari:
    chain: MarkovChain = BINARY_CHAIN
    A: float = 1.0
    alpha: float = 0.36
    beta: float = 0.96
    delta: float = 0.08
    asset_upper: float = 60.0
    nodes: int = 500

    @property
    def grid(self):
        """Quadratic grid k_i = k_max (i/(N-1))^2 on [0, k_max], dense near the borrowing limit."""
        return self.asset_upper * np.linspace(0, 1, self.nodes)**2

    @property
    def labor(self):
        """Effective labor L = sum_j pi_j z_j."""
        return float(self.chain.stationary @ self.chain.z)

    def prices(self, K):
        """Firm optimality: r(K) = alpha A (K/L)^(alpha-1) - delta, w(K) = (1-alpha) A (K/L)^alpha."""
        if K <= 0:
            raise ValueError('Aggregate capital must be positive')
        ratio = K / self.labor
        r = self.alpha * self.A * ratio**(self.alpha - 1) - self.delta
        w = (1 - self.alpha) * self.A * ratio**self.alpha
        if not self.beta * (1 + r) < 1:
            raise ValueError(f'beta (1 + r) >= 1 at K = {K}: raise the lower capital bracket')
        return r, w

    def cash(self, k, r, w):
        """Cash on hand (1 + r) k + w z_j for every current productivity: shape k.shape + (J,)."""
        return (1 + r) * np.asarray(k)[..., None] + w * self.chain.z

    def euler_gap(self, k, x, f_hat, r, w):
        """D(k, z, x) = 1/c(x) - beta (1+r) sum_j' P_z[j, j'] / c_+(x, z_j'); x has shape (n, J)."""
        c = self.cash(k, r, w) - x
        c_next = (1 + r) * x[..., None] + w * self.chain.z - f_hat(x)  # (n, J, J'): z_j' last
        if np.any(c <= 0) or np.any(c_next <= 0):
            raise ValueError('Nonpositive consumption in the Euler gap')
        expected = (self.chain.P[None, :, :] / c_next).sum(axis=-1)    # row j of P_z weights z_j'
        return 1 / c - self.beta * (1 + r) * expected


def solve_household(model, r, w, approximation=None, initial=None, **tolerances):
    """Time iteration at fixed prices from sigma_0 = 0 (or a checked warm start)."""
    grid = model.grid
    cash = model.cash(grid, r, w)
    sigma0 = np.zeros_like(cash) if initial is None else np.asarray(initial, float)
    if np.any(cash - sigma0 <= 0):
        raise ValueError('Initial saving policy is infeasible at these prices')
    lower, upper = np.zeros_like(cash), np.minimum(grid[-1], cash - ETA)
    result = iterate(grid, sigma0, lambda x, f_hat: model.euler_gap(grid, x, f_hat, r, w),
                     lower, upper, approximation, borrowing_limit=True, **tolerances)
    result.update(euler_errors(model, result['policy'], r, w, approximation),
                  consumption=cash - result['policy'], r=r, w=w)
    return result


def euler_error_array(model, policy, r, w, points, approximation=None, root_tol=1e-10):
    """Violation of optimality at points k for every z_j, shape (n, J), and the binding mask.

    e = c D with the returned policy on both sides. Interior states give |e|; where the
    borrowing limit binds, the complementarity error max(-e, 0) (a positive gap at the
    limit is optimal, a negative one is not).
    """
    f_hat = (approximation or LinearInterpolation()).fit(model.grid, policy)
    saving = f_hat(points)                    # (n, J): sigma(k, z_j) at every point
    consumption = model.cash(points, r, w) - saving
    e = consumption * model.euler_gap(points, saving, f_hat, r, w)
    binding = saving <= root_tol
    return np.where(binding, np.maximum(-e, 0), np.abs(e)), binding, consumption, saving


def euler_errors(model, policy, r, w, approximation=None, root_tol=1e-10):
    """Maximum Euler and complementarity errors on grid nodes and interval midpoints."""
    points = check_points(model.grid)
    error, binding, consumption, saving = euler_error_array(model, policy, r, w, points,
                                                           approximation, root_tol)
    return dict(max_euler_error=float(error[~binding].max()),
                max_complementarity_error=float(error[binding].max(initial=0.0)),
                min_consumption=float(consumption.min()), min_saving=float(saving.min()))


def ergodic_euler_error(model, policy, r, w, distribution, approximation=None, mass_tol=1e-10):
    """Maximum error at nodes and midpoints inside the ergodic set, column by column.

    For each z_j the ergodic range is [0, largest k_i with mass d_ij > mass_tol].
    """
    grid, points = model.grid, check_points(model.grid)
    error = euler_error_array(model, policy, r, w, points, approximation)[0]
    top = np.array([grid[np.nonzero(distribution[:, j] > mass_tol)[0].max()]
                    for j in range(distribution.shape[1])])
    return float(error[points[:, None] <= top[None, :]].max())
