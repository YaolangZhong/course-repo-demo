"""Swap one plug-in at a time in the AR(1) configuration: python -m econlab.compare_aiyagari.

Each row changes exactly one method relative to the first row, so differences in K and
in the errors are attributable to that method. A method that fails, such as a cubic
spline overshooting below the borrowing limit, is reported rather than patched.
Takes several minutes.
"""
import json
from pathlib import Path

from .run_aiyagari import run

VARIANTS = (
    ('baseline: rouwenhorst, linear, iteration', {}),
    ('shocks: tauchen', dict(shocks='tauchen')),
    ('approximation: cubic', dict(approximation='cubic')),
    ('distribution: panel', dict(distribution='panel')),
)


def main():
    rows = []
    for label, overrides in VARIANTS:
        try:
            summary = run('ar1', quiet=True, **overrides)[0]
        except (ValueError, RuntimeError) as failure:   # a method can fail; report why
            rows.append(dict(variant=label, failure=str(failure)))
            print(f'{label:42s} FAILED: {failure}')
            continue
        h = summary['household']
        rows.append(dict(variant=label, K=summary['K'], r=summary['r'],
                         log_z_std=summary['shocks']['std'],
                         log_z_autocorrelation=summary['shocks']['autocorrelation'],
                         euler_error_off_grid=h['max_euler_error'],
                         euler_error_ergodic=summary['ergodic_euler_error'],
                         assets_999_quantile=summary['assets_999_quantile'],
                         seconds=summary['seconds']))
        print(f"{label:42s} K={summary['K']:.4f} r={summary['r']:.5f} "
              f"std(log z)={summary['shocks']['std']:.3f} "
              f"Euler off grid={h['max_euler_error']:.1e} "
              f"ergodic={summary['ergodic_euler_error']:.1e} ({summary['seconds']:.0f}s)")
    out = Path('results/aiyagari')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'comparison.json').write_text(json.dumps(rows, indent=2) + '\n')
    print('Saved results/aiyagari/comparison.json')


if __name__ == '__main__':
    main()
