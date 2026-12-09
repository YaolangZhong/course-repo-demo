"""Stationary equilibrium: bisection on aggregate capital K for G(K) = K^s(K) - K = 0.

See notes/algorithms/stationary_equilibrium.md, Section 3.
"""
import numpy as np

from .aiyagari import cash_on_hand, prices
from .configs import A, ALPHA, DELTA
from .distribution import stationary_distribution
from .time_iteration import solve_household


def capital_market(model, K, initial=None):
    """Excess supply G(K), with the household policy and distribution at the prices of K."""
    r, w = prices(K, model['L'])
    policy = solve_household(model, r, w, initial)
    d = stationary_distribution(policy, model['grid'], model['P'])
    K_supply = np.sum(model['grid'][:, None] * d)
    return K_supply - K, policy, d


def solve_equilibrium(model, market_tol=2e-5, max_iter=60):
    # A low K means a high interest rate, so households supply more than K: G > 0.
    K_low, K_high = model['capital_bracket']
    G_low, policy, _ = capital_market(model, K_low)
    G_high, _, _ = capital_market(model, K_high)
    if not G_low > 0 > G_high:
        raise ValueError(f'G does not change sign on the bracket: {G_low:.4g}, {G_high:.4g}')

    for iteration in range(1, max_iter + 1):
        K = (K_low + K_high) / 2
        G, policy, d = capital_market(model, K, initial=policy)  # warm start
        print(f'  {iteration:2d}: K = {K:.6f}, G(K) = {G:+.2e}')
        if abs(G) < market_tol:
            r, w = prices(K, model['L'])
            return dict(K=K, r=r, w=w, G=G, policy=policy, distribution=d)
        if G > 0:
            K_low = K       # supply exceeds K: the root is at a higher K
        else:
            K_high = K
    raise RuntimeError('Market clearing did not converge')


def goods_market_residual(model, result):
    """C + delta K - Y, which is zero in a stationary equilibrium."""
    K, d = result['K'], result['distribution']
    consumption = cash_on_hand(model, result['r'], result['w']) - result['policy']
    C = np.sum(consumption * d)
    Y = A * K**ALPHA * model['L']**(1 - ALPHA)
    return C + DELTA * K - Y
