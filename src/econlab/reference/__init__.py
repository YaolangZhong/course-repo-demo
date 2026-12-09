"""Independent reference solution for the Aiyagari model (binary and ar1 configurations).

    configs.py         parameters and the two configurations
    shocks.py          productivity chains: binary and Rouwenhorst
    aiyagari.py        model: grid, firm prices, Euler gap, household solution
    time_iteration.py  algorithm: vectorized bisection and time iteration
    distribution.py    stationary distribution by distribution iteration
    equilibrium.py     aggregate solver: bisection on K for market clearing
    run_aiyagari.py    entry point: python -m econlab.reference.run_aiyagari [binary|ar1]
"""
