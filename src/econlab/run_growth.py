"""Representative-agent growth by time iteration: python -m econlab.run_growth."""
import json
from pathlib import Path

import numpy as np

from .representative_agent import RepresentativeAgent, simulate, solve


def main():
    model = RepresentativeAgent()
    k_star, c_star = model.steady_state
    runs = {'baseline': model.grid(300), 'dense': model.grid(600),
            'wide': model.grid(300, bounds=(0.02, 3.0))}
    out = Path('results/growth')
    out.mkdir(parents=True, exist_ok=True)
    summary = dict(parameters=vars(model), steady_state=dict(k=k_star, c=c_star))
    policies = {}
    for name, grid in runs.items():
        result = solve(model, grid)
        policies[name] = (grid, result['policy'])
        summary[name] = {key: result[key] for key in ('iterations', 'policy_change',
                         'root_iterations', 'seconds', 'max_euler_error',
                         'max_euler_error_nodes', 'min_consumption')}
        summary[name].update(nodes=len(grid), bounds=[float(grid[0]), float(grid[-1])])
        print(f"{name}: N={len(grid)}, iterations={result['iterations']}, "
              f"max Euler error nodes/midpoints={result['max_euler_error']:.2e}, "
              f"seconds={result['seconds']:.2f}")
    grid, policy = policies['baseline']
    paths = {f'from_{share}k*': simulate(grid, policy, share * k_star)
             for share in (0.5, 1.5)}
    for name, path in paths.items():
        r, w = model.prices(path)
        summary[name] = dict(terminal_k=float(path[-1]),
                             terminal_relative_gap=float(abs(path[-1] / k_star - 1)),
                             terminal_r=float(r[-1]), terminal_w=float(w[-1]))
        print(f"{name}: k_150={path[-1]:.6f}, |k_150/k* - 1|={abs(path[-1] / k_star - 1):.2e}")
    common = (grid >= runs['dense'][0]) & (grid <= runs['dense'][-1])
    dense = np.interp(grid[common], *policies['dense'])
    summary['dense_vs_baseline_max_policy_gap'] = float(np.max(np.abs(dense - policy[common])))
    full = RepresentativeAgent(delta=1.0)
    full_grid = full.grid(300)
    exact = full.alpha * full.beta * full.A * full_grid**full.alpha
    summary['full_depreciation_max_policy_error'] = float(
        np.max(np.abs(solve(full, full_grid)['policy'] - exact)))
    print(f"full depreciation: max |sigma - alpha beta A k^alpha| = "
          f"{summary['full_depreciation_max_policy_error']:.2e}")
    np.savez(out / 'policies.npz', **{f'{n}_grid': g for n, (g, _) in policies.items()},
             **{f'{n}_policy': p for n, (_, p) in policies.items()}, **paths)
    (out / 'diagnostics.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('Saved results/growth/policies.npz and diagnostics.json')


if __name__ == '__main__':
    main()
