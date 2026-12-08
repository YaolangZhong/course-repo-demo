"""Function approximation checks against known functions."""
import unittest

import numpy as np

from econlab.approximation import Chebyshev, CubicSpline, LinearInterpolation

METHODS = (LinearInterpolation, CubicSpline, Chebyshev)


def max_error(method, f, nodes):
    grid = np.linspace(0.5, 5, nodes)
    x = np.linspace(0.5, 5, 2001)
    return np.max(np.abs(method().fit(grid, f(grid))(x) - f(x)))


class ApproximationChecks(unittest.TestCase):
    def test_linear_functions_are_reproduced_with_columns(self):
        grid = np.linspace(0, 2, 9) ** 2
        values = np.column_stack([1 + 2 * grid, 3 - grid])
        x = np.array([[0.1, 3.3], [2.0, 4.0]])
        for method in METHODS:
            with self.subTest(method=method.__name__):
                result = method().fit(grid, values)(x)
                self.assertEqual(result.shape, (2, 2, 2))
                np.testing.assert_allclose(result[..., 0], 1 + 2 * x, atol=1e-9)
                np.testing.assert_allclose(result[..., 1], 3 - x, atol=1e-9)

    def test_no_extrapolation(self):
        for method in METHODS:
            f_hat = method().fit(np.linspace(0, 1, 5), np.linspace(0, 1, 5))
            with self.subTest(method=method.__name__), self.assertRaises(ValueError):
                f_hat(np.array([1.01]))

    def test_error_falls_with_nodes_on_a_smooth_function(self):
        for method in METHODS:
            coarse, fine = (max_error(method, np.log, n) for n in (9, 33))
            with self.subTest(method=method.__name__):
                self.assertLess(fine, coarse / 5)
        self.assertLess(max_error(CubicSpline, np.log, 33), max_error(LinearInterpolation, np.log, 33))

    def test_linear_interpolation_is_shape_preserving(self):
        grid = np.linspace(0.5, 5, 7)
        x = np.linspace(0.5, 5, 500)
        values = LinearInterpolation().fit(grid, np.log(grid))(x)
        self.assertTrue((np.diff(values) >= 0).all())


if __name__ == '__main__':
    unittest.main()
