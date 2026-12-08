# Computational Economics Lab

A cumulative project for solving dynamic economic models numerically with the
help of a coding agent. Each model is specified in mathematical notes, implemented in
reference code and verified against independent checks. Later models reuse the code
written for earlier ones.

- **McCall job search:** a finite Markov decision process solved by value function
  iteration (VFI), policy function iteration (PFI) and generalized policy iteration
  (GPI/MPI), with the three methods checked against each other.
  Notes: [model](notes/models/mccall.md), [algorithm](notes/algorithms/finite_mdp.md).
- **Representative-agent growth:** a deterministic consumption–saving economy solved by
  time iteration on the Euler equation.
  Notes: [model](notes/models/representative_agent.md),
  [algorithm](notes/algorithms/time_iteration.md).
- **Aiyagari:** incomplete markets with idiosyncratic income risk and a borrowing
  constraint; household policies, the stationary distribution and market-clearing
  prices are solved as a stationary equilibrium.
  Notes: [model](notes/models/aiyagari.md),
  [algorithm](notes/algorithms/stationary_equilibrium.md).

The Aiyagari code is organized as plug-ins. A configuration names one method for each
slot, and the solver core depends on none of them:

| Slot | Methods | Notes |
| --- | --- | --- |
| Shock process | `given` (binary baseline), `tauchen`, `rouwenhorst` | [shock discretization](notes/algorithms/shock_discretization.md) |
| Function approximation | `linear`, `cubic`, `chebyshev` | [function approximation](notes/algorithms/function_approximation.md) |
| Stationary distribution | `iteration`, `panel` (Monte Carlo) | [stationary equilibrium](notes/algorithms/stationary_equilibrium.md), [simulation](notes/algorithms/simulation.md) |

Two configurations are defined in [`configs.py`](src/econlab/configs.py): `binary`, the
two-state baseline, and `ar1`, an AR(1) for log productivity discretized into seven
states. Root-finding is bisection in both.

## Setup

Python 3.9–3.12:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip==25.2
python -m pip install -r requirements.txt
python -m pip install --no-build-isolation --no-deps -e .
python -m econlab.run_mccall
python -m unittest discover -s tests -v
```

Run the models:

```sh
python -m econlab.run_growth
python -m econlab.run_aiyagari                    # binary baseline, about 20 s
python -m econlab.run_aiyagari --config ar1       # AR(1), about 2 min
python -m econlab.run_aiyagari --config ar1 --shocks tauchen --distribution panel
python -m econlab.compare_aiyagari                # swap one plug-in at a time
```

On Windows activate with `.venv\Scripts\Activate.ps1`.

## Working with it

Read the notes first, then the reference code that implements them. The tasks in
`prompts/` are being revised to reproduce and extend this code. Give the agent one
prompt at a time, inspect its diff, run its commands, and commit in small steps.
Submit a commit SHA or tag.

## Layout

| Path | Purpose |
| --- | --- |
| `notes/models/` | Economic assumptions and equations |
| `notes/algorithms/` | Numerical procedures and accuracy criteria |
| `prompts/` | Implementation tasks for an LLM |
| `src/econlab/` | Reference code: models, solvers, plug-ins, configurations and run scripts |
| `tests/` | Analytical and project checks |
| `results/` | Generated outputs, ignored by Git |
| `AGENTS.md` | Instructions for coding agents |
