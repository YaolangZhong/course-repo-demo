"""Productivity shock processes; see notes/algorithms/shock_discretization.md.

Every method returns a `MarkovChain`: values z_j and a transition matrix P_z with
P_z[j, j'] = P(z_{j'} | z_j). The household solver only ever sees the chain, so the
expectation over next period's shock is the row sum_j' P_z[j, j'] g(z_j').
"""
from dataclasses import dataclass
from math import erf, sqrt

import numpy as np


@dataclass(frozen=True)
class MarkovChain:
    z: np.ndarray        # (J,) shock values
    P: np.ndarray        # (J, J) transition matrix, rows sum to one
    method: str

    def __post_init__(self):
        z, P = np.asarray(self.z, float), np.asarray(self.P, float)
        if P.shape != (len(z), len(z)) or (P < 0).any() or not np.allclose(P.sum(axis=1), 1):
            raise ValueError('P_z must be a square matrix of probability rows')
        if (z <= 0).any():
            raise ValueError('Productivity values must be positive')
        object.__setattr__(self, 'z', z)
        object.__setattr__(self, 'P', P)

    @property
    def stationary(self):
        """pi with pi = pi P_z and sum(pi) = 1, from the left eigenvector for eigenvalue 1."""
        values, vectors = np.linalg.eig(self.P.T)
        pi = np.real(vectors[:, np.argmin(np.abs(values - 1))])
        pi = pi / pi.sum()
        if (pi < -1e-12).any() or not np.allclose(pi @ self.P, pi, atol=1e-10):
            raise ValueError('No unique stationary productivity distribution')
        return np.clip(pi, 0, None)


def given(z, P):
    """A chain supplied directly by the model, such as the binary baseline."""
    return MarkovChain(np.asarray(z, float), np.asarray(P, float), 'given')


def _normalize(y, P, method):
    """z = exp(y) scaled so that effective labor L = sum_j pi_j z_j equals one."""
    chain = MarkovChain(np.exp(y), P, method)
    return MarkovChain(chain.z / (chain.stationary @ chain.z), P, method)


def _normal_cdf(x):
    return 0.5 * (1 + np.vectorize(erf)(x / sqrt(2)))


def tauchen(rho, sigma, n, m=3.0):
    """Tauchen (1986): even grid on +-m stationary st. dev. of y = log z, bin probabilities."""
    if not 0 <= rho < 1 or sigma <= 0 or n < 2:
        raise ValueError('Require 0 <= rho < 1, sigma > 0 and n >= 2')
    sigma_y = sigma / sqrt(1 - rho**2)
    y = np.linspace(-m * sigma_y, m * sigma_y, n)
    h = y[1] - y[0]
    upper = _normal_cdf((y[None, :] + h / 2 - rho * y[:, None]) / sigma)
    lower = _normal_cdf((y[None, :] - h / 2 - rho * y[:, None]) / sigma)
    upper[:, -1], lower[:, 0] = 1.0, 0.0  # end bins extend to +-infinity
    return _normalize(y, upper - lower, 'tauchen')


def rouwenhorst(rho, sigma, n):
    """Rouwenhorst (1995): recursive n-state matrix on an even grid of +-sigma_y sqrt(n-1)."""
    if not 0 <= rho < 1 or sigma <= 0 or n < 2:
        raise ValueError('Require 0 <= rho < 1, sigma > 0 and n >= 2')
    p = (1 + rho) / 2
    P = np.array([[p, 1 - p], [1 - p, p]])
    for size in range(3, n + 1):
        old, P = P, np.zeros((size, size))
        P[:-1, :-1] += p * old          # four weighted copies of the previous matrix
        P[:-1, 1:] += (1 - p) * old
        P[1:, :-1] += (1 - p) * old
        P[1:, 1:] += p * old
        P[1:-1] /= 2                    # interior rows received two copies
    psi = sigma / sqrt(1 - rho**2) * sqrt(n - 1)
    return _normalize(np.linspace(-psi, psi, n), P, 'rouwenhorst')


SHOCKS = {'given': given, 'tauchen': tauchen, 'rouwenhorst': rouwenhorst}


def log_moments(chain):
    """Stationary st. dev. and first-order autocorrelation of log z implied by the chain."""
    pi, y = chain.stationary, np.log(chain.z)
    deviation = y - pi @ y
    variance = pi @ deviation**2
    autocovariance = pi @ (deviation * (chain.P @ deviation))
    return dict(std=float(np.sqrt(variance)), autocorrelation=float(autocovariance / variance))


def gauss_hermite(sigma, n):
    """Nodes and weights for E[g(eps)], eps ~ N(0, sigma^2): eps_i = sqrt(2) sigma x_i, w_i/sqrt(pi)."""
    x, w = np.polynomial.hermite.hermgauss(n)
    return sqrt(2) * sigma * x, w / sqrt(np.pi)


def conditional_mean_check(chain, rho, sigma, quadrature_nodes=7):
    """Compare E[exp(y') | y_j] three ways: closed form, Gauss-Hermite, and the chain's row.

    The same integral is approximated by quadrature (approximate the integral) and by the
    discretized chain (approximate the process). Levels are compared before normalization.
    """
    y = np.log(chain.z)
    y = y - (y.max() + y.min()) / 2           # undo the normalization: grid symmetric around 0
    exact = np.exp(rho * y + sigma**2 / 2)
    eps, weights = gauss_hermite(sigma, quadrature_nodes)
    quadrature = np.exp(rho * y[:, None] + eps[None, :]) @ weights
    markov = chain.P @ np.exp(y)
    return dict(max_relative_error_quadrature=float(np.max(np.abs(quadrature / exact - 1))),
                max_relative_error_chain=float(np.max(np.abs(markov / exact - 1))))
