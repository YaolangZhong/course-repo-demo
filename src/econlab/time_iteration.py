"""Time iteration on Euler equations; see notes/algorithms/time_iteration.md.

The core `iterate` knows nothing about a particular model: it receives the Euler gap
D(x; f_hat) for candidate saving x at every grid state, where f_hat approximates the
old policy, and bisects all states at once. Models supply the gap and the bounds.
"""
from time import perf_counter

import numpy as np

from .approximation import LinearInterpolation

ETA = 1e-10  # keeps current consumption strictly positive at the upper bracket end


def bisect(gap, lo, hi, tol=1e-10, max_iter=100):
    """Vectorized bisection for an increasing gap with gap(lo) <= 0 <= gap(hi)."""
    lo, hi = lo.copy(), hi.copy()
    for steps in range(1, max_iter + 1):
        mid = (lo + hi) / 2
        positive = gap(mid) >= 0          # positive gap: the root lies below mid
        hi, lo = np.where(positive, mid, hi), np.where(positive, lo, mid)
        if np.max(hi - lo) < tol:
            return (lo + hi) / 2, steps
    raise RuntimeError('Bisection reached root_max_iter without a small bracket')


def iterate(grid, initial, gap, lower, upper, approximation=None, borrowing_limit=False,
            policy_tol=1e-8, max_iter=3000, root_tol=1e-10, root_max_iter=100):
    """Return sigma with sigma = H sigma, where H solves gap(x; f_hat) = 0 at every state.

    gap(x, f_hat) -> Euler gap at every grid state for candidate saving x (same shape).
    lower, upper: arrays bounding saving. With borrowing_limit, states where the gap is
    nonnegative at `lower` save exactly `lower` (complementarity); otherwise a positive
    gap at `lower` is an unbracketed root and an error.
    """
    approximation = approximation or LinearInterpolation()
    sigma, started, root_steps = np.asarray(initial, float), perf_counter(), 0
    if np.any(upper <= lower):
        raise ValueError('Empty saving interval: enlarge the grid or revise the policy')
    for n in range(1, max_iter + 1):
        f_hat = approximation.fit(grid, sigma)  # old policy, used for every state
        gap_lower, gap_upper = gap(lower, f_hat), gap(upper, f_hat)
        if np.any(gap_upper < 0):
            raise ValueError('Euler gap negative at the upper bound: enlarge the grid')
        at_limit = gap_lower >= 0
        if not borrowing_limit and np.any(gap_lower > 0):
            raise ValueError('Euler gap positive at the lower bound: unbracketed root')
        root, steps = bisect(lambda x: gap(x, f_hat), lower, upper, root_tol, root_max_iter)
        root_steps = max(root_steps, steps)
        new = np.where(at_limit, lower, root) if borrowing_limit else root
        change = float(np.max(np.abs(new - sigma)))
        sigma = new                              # simultaneous update of all states
        if change < policy_tol:
            return dict(policy=sigma, iterations=n, policy_change=change,
                        root_iterations=root_steps, seconds=perf_counter() - started,
                        converged=True)
    raise RuntimeError('Time iteration reached max_iter without convergence')


def check_points(grid):
    """Grid nodes and interval midpoints, where Euler errors are reported."""
    return np.sort(np.r_[grid, (grid[:-1] + grid[1:]) / 2])
