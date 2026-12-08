# Expectations over shocks and Markov-chain discretization

Implemented in [`shocks.py`](../../src/econlab/shocks.py). The household solver only
uses the resulting chain $(z_j,P_z)$; see the [Aiyagari model](../models/aiyagari.md).

## 1. Expectations are weighted sums over shock realizations

Given the state $(k,z)$ and saving $k'$, only next period's shock $z'$ is unknown. The
Bellman and Euler equations contain expectations of the form $\mathbb E[g(z')\mid z]$:
$g(z')=V(k',z')$ or $g(z')=u'(c_\sigma(k',z'))$. With shock values $z_1,\ldots,z_J$ and
transition matrix $P_z$, the expectation weights each realization by its probability,

$$
\mathbb E[g(z')\mid z_j]=\sum_{j'}P_z(z_{j'}\mid z_j)\,g(z_{j'}),
$$

and this sum is exact. In code it is row $j$ of `P_z` times the vector of $g(z_{j'})$.

## 2. Continuous shocks

Let $y=\log z$ follow an AR(1), $y'=\rho y+\varepsilon'$ with
$\varepsilon'\sim N(0,\sigma^2)$ i.i.d. and $0\le\rho<1$. All randomness lies in the
innovation, and the expectation weights each innovation by its density $\phi$:

$$
\mathbb E[g(z')\mid z]=\int g\big(z^\rho e^{\varepsilon}\big)\phi(\varepsilon)\,d\varepsilon.
$$

A finite sum generally only approximates this integral. There are two routes.

- **Approximate the integral:** keep $z$ continuous and choose innovation nodes
  $\varepsilon_i$ with weights $\omega_i$ summing to one:
  $\mathbb E[g(z')\mid z]\approx\sum_i\omega_i g(z^\rho e^{\varepsilon_i})$. The function
  $g$ is then needed at off-grid shocks.
- **Approximate the process:** replace the AR(1) by a finite chain $(z_j,P_z)$. The
  weights are the rows of $P_z$ and next period's shock stays on the grid. This is
  what the household solver uses.

### Gauss–Hermite quadrature

Take nodes $x_i$ and weights $w_i$ of the rule $\int f(x)e^{-x^2}dx\approx\sum_iw_if(x_i)$
and change variables: $\varepsilon_i=\sqrt2\,\sigma x_i$, $\omega_i=w_i/\sqrt\pi$. The
rule is exact when $\varepsilon\mapsto g(z^\rho e^\varepsilon)$ is a polynomial of
degree at most $2N-1$ and very accurate when it is smooth; kinks reduce its accuracy,
and $d$ shocks need $N^d$ nodes.

### Monte Carlo

Draw independent $\varepsilon_1,\ldots,\varepsilon_M$ and weight each by $1/M$. The
standard error is $\sqrt{\operatorname{Var}[g(z')\mid z]/M}$: random, with a rate that
does not depend on the number of shocks. Quadrature is usually far more efficient in
low dimension; sampling avoids the $N^d$ cost in high dimension. The
[simulation note](simulation.md) uses Monte Carlo for the population distribution.

## 3. Discretizing the AR(1)

Let $\sigma_y=\sigma/\sqrt{1-\rho^2}$ be the stationary standard deviation of $y$.
Each weight $P_z(z_{j'}\mid z_j)$ is the probability that the innovation sends $y'$
into the bin represented by $y_{j'}$.

**Tauchen (1986).** An even grid $y_1<\cdots<y_J$ on $[-m\sigma_y,m\sigma_y]$ with
spacing $h$ (default $m=3$). For interior bins

$$
P_z(z_{j'}\mid z_j)=\Phi\Big(\frac{y_{j'}+h/2-\rho y_j}{\sigma}\Big)-\Phi\Big(\frac{y_{j'}-h/2-\rho y_j}{\sigma}\Big),
$$

with lower limit $-\infty$ for $j'=1$ and upper limit $+\infty$ for $j'=J$, so each row
sums to one.

**Rouwenhorst (1995).** Start from the two-state matrix with staying probability
$p=(1+\rho)/2$. To go from $n-1$ to $n$ states, place the previous matrix in the four
overlapping $(n-1)\times(n-1)$ blocks of an $n\times n$ matrix with weights
$p,1-p,1-p,p$ (top-left, top-right, bottom-left, bottom-right) and halve the interior
rows, which received two copies. The grid is even on
$[-\sigma_y\sqrt{J-1},\sigma_y\sqrt{J-1}]$.

**Normalization.** Set $z_j=e^{y_j}/\sum_{j'}\pi_{j'}e^{y_{j'}}$, where $\pi$ is the
chain's stationary distribution, so effective labor $L=\sum_j\pi_jz_j=1$ for every
method and $N$.

## 4. Checks

1. Rows of $P_z$ are nonnegative and sum to one; $\pi=\pi P_z$.
2. **Moments.** Under $\pi$, compute the standard deviation and first-order
   autocorrelation of $\log z$. Rouwenhorst matches $\sigma_y$ and $\rho$ exactly for
   every $J$; Tauchen is close only with enough nodes, and with few nodes and $\rho$
   close to one it can distort both. Income risk drives precautionary saving, so a
   distorted chain changes the model's predictions, not only the numerics.
3. **One integral, two routes.** For $g(z')=e^{y'}$ the exact conditional mean is
   $e^{\rho y_j+\sigma^2/2}$. Compare it with Gauss–Hermite quadrature at the chain's
   grid points (approximate the integral) and with the chain's row expectation
   $\sum_{j'}P_z(z_{j'}\mid z_j)e^{y_{j'}}$ (approximate the process), using the
   unnormalized $y_j$.
