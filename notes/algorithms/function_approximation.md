# Function approximation

Implemented in [`approximation.py`](../../src/econlab/approximation.py) and used by
[time iteration](time_iteration.md) for the old policy and by the
[simulation](simulation.md) for policy paths.

## 1. Functions off the grid

A policy or value function is stored at nodes $k_1<\cdots<k_N$ but is needed between
them: at chosen saving $k'$, at off-grid shocks, or at simulated states. Approximate it
by basis functions $\phi_j$ and coefficients $\theta_j$,

$$
\hat f(x;\theta)=\sum_{j=1}^N\theta_j\phi_j(x).
$$

For the Aiyagari policy, approximate in $k$ separately for each productivity $z_j$; the
code stores one column per $z_j$. Never evaluate outside $[k_1,k_N]$: an approximation
must not extrapolate, and an evaluation outside the grid is an error.

## 2. Methods

**Linear interpolation** (`linear`, the baseline). For $k_\ell\le x\le k_{\ell+1}$,

$$
\hat f(x)=(1-\lambda)f(k_\ell)+\lambda f(k_{\ell+1}),\qquad\lambda=\frac{x-k_\ell}{k_{\ell+1}-k_\ell}.
$$

It is local and shape-preserving: monotone or concave node values give a monotone or
concave $\hat f$. With spacing $h$ the error is $O(h^2)$ if $f''$ is bounded and
$O(h)$ across a kink.

**Natural cubic spline** (`cubic`). On each interval a cubic with continuous first and
second derivatives at the nodes and $\hat f''=0$ at both ends. The second derivatives
$M$ at the nodes solve a tridiagonal system that depends only on the grid,
$h_{i-1}M_{i-1}+2(h_{i-1}+h_i)M_i+h_iM_{i+1}=6\big[(f_{i+1}-f_i)/h_i-(f_i-f_{i-1})/h_{i-1}\big]$.
The error is $O(h^4)$ for smooth $f$, but the spline can overshoot near a kink. In
the Aiyagari model it can return saving below the borrowing limit just above the kink;
the code then stops with an out-of-grid error instead of clipping the value.

**Chebyshev polynomial** (`chebyshev`). Map $[k_1,k_N]$ to $[-1,1]$ and fit
$\sum_{j=0}^{p}\theta_jT_j$ by least squares on the grid, where $T_j$ are Chebyshev
polynomials of degree $p<N$. Very fast convergence for smooth functions; a kink spoils
accuracy over the whole domain.

## 3. Choosing a basis

- **Smoothness:** global polynomials win for smooth functions. The borrowing limit
  creates a kink in the Aiyagari saving policy where it starts to bind, which favors
  local bases.
- **Dimension:** a grid needs $N^d$ nodes for $d$ state variables; neural networks are
  used because their size need not grow this way.

## 4. Checks

1. Every method reproduces a linear function exactly (the spline and the polynomial of
   degree $p\ge1$ as well).
2. On a smooth function such as $\log x$, the maximum error falls with $N$, fastest for
   Chebyshev; on a kinked function such as $\max\{x-c,0\}$ the Chebyshev error spreads
   across the domain.
3. In the models, report Euler errors on nodes and interval midpoints for each method;
   at the nodes small errors can hold by construction.
