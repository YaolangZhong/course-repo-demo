"""Aiyagari household, distribution and equilibrium checks on small grids."""
import unittest

import numpy as np

from econlab.aiyagari import Aiyagari, solve_household
from econlab.configs import build
from econlab.distribution import DistributionIteration, PanelSimulation, lottery, push_forward
from econlab.equilibrium import economy, goods_market_residual, solve_equilibrium
from econlab.finite_mdp import VFI
from econlab.mdp import MDP
from econlab.shocks import rouwenhorst

SMALL = Aiyagari(nodes=200)
K = 6.08


def vfi_saving(model, r, w, nodes=100):
    """Grid-action VFI benchmark at the same prices, using the existing finite-MDP solver."""
    grid = model.asset_upper * np.linspace(0, 1, nodes)**2
    J = len(model.chain.z)
    cash = (1 + r) * grid[:, None] + w * model.chain.z            # (nodes, J)
    c = cash.reshape(-1)[:, None] - grid[None, :]                 # state (i, j) -> flat i J + j
    feasible = c > 0
    rewards = np.where(feasible, np.log(np.where(feasible, c, 1.0)), 0.0)
    P = np.zeros((nodes * J, nodes, nodes * J))
    for i in range(nodes):
        for j in range(J):
            for a in range(nodes):
                P[i * J + j, a, a * J:(a + 1) * J] = model.chain.P[j]
    mdp = MDP(list(range(nodes * J)), np.tile(grid, (nodes * J, 1)), rewards, P,
              model.beta, feasible)
    return grid, VFI(epsilon=1e-8).solve(mdp)['policy'].reshape(nodes, J)


class HouseholdChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r, cls.w = SMALL.prices(K)
        cls.result = solve_household(SMALL, cls.r, cls.w)

    def test_feasible_saving_and_euler_errors(self):
        policy = self.result['policy']
        self.assertTrue((policy >= 0).all() and (policy <= SMALL.grid[-1]).all())
        self.assertGreater(self.result['min_consumption'], 0)
        self.assertLess(self.result['max_euler_error'], 1e-2)
        self.assertLess(self.result['max_complementarity_error'], 1e-8)
        self.assertTrue((policy[0] == 0).any())   # the borrowing limit binds somewhere

    def test_saving_close_to_vfi_benchmark(self):
        grid, benchmark = vfi_saving(Aiyagari(), self.r, self.w)
        time_iteration = np.column_stack([np.interp(grid, SMALL.grid, self.result['policy'][:, j])
                                          for j in range(2)])
        self.assertLess(np.max(np.abs(time_iteration - benchmark)), 0.5)

    def test_warm_start_matches_cold_start(self):
        warm = solve_household(SMALL, self.r, self.w, initial=0.9 * self.result['policy'])
        np.testing.assert_allclose(warm['policy'], self.result['policy'], atol=1e-6)

    def test_upper_boundary_hit_fails(self):
        with self.assertRaises(ValueError):
            solve_household(Aiyagari(nodes=100, asset_upper=3.0), self.r, self.w)


class DistributionChecks(unittest.TestCase):
    def test_lottery_on_a_hand_computable_grid(self):
        grid = np.array([0.0, 1.0, 3.0])
        saving = np.array([[0.5, 3.0], [1.0, 2.0], [0.0, 2.5]])
        l, lam = lottery(grid, saving)
        np.testing.assert_allclose(lam, [[0.5, 1.0], [0.0, 0.5], [0.0, 0.75]])
        d = np.full((3, 2), 1 / 6)
        P = np.array([[0.9, 0.1], [0.1, 0.9]])
        new = push_forward(d, l, lam, P)
        self.assertAlmostEqual(new.sum(), 1.0, places=14)
        self.assertAlmostEqual(float(grid @ new.sum(axis=1)), float((saving * d).sum()), places=14)

    def test_stationary_distribution_properties(self):
        r, w = SMALL.prices(K)
        policy = solve_household(SMALL, r, w)['policy']
        method = DistributionIteration()
        base = method.capital_supply(SMALL, policy)
        d = base['distribution']
        self.assertAlmostEqual(base['mass'], 1.0, places=10)
        self.assertLess(base['stationarity_residual'], 1e-11)
        np.testing.assert_allclose(d.sum(axis=0), SMALL.chain.stationary, atol=1e-9)
        self.assertAlmostEqual(base['K_supply'], base['mean_saving'], places=8)
        other = np.zeros_like(d)
        other[-1] = 0.5
        alternative = method.capital_supply(SMALL, policy, initial=other)
        np.testing.assert_allclose(alternative['distribution'], d, atol=1e-8)

    def test_panel_agrees_with_distribution_iteration(self):
        r, w = SMALL.prices(K)
        policy = solve_household(SMALL, r, w)['policy']
        exact = DistributionIteration().capital_supply(SMALL, policy)['K_supply']
        panel = PanelSimulation(households=4000, periods=800, burn_in=300)
        estimate = panel.capital_supply(SMALL, policy)
        self.assertLess(abs(estimate['K_supply'] - exact), 4 * estimate['sampling_std_error'])
        again = panel.capital_supply(SMALL, policy)        # common random numbers
        self.assertEqual(again['K_supply'], estimate['K_supply'])


class EquilibriumChecks(unittest.TestCase):
    def test_binary_market_clearing_and_goods_market(self):
        result = solve_equilibrium(SMALL, (6.0, 12.0))
        self.assertLess(abs(result['market_residual']), 2e-5)
        self.assertLess(abs(goods_market_residual(SMALL, result)), 1e-4)
        self.assertLess(SMALL.beta * (1 + result['r']), 1)

    def test_bracket_without_sign_change_fails(self):
        with self.assertRaises(ValueError):
            solve_equilibrium(SMALL, (7.0, 12.0))

    def test_configs_swap_one_plug_in(self):
        config, model, approximation, distribution = build('ar1', shocks='tauchen',
                                                           distribution='panel')
        self.assertEqual(model.chain.method, 'tauchen')
        self.assertEqual((approximation.name, distribution.name), ('linear', 'panel'))
        self.assertEqual(len(model.chain.z), config['shock_parameters']['n'])

    def test_ar1_household_euler_errors(self):
        model = Aiyagari(chain=rouwenhorst(0.9, 0.2, 5), asset_upper=300.0, nodes=250)
        G, household, supply = economy(model, 6.5)
        self.assertLess(household['max_complementarity_error'], 1e-8)
        self.assertLess(supply['distribution'][-5:].sum(), 1e-8)   # the grid's top is unused


if __name__ == '__main__':
    unittest.main()
