"""Solve the Aiyagari stationary equilibrium for one configuration.

    python -m econlab.reference.run_aiyagari          # binary, about 10 s
    python -m econlab.reference.run_aiyagari ar1      # AR(1), about 1 min
"""
import sys

from .aiyagari import build_model
from .equilibrium import goods_market_residual, solve_equilibrium


def main(name='binary'):
    print(f'Aiyagari equilibrium, configuration {name}')
    model = build_model(name)
    result = solve_equilibrium(model)
    print(f"K = {result['K']:.6f}, r = {result['r']:.6f}, w = {result['w']:.6f}")
    print(f"capital market residual G = {result['G']:.2e}, "
          f"goods market residual C + delta K - Y = {goods_market_residual(model, result):.2e}")
    return model, result


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'binary')
