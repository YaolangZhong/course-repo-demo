"""Aiyagari stationary equilibrium for a named configuration.

    python -m econlab.run_aiyagari                      # binary baseline
    python -m econlab.run_aiyagari --config ar1         # AR(1) shocks, Rouwenhorst
    python -m econlab.run_aiyagari --config ar1 --shocks tauchen --distribution panel

Each flag swaps one plug-in; see configs.py.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from .aiyagari import ergodic_euler_error
from .configs import CONFIGS, build
from .distribution import DistributionIteration
from .equilibrium import goods_market_residual, solve_equilibrium
from .shocks import conditional_mean_check, log_moments


def run(name, quiet=False, **overrides):
    """Solve one configuration; return a JSON-ready summary, the raw result and the model."""
    config, model, approximation, distribution = build(name, **overrides)
    result = solve_equilibrium(model, config['capital_bracket'], approximation, distribution)
    household = result['household']
    # The deterministic distribution at the equilibrium policy, for checks that need mu.
    d = (result['supply'] if config['distribution'] == 'iteration'
         else DistributionIteration().capital_supply(model, household['policy']))['distribution']
    grid = model.grid
    mass = d.sum(axis=1).cumsum()
    summary = dict(
        config=config, K=result['K'], r=result['r'], w=result['w'],
        market_residual=result['market_residual'], outer_iterations=result['outer_iterations'],
        seconds=result['seconds'], beta_gross_return=model.beta * (1 + result['r']),
        household={k: household[k] for k in ('iterations', 'root_iterations', 'max_euler_error',
                                              'max_complementarity_error', 'min_consumption')},
        ergodic_euler_error=ergodic_euler_error(model, household['policy'], result['r'],
                                                result['w'], d, approximation),
        assets_999_quantile=float(grid[np.searchsorted(mass, 0.999)]), asset_upper=float(grid[-1]),
        top_five_nodes_mass=float(d[-5:].sum()),
        shocks=dict(z=model.chain.z.tolist(), pi=model.chain.stationary.tolist(),
                    **log_moments(model.chain)),
        history=result['history'])
    if config['distribution'] == 'iteration':
        summary['goods_market_residual'] = float(goods_market_residual(model, result))
        summary['stationarity_residual'] = result['supply']['stationarity_residual']
    else:
        summary['panel_std_error'] = result['supply']['sampling_std_error']
        summary['panel_max_assets'] = result['supply']['max_assets']
    if config['shocks'] != 'given':
        p = config['shock_parameters']
        summary['shocks']['conditional_mean_check'] = conditional_mean_check(
            model.chain, p['rho'], p['sigma'])
    if not quiet:
        report(name, summary)
    return summary, result, model


def report(name, s):
    h = s['household']
    print(f"[{name}] shocks={s['config']['shocks']}, approximation={s['config']['approximation']}, "
          f"distribution={s['config']['distribution']}")
    print(f"  K={s['K']:.6f}, r={s['r']:.6f}, w={s['w']:.6f}, market residual="
          f"{s['market_residual']:.2e}, outer iterations={s['outer_iterations']}, "
          f"seconds={s['seconds']:.1f}")
    print(f"  Euler error off grid={h['max_euler_error']:.2e}, complementarity="
          f"{h['max_complementarity_error']:.2e}, on the ergodic set={s['ergodic_euler_error']:.2e}")
    print(f"  99.9% of households hold k < {s['assets_999_quantile']:.1f} "
          f"(grid ends at {s['asset_upper']:.0f}); log z st. dev.={s['shocks']['std']:.3f}, "
          f"autocorrelation={s['shocks']['autocorrelation']:.3f}")
    if 'goods_market_residual' in s:
        print(f"  goods market residual={s['goods_market_residual']:.2e}, "
              f"stationarity residual={s['stationarity_residual']:.2e}")
    else:
        print(f"  panel standard error={s['panel_std_error']:.3f}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--config', default='binary', choices=sorted(CONFIGS))
    parser.add_argument('--shocks', choices=('given', 'tauchen', 'rouwenhorst'))
    parser.add_argument('--approximation', choices=('linear', 'cubic', 'chebyshev'))
    parser.add_argument('--distribution', choices=('iteration', 'panel'))
    args = parser.parse_args(argv)
    overrides = {k: v for k, v in vars(args).items() if k != 'config' and v is not None}
    summary, result, model = run(args.config, **overrides)
    label = '_'.join([args.config] + [f'{k}-{v}' for k, v in sorted(overrides.items())])
    out = Path('results/aiyagari') / label
    out.mkdir(parents=True, exist_ok=True)
    supply = result['supply']
    arrays = dict(grid=model.grid, z=model.chain.z, P_z=model.chain.P,
                  policy=result['household']['policy'])
    if 'distribution' in supply:
        arrays['distribution'] = supply['distribution']
    np.savez(out / 'equilibrium.npz', **arrays)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2, default=list) + '\n')
    print(f'Saved {out}/summary.json and equilibrium.npz')


if __name__ == '__main__':
    main()
