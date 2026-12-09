"""Stationary distribution on the grid by distribution iteration.

See notes/algorithms/stationary_equilibrium.md, Sections 1-2.
"""
import numpy as np


def stationary_distribution(policy, grid, P, tol=1e-12, max_iter=50_000):
    """Mass d[i, j] at (k_i, z_j) with d = d P^sigma.

    Saving x between k_l and k_{l+1} sends a share 1 - lam of the mass to k_l and
    lam to k_{l+1}, with lam = (x - k_l) / (k_{l+1} - k_l); productivity moves by P.
    """
    N, J = policy.shape
    l = np.searchsorted(grid, policy, side='right') - 1  # interval index of each saving
    l = np.minimum(l, N - 2)                             # saving at k_max uses the last interval
    lam = (policy - grid[l]) / (grid[l + 1] - grid[l])

    d = np.ones((N, J)) / (N * J)                        # start from a uniform distribution
    for iteration in range(max_iter):
        new = np.zeros((N, J))
        for j in range(J):
            for j_next in range(J):
                mass = d[:, j] * P[j, j_next]
                # bincount adds each state's mass to its destination node
                new[:, j_next] += np.bincount(l[:, j], weights=mass * (1 - lam[:, j]), minlength=N)
                new[:, j_next] += np.bincount(l[:, j] + 1, weights=mass * lam[:, j], minlength=N)
        if np.max(np.abs(new - d)) < tol:
            return new
        d = new
    raise RuntimeError('Distribution iteration did not converge')
