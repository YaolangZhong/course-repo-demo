"""Function approximation plug-ins; see notes/algorithms/function_approximation.md.

Each method stores a function f(k) known at grid nodes and evaluates it between them.
`fit(grid, values)` returns a callable `f_hat(x)`. The values have shape (N,) or
(N, J): one column per productivity state, approximated separately in k. The result
of `f_hat(x)` has shape `x.shape + values.shape[1:]`.
"""
import numpy as np


def _check_domain(grid, x):
    """Evaluation points must lie inside the grid: approximations never extrapolate."""
    if np.any(x < grid[0]) or np.any(x > grid[-1]):
        raise ValueError(f'Evaluation points span [{np.min(x):.4g}, {np.max(x):.4g}], outside '
                         f'the grid [{grid[0]:.4g}, {grid[-1]:.4g}]')


class LinearInterpolation:
    """Piecewise-linear interpolation between neighboring nodes (the baseline)."""

    name = 'linear'

    def fit(self, grid, values):
        grid, values = np.asarray(grid, float), np.asarray(values, float)

        def f_hat(x):
            x = np.asarray(x, float)
            _check_domain(grid, x)
            # Interval index l with grid[l] <= x <= grid[l+1], and weight lambda.
            l = np.clip(np.searchsorted(grid, x, side='right') - 1, 0, len(grid) - 2)
            lam = (x - grid[l]) / (grid[l + 1] - grid[l])
            if values.ndim == 2:
                lam = lam[..., None]
            return (1 - lam) * values[l] + lam * values[l + 1]
        return f_hat


class CubicSpline:
    """Natural cubic spline: piecewise cubics with continuous first and second derivatives."""

    name = 'cubic'

    def __init__(self):
        self._grid, self._solve = None, None

    def _second_derivative_map(self, grid):
        """Matrix M with f''(nodes) = M @ values, cached because it depends only on the grid."""
        if self._grid is not None and np.array_equal(self._grid, grid):
            return self._solve
        n, h = len(grid), np.diff(grid)
        A = np.zeros((n, n))
        B = np.zeros((n, n))
        A[0, 0] = A[-1, -1] = 1.0  # natural end conditions f''=0
        for i in range(1, n - 1):
            A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
            B[i, i - 1], B[i, i], B[i, i + 1] = 6 / h[i - 1], -6 / h[i - 1] - 6 / h[i], 6 / h[i]
        self._grid, self._solve = grid.copy(), np.linalg.solve(A, B)
        return self._solve

    def fit(self, grid, values):
        grid, values = np.asarray(grid, float), np.asarray(values, float)
        second = self._second_derivative_map(grid) @ values

        def f_hat(x):
            x = np.asarray(x, float)
            _check_domain(grid, x)
            l = np.clip(np.searchsorted(grid, x, side='right') - 1, 0, len(grid) - 2)
            h = grid[l + 1] - grid[l]
            a, b = (grid[l + 1] - x) / h, (x - grid[l]) / h
            if values.ndim == 2:
                a, b, h = a[..., None], b[..., None], h[..., None]
            return (a * values[l] + b * values[l + 1]
                    + ((a**3 - a) * second[l] + (b**3 - b) * second[l + 1]) * h**2 / 6)
        return f_hat


class Chebyshev:
    """Global Chebyshev polynomial of a given degree, fitted by least squares on the grid."""

    name = 'chebyshev'

    def __init__(self, degree=10):
        if degree < 1:
            raise ValueError('degree must be positive')
        self.degree = degree

    def fit(self, grid, values):
        grid, values = np.asarray(grid, float), np.asarray(values, float)
        lo, hi = grid[0], grid[-1]
        degree = min(self.degree, len(grid) - 1)  # at most interpolation by N nodes

        def basis(x):  # T_0, ..., T_degree at x mapped from [lo, hi] to [-1, 1]
            return np.polynomial.chebyshev.chebvander(2 * (x - lo) / (hi - lo) - 1, degree)

        coefficients = np.linalg.lstsq(basis(grid), values, rcond=None)[0]

        def f_hat(x):
            x = np.asarray(x, float)
            _check_domain(grid, x)
            return basis(x) @ coefficients
        return f_hat


APPROXIMATIONS = {'linear': LinearInterpolation, 'cubic': CubicSpline, 'chebyshev': Chebyshev}
