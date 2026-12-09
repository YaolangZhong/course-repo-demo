# Computational Economics Lab

A cumulative project for solving dynamic economic models numerically with the
help of a coding agent. Each model is specified in mathematical notes, implemented from
a prompt and verified against independent checks. Later models reuse the code written
for earlier ones.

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

An independent reference solution for the two Aiyagari configurations of the model
note, `binary` (two productivity states) and `ar1` (an AR(1) for log productivity,
Rouwenhorst with seven states), is in [`src/econlab/reference/`](src/econlab/reference/):

| File | Role |
| --- | --- |
| `configs.py` | Parameters and the two configurations |
| `shocks.py` | Productivity chains: binary and Rouwenhorst |
| `aiyagari.py` | Model setup: grid, firm prices, Euler gap |
| `bisection.py` | Root finding by bisection, for many equations at once |
| `time_iteration.py` | Household solution at fixed prices by time iteration |
| `distribution.py` | Stationary distribution by distribution iteration |
| `equilibrium.py` | Aggregate solver: bisection on $K$ for market clearing |
| `run_aiyagari.py` | Entry point |

The call chain, from the entry point down:

```text
run_aiyagari.main(name)
├─ aiyagari.build_model(name)                  configs + shocks -> grid, z, P_z, L
└─ equilibrium.solve_equilibrium(model)        bisection on K until |G(K)| < tol
   └─ equilibrium.capital_market(model, K)     G(K) = K^s(K) - K at one trial K
      ├─ aiyagari.prices(K, L)                 firms: r(K), w(K)
      ├─ time_iteration.solve_household(...)   saving policy sigma at (r, w)
      │  ├─ aiyagari.euler_gap(x, sigma_old)   Euler gap D at saving x
      │  └─ bisection.bisect(gap, lo, hi)      D = 0 at every state at once
      └─ distribution.stationary_distribution  d = d P^sigma  ->  K^s = sum k d
```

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

Run the Aiyagari reference solution:

```sh
python -m econlab.reference.run_aiyagari          # binary, about 10 s
python -m econlab.reference.run_aiyagari ar1      # AR(1), about 1 min
```

On Windows activate with `.venv\Scripts\Activate.ps1`.

## Working with it

Read the notes first. The tasks in `prompts/` build the models in `src/econlab/`;
the Aiyagari reference solution is there to compare against. Give the agent one
prompt at a time, inspect its diff, run its commands, and commit in small steps.
Submit a commit SHA or tag.

## Layout

| Path | Purpose |
| --- | --- |
| `notes/models/` | Economic assumptions and equations |
| `notes/algorithms/` | Numerical procedures and accuracy criteria |
| `prompts/` | Implementation tasks for an LLM |
| `src/econlab/` | Code built from the prompts |
| `src/econlab/reference/` | Independent Aiyagari reference solution |
| `tests/` | Analytical and project checks |
| `results/` | Generated outputs, ignored by Git |
| `AGENTS.md` | Instructions for coding agents |
