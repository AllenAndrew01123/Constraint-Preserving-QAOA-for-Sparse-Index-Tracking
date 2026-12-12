"""Outer loop + metrics. Both ansatze go through exactly the same code path and budget."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import comb
from instances import feasible_idx
from sim import Penalty, XY

class Objective:
    """Mean or CVaR_alpha of the cost the circuit sees; counts evaluations and tracks the best angles seen."""
    def __init__(self, ans, alpha=1.0, shots=None, rng=None):
        self.a, self.alpha, self.shots, self.rng = ans, alpha, shots, rng
        self.nev = 0; self.best = (np.inf, None); self.order = np.argsort(ans.dn) if alpha < 1 else None
    def __call__(self, th):
        self.nev += 1; P = self.a.probs(th)
        if self.shots: P = self.rng.multinomial(self.shots, P / P.sum()) / self.shots
        if self.alpha < 1:
            q = P[self.order]; c = np.minimum(np.cumsum(q), self.alpha); w = np.diff(c, prepend=0.0)
            v = w @ self.a.dn[self.order] / self.alpha
        else: v = P @ self.a.dn
        if v < self.best[0]: self.best = (v, np.array(th))
        return v

def starts(p, R, rng, warm=None):
    """warm (padded p-1 optimum), two linear ramps, rest uniform random. gamma>0, beta<0 is the annealing sign."""
    S = []
    if warm is not None: q = len(warm) // 2; S.append(np.r_[warm[:q], 0.0, warm[q:], 0.0])
    s = (np.arange(p) + .5) / p
    for dt in (0.6, 1.0): S.append(np.r_[s * dt, -(1 - s) * dt])
    while len(S) < R: S.append(np.r_[rng.uniform(0, 3, p), rng.uniform(-np.pi / 2, np.pi / 2, p)])
    return S[:R]

def optimise(ans, p, R=8, maxiter=100, seed=0, warm=None, alpha=1.0, shots=None, method="COBYLA"):
    rng = np.random.default_rng([seed, p]); ob = Objective(ans, alpha, shots, rng)
    for s in starts(p, R, rng, warm):
        opt = {"maxiter": maxiter, "rhobeg": 0.3} if method == "COBYLA" else {"maxfev": maxiter}
        minimize(ob, s, method=method, options=opt)
    return ob.best[1], ob.best[0], ob.nev

def feas_probs(ans, th, n, k):
    P = ans.probs(th); return P if isinstance(ans, XY) else P[feasible_idx(n, k)]

SHOTS = (1, 4, 16, 64, 256, 1024)
def metrics(pf, Jf, n, k):
    """pf: probability of each feasible bitstring (sums to P_feas), Jf: true objective there. All values exact."""
    o = np.argsort(Jf); J, q = Jf[o], pf[o]; Js, Jm, Jw = J[0], J.mean(), J[-1]
    pfeas = q.sum(); popt = q[J <= Js + 1e-9].sum(); ej = q @ J / pfeas; F = np.cumsum(q)
    out = dict(p_feas=pfeas, p_opt=popt, p_opt_cond=popt / pfeas, enh_cond=popt / pfeas * comb(n, k),
               enh=popt * comb(n, k), e_j=ej, gap_rel=(ej - Js) / Js, gap_norm=(ej - Js) / (Jm - Js),
               tts99=max(1.0, np.log(.01) / np.log1p(-min(popt, 1 - 1e-15))) if popt > 0 else np.inf)
    for S in SHOTS:            # E[best of S shots]; no feasible shot -> charged the worst feasible value
        surv = (1 - np.clip(np.r_[0, F], 0, 1)) ** S; w = surv[:-1] - surv[1:]
        e = w @ J + surv[-1] * Jw
        out[f"best{S}"] = (e - Js) / Js; out[f"hit{S}"] = 1 - (1 - popt) ** S
    return out
