"""Aiyagari model setup: grid, shocks, firm prices and the household's Euler gap.

See notes/models/aiyagari.md.
"""
import numpy as np

from .configs import A, ALPHA, BETA, CONFIGS, DELTA
from .shocks import binary_chain, rouwenhorst, stationary_shares


def build_model(name):
    """Grid, shocks and effective labor for a named configuration."""
    config = CONFIGS[name]
    if config['shocks'] == 'binary':
        z, P = binary_chain()
    else:
        z, P = rouwenhorst(config['rho'], config['sigma'], config['J'])
    # Quadratic grid k_i = k_max (i / (N-1))^2: dense near the borrowing limit k = 0
    grid = config['asset_upper'] * np.linspace(0, 1, config['nodes'])**2
    L = stationary_shares(P) @ z
    return dict(name=name, grid=grid, z=z, P=P, L=L, capital_bracket=config['capital_bracket'])


def prices(K, L):
    """Firm optimality: r = F_K - delta and w = F_L at aggregate capital K."""
    r = ALPHA * A * (K / L)**(ALPHA - 1) - DELTA
    w = (1 - ALPHA) * A * (K / L)**ALPHA
    return r, w


def cash_on_hand(model, r, w):
    """(1 + r) k_i + w z_j at every state, shape (N, J)."""
    return (1 + r) * model['grid'][:, None] + w * model['z'][None, :]


def euler_gap(x, policy, model, r, w):
    """Euler gap D at every state (k_i, z_j) when the household saves x[i, j].

    Tomorrow the household follows `policy`, evaluated at its new assets x by
    linear interpolation. The gap is increasing in x.
    """
    grid, z, P = model['grid'], model['z'], model['P']
    N, J = policy.shape
    c = cash_on_hand(model, r, w) - x                    # consumption today, (N, J)

    # c_next[i, j, j']: consumption tomorrow if productivity moves from z_j to z_j'
    c_next = np.empty((N, J, J))
    for j_next in range(J):
        saving_next = np.interp(x, grid, policy[:, j_next])
        c_next[:, :, j_next] = (1 + r) * x + w * z[j_next] - saving_next

    # Expectation over z_j': row j of P weights next period's productivity
    expected = np.sum(P[None, :, :] / c_next, axis=2)    # (N, J)
    return 1 / c - BETA * (1 + r) * expected
