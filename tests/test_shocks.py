"""Shock discretization checks: probabilities, moments and quadrature, without a solver."""
import unittest
from math import sqrt

import numpy as np

from econlab.shocks import (conditional_mean_check, gauss_hermite, given, log_moments,
                            rouwenhorst, tauchen)


class ShockChecks(unittest.TestCase):
    def test_rows_are_probabilities_and_labor_is_one(self):
        for method in (tauchen, rouwenhorst):
            for n in (2, 5, 9):
                chain = method(0.9, 0.2, n)
                with self.subTest(method=method.__name__, n=n):
                    self.assertTrue((chain.P >= 0).all())
                    np.testing.assert_allclose(chain.P.sum(axis=1), 1, atol=1e-12)
                    pi = chain.stationary
                    np.testing.assert_allclose(pi @ chain.P, pi, atol=1e-12)
                    self.assertAlmostEqual(pi @ chain.z, 1.0, places=12)

    def test_rouwenhorst_matches_ar1_moments_for_every_n(self):
        for rho in (0.9, 0.99):
            for n in (2, 5, 9):
                moments = log_moments(rouwenhorst(rho, 0.2, n))
                with self.subTest(rho=rho, n=n):
                    self.assertAlmostEqual(moments['autocorrelation'], rho, places=10)
                    self.assertAlmostEqual(moments['std'], 0.2 / sqrt(1 - rho**2), places=10)

    def test_tauchen_distorts_persistent_process_with_few_nodes(self):
        moments = log_moments(tauchen(0.99, 0.2, 5))
        self.assertGreater(moments['std'] / (0.2 / sqrt(1 - 0.99**2)), 1.2)
        self.assertGreater(moments['autocorrelation'], 0.995)

    def test_gauss_hermite_is_exact_for_polynomials(self):
        sigma = 0.3
        eps, w = gauss_hermite(sigma, 3)          # exact up to degree 2N - 1 = 5
        self.assertAlmostEqual(w.sum(), 1.0, places=14)
        self.assertAlmostEqual(w @ eps**2, sigma**2, places=14)
        self.assertAlmostEqual(w @ eps**4, 3 * sigma**4, places=14)

    def test_quadrature_beats_the_chain_on_the_same_integral(self):
        check = conditional_mean_check(rouwenhorst(0.9, 0.2, 7), 0.9, 0.2)
        self.assertLess(check['max_relative_error_quadrature'], 1e-10)
        self.assertGreater(check['max_relative_error_chain'], 1e-4)

    def test_invalid_chain_is_rejected(self):
        with self.assertRaises(ValueError):
            given((0.5, 1.5), ((0.9, 0.2), (0.1, 0.9)))


if __name__ == '__main__':
    unittest.main()
