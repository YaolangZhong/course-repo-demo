"""Representative-agent time iteration: closed form, Euler errors, steady state, failures."""
import unittest

import numpy as np

from econlab.representative_agent import RepresentativeAgent, simulate, solve


class GrowthChecks(unittest.TestCase):
    def test_full_depreciation_closed_form(self):
        model = RepresentativeAgent(delta=1.0)
        grid = model.grid(200)
        exact = model.alpha * model.beta * model.A * grid**model.alpha
        np.testing.assert_allclose(solve(model, grid)['policy'], exact, atol=1e-5)

    def test_baseline_euler_errors_and_steady_state(self):
        model = RepresentativeAgent()
        grid = model.grid(300)
        result = solve(model, grid)
        self.assertGreater(result['min_consumption'], 0)
        self.assertLess(result['max_euler_error'], 1e-2)
        k_star = model.steady_state[0]
        self.assertAlmostEqual(float(np.interp(k_star, grid, result['policy'])), k_star, places=4)
        for start in (0.5, 1.5):
            self.assertLess(abs(simulate(grid, result['policy'], start * k_star)[-1] / k_star - 1), 1e-3)

    def test_unbracketed_root_and_iteration_cap_fail(self):
        model = RepresentativeAgent()
        with self.assertRaises(ValueError):   # low states would save below the grid
            solve(model, model.grid(100, bounds=(1.2, 2.0)))
        with self.assertRaises(RuntimeError):
            solve(model, model.grid(100), max_iter=2)


if __name__ == '__main__':
    unittest.main()
