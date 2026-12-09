"""Productivity shocks: values z[j] and transition matrix P[j, j'] = P(z_j' | z_j).

See notes/algorithms/shock_discretization.md.
"""
import numpy as np


def stationary_shares(P):
    """Stationary distribution pi = pi P of the productivity chain, by iteration."""
    pi = np.ones(len(P)) / len(P)
    for _ in range(100_000):
        new = pi @ P
        if np.max(np.abs(new - pi)) < 1e-14:
            return new
        pi = new
    raise RuntimeError('Productivity distribution did not converge')


def binary_chain():
    """The baseline: two productivity states."""
    z = np.array([0.5, 1.5])
    P = np.array([[0.9, 0.1],
                  [0.1, 0.9]])
    return z, P


def rouwenhorst(rho, sigma, J):
    """Rouwenhorst (1995) chain for log z' = rho log z + eps, eps ~ N(0, sigma^2).

    The J-state matrix is built from the 2-state one: four copies of the previous
    matrix, weighted by p and 1 - p, are added in overlapping blocks; interior rows
    receive two copies and are halved so that every row sums to one.
    """
    p = (1 + rho) / 2
    P = np.array([[p, 1 - p],
                  [1 - p, p]])
    for n in range(3, J + 1):
        bigger = np.zeros((n, n))
        bigger[:-1, :-1] += p * P
        bigger[:-1, 1:] += (1 - p) * P
        bigger[1:, :-1] += (1 - p) * P
        bigger[1:, 1:] += p * P
        bigger[1:-1, :] /= 2
        P = bigger

    # Even grid for log z on [-psi, psi]; this psi matches the AR(1)'s stationary variance.
    psi = sigma / np.sqrt(1 - rho**2) * np.sqrt(J - 1)
    z = np.exp(np.linspace(-psi, psi, J))
    z = z / (stationary_shares(P) @ z)  # normalize effective labor L = sum_j pi_j z_j to 1
    return z, P
