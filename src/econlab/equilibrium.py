"""Stationary equilibrium by bisection on aggregate capital; see Section 3 of
notes/algorithms/stationary_equilibrium.md. The same bisection serves every config.
"""
from time import perf_counter

import numpy as np

from .aiyagari import solve_household
from .distribution import DistributionIteration


def economy(model, K, approximation=None, distribution=None, initial=None, **tolerances):
    """Excess supply G(K) = K^s(K) - K, with the household and distribution at prices of K.

    `initial` is an optional warm-start policy; it is used only if feasible at these prices.
    """
    distribution = distribution or DistributionIteration()
    r, w = model.prices(K)
    if initial is not None and np.any(model.cash(model.grid, r, w) - initial <= 0):
        initial = None
    household = solve_household(model, r, w, approximation, initial, **tolerances)
    supply = distribution.capital_supply(model, household['policy'], approximation)
    return supply['K_supply'] - K, household, supply


def solve_equilibrium(model, bracket, approximation=None, distribution=None,
                      market_tol=2e-5, market_max_iter=60, warm_start=True, **tolerances):
    """Bisect G on a checked bracket until |G(K)| < market_tol.

    With warm_start, each trial K starts time iteration from the previous trial's policy;
    the result should match a cold start to solver tolerance (checked in the tests).
    """
    started, history = perf_counter(), []
    lo, hi = bracket
    g_lo, household, _ = economy(model, lo, approximation, distribution, **tolerances)
    g_hi = economy(model, hi, approximation, distribution, **tolerances)[0]
    if not g_lo > 0 > g_hi:
        raise ValueError(f'Bracket {bracket} does not change sign: G = ({g_lo:.4g}, {g_hi:.4g})')
    for n in range(1, market_max_iter + 1):
        K = (lo + hi) / 2
        initial = household['policy'] if warm_start else None
        G, household, supply = economy(model, K, approximation, distribution, initial,
                                       **tolerances)
        history.append(dict(K=K, G=G, household_iterations=household['iterations']))
        if abs(G) < market_tol:
            return dict(K=K, market_residual=G, r=household['r'], w=household['w'],
                        household=household, supply=supply, history=history,
                        outer_iterations=n, seconds=perf_counter() - started)
        lo, hi = (K, hi) if G > 0 else (lo, K)  # keep the half with a sign change
    raise RuntimeError('Market clearing reached market_max_iter')


def goods_market_residual(model, result):
    """C + delta K - A K^alpha L^(1-alpha), with C = sum c d (distribution iteration only)."""
    d = result['supply']['distribution']
    C = float(np.sum(result['household']['consumption'] * d))
    K = result['K']
    return C + model.delta * K - model.A * K**model.alpha * model.labor**(1 - model.alpha)
