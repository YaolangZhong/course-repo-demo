"""Root finding by bisection, for many independent equations at once."""
import numpy as np


def bisect(f, lo, hi, tol=1e-10):
    """Roots of an increasing f with f(lo) <= 0 <= f(hi), elementwise for arrays lo, hi."""
    lo, hi = lo.copy(), hi.copy()
    while np.max(hi - lo) > tol:
        mid = (lo + hi) / 2
        root_below = f(mid) >= 0                         # the root lies below mid
        hi = np.where(root_below, mid, hi)
        lo = np.where(root_below, lo, mid)
    return (lo + hi) / 2
