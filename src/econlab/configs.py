"""Named Aiyagari configurations: each one states which method fills each plug-in slot.

    shocks         -> shocks.py         (given binary chain, tauchen, rouwenhorst)
    approximation  -> approximation.py  (linear, cubic, chebyshev)
    distribution   -> distribution.py   (iteration, panel)

Root-finding (bisection for the household and for market clearing) is the same in all.
"""
from .aiyagari import Aiyagari, BINARY_CHAIN
from .approximation import APPROXIMATIONS
from .distribution import DISTRIBUTIONS
from .shocks import SHOCKS

CONFIGS = {
    # The model note's baseline: two productivity states with a given transition matrix.
    'binary': dict(shocks='given', shock_parameters=dict(z=tuple(BINARY_CHAIN.z),
                                                         P=BINARY_CHAIN.P.tolist()),
                   approximation='linear', distribution='iteration',
                   asset_upper=60.0, nodes=500, capital_bracket=(6.0, 12.0)),
    # Log productivity follows an AR(1), discretized into seven states.
    'ar1': dict(shocks='rouwenhorst', shock_parameters=dict(rho=0.9, sigma=0.2, n=7),
                approximation='linear', distribution='iteration',
                asset_upper=300.0, nodes=600, capital_bracket=(6.0, 7.0)),
}


def build(name, **overrides):
    """Return (config, model, approximation, distribution) for a named config.

    Overrides replace entries of the config, e.g. build('ar1', shocks='tauchen').
    """
    config = {**CONFIGS[name], **overrides}
    parameters = dict(config['shock_parameters'])
    if config['shocks'] == 'given':
        chain = SHOCKS['given'](parameters['z'], parameters['P'])
    else:
        chain = SHOCKS[config['shocks']](**{k: parameters[k] for k in ('rho', 'sigma', 'n')})
    model = Aiyagari(chain=chain, asset_upper=config['asset_upper'], nodes=config['nodes'])
    approximation = APPROXIMATIONS[config['approximation']]()
    distribution = DISTRIBUTIONS[config['distribution']]()
    return config, model, approximation, distribution
