"""Household solution at fixed prices by time iteration on the Euler equation.

See notes/algorithms/time_iteration.md. Each step solves the Euler gap = 0 at every
state by bisection, given that the old policy is followed from tomorrow on.
"""
import numpy as np

from .aiyagari import cash_on_hand, euler_gap
from .bisection import bisect


def solve_household(model, r, w, initial=None, tol=1e-8, max_iter=3000):
    """Saving policy sigma(k_i, z_j), shape (N, J), at prices (r, w)."""
    cash = cash_on_hand(model, r, w)
    lower = np.zeros_like(cash)                          # borrowing limit k' >= 0
    upper = np.minimum(model['grid'][-1], cash - 1e-10)  # keep c > 0 and k' on the grid

    # Start from zero saving, or from a previous policy if it is feasible at these prices.
    if initial is None or np.any(cash - initial <= 0):
        policy = np.zeros_like(cash)
    else:
        policy = initial.copy()

    for iteration in range(max_iter):
        def gap(x):
            return euler_gap(x, policy, model, r, w)

        if np.any(gap(upper) < 0):
            raise ValueError('Households want to save beyond the grid: raise asset_upper')
        # Where the gap is already nonnegative at k' = 0, the borrowing limit binds.
        constrained = gap(lower) >= 0
        new_policy = np.where(constrained, 0.0, bisect(gap, lower, upper))

        if np.max(np.abs(new_policy - policy)) < tol:
            return new_policy
        policy = new_policy                              # update all states together
    raise RuntimeError('Time iteration did not converge')
