"""Time iteration on the Euler equation, with a borrowing limit.

See notes/algorithms/time_iteration.md. The algorithm only needs the Euler gap
gap(x, policy) and bounds for saving; the model supplies both.
"""
import numpy as np


def bisect(f, lo, hi, tol=1e-10):
    """Bisection at all states at once for an increasing f with f(lo) <= 0 <= f(hi)."""
    lo, hi = lo.copy(), hi.copy()
    while np.max(hi - lo) > tol:
        mid = (lo + hi) / 2
        root_below = f(mid) >= 0                         # the root lies below mid
        hi = np.where(root_below, mid, hi)
        lo = np.where(root_below, lo, mid)
    return (lo + hi) / 2


def iterate(gap, lower, upper, initial, tol=1e-8, max_iter=3000):
    """Policy sigma with sigma = H(sigma): each new saving solves the Euler gap = 0,
    given that the old policy is followed from tomorrow on."""
    policy = initial.copy()
    for iteration in range(max_iter):
        def gap_today(x):
            return gap(x, policy)

        if np.any(gap_today(upper) < 0):
            raise ValueError('Households want to save beyond the grid: raise asset_upper')
        # Where the gap is already nonnegative at the lower bound, the borrowing limit binds.
        constrained = gap_today(lower) >= 0
        new_policy = np.where(constrained, lower, bisect(gap_today, lower, upper))

        if np.max(np.abs(new_policy - policy)) < tol:
            return new_policy
        policy = new_policy                              # update all states together
    raise RuntimeError('Time iteration did not converge')
