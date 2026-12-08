"""Representative-agent consumption and saving; see notes/models/representative_agent.md."""
from dataclasses import dataclass

import numpy as np

from .approximation import LinearInterpolation
from .time_iteration import ETA, check_points, iterate


@dataclass(frozen=True)
class RepresentativeAgent:
    A: float = 1.0
    alpha: float = 0.36
    beta: float = 0.96
    delta: float = 0.08

    def f(self, k):
        return self.A * k**self.alpha

    def f_prime(self, k):
        return self.alpha * self.A * k**(self.alpha - 1)

    def resources(self, k):
        """Output plus undepreciated capital: f(k) + (1 - delta) k."""
        return self.f(k) + (1 - self.delta) * k

    def prices(self, K):
        """Net interest r = f'(K) - delta and wage w = f(K) - K f'(K)."""
        return self.f_prime(K) - self.delta, self.f(K) - K * self.f_prime(K)

    @property
    def steady_state(self):
        k = (self.alpha * self.A / (1 / self.beta - 1 + self.delta))**(1 / (1 - self.alpha))
        return k, self.f(k) - self.delta * k

    def grid(self, nodes=300, bounds=(0.05, 2.0)):
        """Even grid on [bounds[0] k*, bounds[1] k*]; k* is the steady state."""
        k_star = self.steady_state[0]
        return np.linspace(bounds[0] * k_star, bounds[1] * k_star, nodes)

    def euler_gap(self, k, x, f_hat):
        """D(k, x; sigma) = 1/c(x) - beta [f'(x) + 1 - delta] / c_+(x)."""
        c, c_next = self.resources(k) - x, self.resources(x) - f_hat(x)
        if np.any(c <= 0) or np.any(c_next <= 0):
            raise ValueError('Nonpositive consumption in the Euler gap')
        return 1 / c - self.beta * (self.f_prime(x) + 1 - self.delta) / c_next


def solve(model, grid, approximation=None, **tolerances):
    """Time iteration from sigma_0(k) = k; returns the policy and Euler-error diagnostics."""
    if np.any(model.resources(grid) - grid <= 0):
        raise ValueError('Initial policy sigma_0(k) = k is infeasible')
    lower = np.full(len(grid), grid[0])
    upper = np.minimum(grid[-1], model.resources(grid) - ETA)
    result = iterate(grid, grid.copy(), lambda x, f_hat: model.euler_gap(grid, x, f_hat),
                     lower, upper, approximation, **tolerances)
    f_hat = (approximation or LinearInterpolation()).fit(grid, result['policy'])
    points = check_points(grid)
    saving = f_hat(points)
    consumption = model.resources(points) - saving
    errors = np.abs(consumption * model.euler_gap(points, saving, f_hat))  # e = c D
    result.update(grid=grid, consumption=model.resources(grid) - result['policy'],
                  max_euler_error=float(errors.max()),
                  max_euler_error_nodes=float(errors[np.isin(points, grid)].max()),
                  min_consumption=float(consumption.min()))
    return result


def simulate(grid, policy, k0, periods=150, approximation=None):
    """Capital path k_{t+1} = sigma(k_t); fails if the path leaves the grid."""
    f_hat = (approximation or LinearInterpolation()).fit(grid, policy)
    path = [float(k0)]
    for _ in range(periods):
        path.append(float(f_hat(np.array(path[-1]))))
    return np.array(path)
