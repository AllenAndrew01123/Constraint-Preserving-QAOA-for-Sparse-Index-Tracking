"""Sparse index tracking with turnover -> QUBO instances built from frozen S&P 100 prices.

J(x) = 252*mean_t( (1/k sum_i x_i r_it - I_t)^2 )  +  kappa * (names replaced)/k        [%^2 / year]
subject to sum x = k.   Returns are in percent, so sqrt of the first term is annualised tracking error in %.

Two algebraically different QUBOs that agree on every feasible x (and nowhere else in general):
  'raw'    tracks sum x_i r_i / k against I
  'excess' uses r_i - I, valid because the weights sum to one when |x| = k
"""
from dataclasses import dataclass, field
from functools import lru_cache
import numpy as np, pandas as pd, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
PRIOR, TRAIN, TEST = ("2022-01-01", "2022-12-31"), ("2023-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31")
KAPPA = 10.0                      # %^2 per unit of one-way turnover; sensitivity swept in exp_kappa

@lru_cache(1)
def returns():
    px = pd.read_csv(ROOT / "data/prices.csv", index_col=0, parse_dates=True).drop(columns=["GOOG"])
    return px.pct_change().iloc[1:] * 100

def universe():
    return [c for c in returns().columns if c != "^OEX"]

@lru_cache(4)
def bits(n):
    """(2^n, n) 0/1 matrix; bit i of the integer index is x_i (same as Qiskit little-endian)."""
    return ((np.arange(1 << n)[:, None] >> np.arange(n)) & 1).astype(np.int8)

@lru_cache(64)
def feasible_idx(n, k):
    return np.flatnonzero(bits(n).sum(1) == k)

def te_quad(R, I, k):
    """A, b, c of 252*mean((R x/k - I)^2) = x'Ax + b'x + c"""
    T = len(I); s = 252 / T
    return s * R.T @ R / k**2, -2 * s * R.T @ I / k, s * I @ I

@dataclass
class Instance:
    n: int; k: int; seed: int; kappa: float; names: list; h: np.ndarray
    forms: dict = field(repr=False)             # 'raw'/'excess' -> (A, b, c)
    R: np.ndarray = field(repr=False); I: np.ndarray = field(repr=False)
    Rt: np.ndarray = field(repr=False); It: np.ndarray = field(repr=False)

    def J(self, X, form="raw"):
        A, b, c = self.forms[form]; X = np.atleast_2d(X).astype(float)
        return np.einsum("ij,ij->i", X @ A, X) + X @ b + c

    def diag(self, form="raw", lam=0.0):
        """Objective (plus cardinality penalty) on all 2^n bitstrings."""
        d = self.J(bits(self.n), form)
        return d + lam * (bits(self.n).sum(1) - self.k) ** 2 if lam else d

    def Jfeas(self):
        return self.J(bits(self.n)[feasible_idx(self.n, self.k)])

    def te_vol(self, x, oos=False):
        R, I = (self.Rt, self.It) if oos else (self.R, self.I)
        return np.sqrt(252 * np.mean((R @ x / self.k - I) ** 2))

def window(names, w):
    r = returns().loc[w[0]:w[1]]
    return r[names].to_numpy(), r["^OEX"].to_numpy()

def make(n, k, seed, kappa=KAPPA, holdings="prior"):
    rng = np.random.default_rng([n, k, seed])
    U = universe(); names = [U[i] for i in sorted(rng.choice(len(U), n, replace=False))]
    Rp, Ip = window(names, PRIOR); R, I = window(names, TRAIN); Rt, It = window(names, TEST)
    if holdings == "prior" and n <= 20:         # h = best tracker over 2022, i.e. what you would be holding
        A, b, c = te_quad(Rp, Ip, k); X = bits(n)[feasible_idx(n, k)].astype(float)
        h = X[np.argmin(np.einsum("ij,ij->i", X @ A, X) + X @ b)].astype(int)
    else:                                       # large n: greedy on 2022
        A, b, c = te_quad(Rp, Ip, k); h = np.zeros(n, int)
        for _ in range(k):
            cand = np.flatnonzero(h == 0); g = [2 * A[i] @ h + A[i, i] + b[i] for i in cand]; h[cand[int(np.argmin(g))]] = 1
    forms = {}
    for f, (RR, II) in {"raw": (R, I), "excess": (R - I[:, None], np.zeros_like(I))}.items():
        A, b, c = te_quad(RR, II, k)
        forms[f] = (A, b - kappa / k * h, c + kappa)   # turnover = (k - h.x)/k on the feasible set
    return Instance(n, k, seed, kappa, names, h, forms, R, I, Rt, It)

def to_ising(A, b, c):
    """x=(1-z)/2 -> h_i, J_ij (i<j), const"""
    n = len(b); off = A - np.diag(np.diag(A)); lin = b + np.diag(A)
    h = -lin / 2 - off.sum(1) / 2
    Jij = np.triu(off, 1) / 2
    return h, Jij, c + lin.sum() / 2 + off.sum() / 4

def penalised(A, b, c, k, lam):
    n = len(b)
    return A + lam * np.ones((n, n)), b - 2 * lam * k, c + lam * k**2

def lambda_min(inst, form):
    """Exact smallest penalty for which the ground state of J + lam(|x|-k)^2 is feasible."""
    d = inst.diag(form); w = bits(inst.n).sum(1); fs = d[w == inst.k].min()
    return max(0.0, max((fs - d[w == j].min()) / (j - inst.k) ** 2 for j in range(inst.n + 1) if j != inst.k))

KS = {8: (2, 3, 4), 10: (3, 4, 5), 12: (3, 4, 6), 14: (4, 5, 7), 16: (4, 6, 8)}   # ~n/4, middle, n/2
