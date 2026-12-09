"""Model parameters and the two configurations of notes/models/aiyagari.md."""

# Technology and preferences, the same in both configurations
A = 1.0        # total factor productivity
ALPHA = 0.36   # capital share
BETA = 0.96    # discount factor
DELTA = 0.08   # depreciation rate

CONFIGS = {
    # Two productivity states with a given transition matrix
    'binary': dict(shocks='binary',
                   asset_upper=60.0, nodes=500, capital_bracket=(6.0, 12.0)),
    # log z' = rho log z + eps, discretized by Rouwenhorst into J states
    'ar1': dict(shocks='rouwenhorst', rho=0.9, sigma=0.2, J=7,
                asset_upper=300.0, nodes=600, capital_bracket=(6.0, 7.0)),
}
