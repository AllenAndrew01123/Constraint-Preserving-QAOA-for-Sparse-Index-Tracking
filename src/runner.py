"""One QAOA run = (instance, config) -> metrics row. Shared by every experiment."""
import os; os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
from instances import *; from qaoa import *; from sim import *
import pandas as pd, time
from multiprocessing import Pool

def provable(inst):
    """J >= 0 on every bitstring, so lam = J(any feasible x) guarantees a feasible ground state without knowing the optimum."""
    import classical as cl; return cl.local_search(inst, cl.greedy(inst)[0])[1]

def build(inst, cfg):
    if cfg["kind"] == "penalty":
        form = cfg.get("form", "raw")      # lam is in units of the feasible-set std of J; 'safe' = 1.1 x exact threshold
        lam = 1.1 * lambda_min(inst, form) if cfg["lam"] == "safe" else provable(inst) if cfg["lam"] == "provable" else cfg["lam"] * inst.Jfeas().std()
        return Penalty(inst.n, inst.diag(cfg.get("form", "raw"), lam))
    init = cfg.get("init", "dicke"); F = feasible_idx(inst.n, inst.k); Jf = inst.Jfeas()
    if init == "holdings": init = int(np.flatnonzero(F == (inst.h << np.arange(inst.n)).sum())[0])
    elif init == "random": init = int(np.random.default_rng([inst.seed, 5]).integers(len(F)))
    return XY(inst.n, inst.k, Jf, cfg.get("mixer", "ring"), init)

def run(inst, cfg, ps=(1, 2, 3), keep=False):
    """Depths are run in order so p warm-starts from p-1 (identical rule for every ansatz)."""
    a = build(inst, cfg); Jf = inst.Jfeas(); th = None; rows = []
    for p in ps:
        t = time.perf_counter()
        th, v, nev = optimise(a, p, R=cfg.get("R", 6), maxiter=cfg.get("maxiter", 80), seed=inst.seed, warm=th,
                              alpha=cfg.get("alpha", 1.0), shots=cfg.get("shots"), method=cfg.get("method", "COBYLA"))
        m = metrics(feas_probs(a, th, inst.n, inst.k), Jf, inst.n, inst.k)
        rows.append(dict(n=inst.n, k=inst.k, seed=inst.seed, p=p, **{c: cfg[c] for c in cfg}, nev=nev, sec=time.perf_counter() - t, train_obj=v, scale=a.scale,
                         **m, theta=" ".join(f"{x:.6f}" for x in th)))
    return rows

def job(a):
    (n, k, s), cfg, ps = a[:3]; kw = a[3] if len(a) > 3 else {}
    return run(make(n, k, s, **kw), cfg, ps)

def pmap(jobs, procs=9):
    jobs = sorted(jobs, key=lambda j: -j[0][0]); out = []
    with Pool(procs) as P:
        for r in P.imap_unordered(job, jobs, chunksize=1): out += r
    return pd.DataFrame(out)
