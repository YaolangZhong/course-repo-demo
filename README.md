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

## Machine learning notebooks

`ml/` holds twelve short PyTorch notebooks. They follow one recipe: choose the data, the model, the loss
and the training method. Work through them in order. Each one runs on its own, ends with two exercises
with folded answers, and keeps its plotting functions in separate cells that can stay folded.

| Notebook | Topics | Open |
| --- | --- | --- |
| **1. Supervised learning** | | |
| [1.1 Linear Regression](ml/1_supervised/1.1_linear_regression.ipynb) | Training loop, gradient descent, learning rate | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/1_supervised/1.1_linear_regression.ipynb) |
| [1.2 Logistic Regression](ml/1_supervised/1.2_logistic_regression.ipynb) | Log loss, decision threshold, confusion matrix | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/1_supervised/1.2_logistic_regression.ipynb) |
| [1.3 Hinge Features and Overfitting](ml/1_supervised/1.3_hinge_features.ipynb) | Overfitting, bias and variance, four-fold cross-validation | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/1_supervised/1.3_hinge_features.ipynb) |
| [1.4 Ridge and Lasso](ml/1_supervised/1.4_ridge_lasso.ipynb) | Penalties, choice of the penalty, coefficient paths | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/1_supervised/1.4_ridge_lasso.ipynb) |
| [1.5 A First Neural Network](ml/1_supervised/1.5_neural_network.ipynb) | Hidden neurons, learned kinks, activations, depth | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/1_supervised/1.5_neural_network.ipynb) |
| [1.6 Backpropagation](ml/1_supervised/1.6_backpropagation.ipynb) | Chain rule by hand, checked against PyTorch | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/1_supervised/1.6_backpropagation.ipynb) |
| [1.7 Minibatches and Optimizers](ml/1_supervised/1.7_minibatch_and_optimizers.ipynb) | Minibatch SGD, momentum, Adam, input scaling, starting weights | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/1_supervised/1.7_minibatch_and_optimizers.ipynb) |
| [1.8 Controlling Overfitting](ml/1_supervised/1.8_controlling_overfitting.ipynb) | Smaller networks, weight decay, early stopping, dropout | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/1_supervised/1.8_controlling_overfitting.ipynb) |
| [1.9 Recognizing Handwritten Digits](ml/1_supervised/1.9_handwritten_digits.ipynb) | MNIST images, softmax, linear classifier and network | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/1_supervised/1.9_handwritten_digits.ipynb) |
| **2. Unsupervised learning** | | |
| [2.1 K-Means Clustering](ml/2_unsupervised/2.1_kmeans.ipynb) | Groups of workers and of digit images | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/2_unsupervised/2.1_kmeans.ipynb) |
| [2.2 Principal Component Analysis](ml/2_unsupervised/2.2_pca.ipynb) | One index from two features, compressed images | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/2_unsupervised/2.2_pca.ipynb) |
| [2.3 Kernel Density Estimation](ml/2_unsupervised/2.3_kernel_density.ipynb) | Density of schooling, choice of the bandwidth | [Colab](https://colab.research.google.com/github/YaolangZhong/course-repo-demo/blob/main/ml/2_unsupervised/2.3_kernel_density.ipynb) |

Colab needs no installation. To run them locally, finish the setup below and start `jupyter lab`, or open a
notebook in VS Code and select the project environment as its kernel. The digit notebooks download MNIST
once into a local `data/` folder.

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

The requirements include PyTorch for the notebooks, so the first installation downloads several hundred MB.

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
| `ml/` | Machine learning notebooks |
| `src/econlab/` | Code built from the prompts |
| `src/econlab/reference/` | Independent Aiyagari reference solution |
| `tests/` | Analytical and project checks |
| `results/` | Generated outputs, ignored by Git |
| `AGENTS.md` | Instructions for coding agents |
