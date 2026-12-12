"""Where does the exact solver start to hurt? Constraint vs penalty vs linearised CPLEX, n up to 80, single thread."""
from runner import *; import classical as cl, sys
TL = 60
def one(a):
    n, k, s = a; inst = make(n, k, s); out = []; cl.cplex_solve(make(8, 2, 0)); rng = np.random.default_rng([s, 9])
    t = time.perf_counter(); xg, jg, _ = cl.greedy(inst); tg = time.perf_counter() - t; xl, jl, _ = cl.local_search(inst, xg); tl = time.perf_counter() - t
    t = time.perf_counter(); r = [cl.sa(inst, 4000, rng)[1] for _ in range(3)]; ts = time.perf_counter() - t
    rows = dict(n=n, k=k, seed=s)
    for md in ("constraint", "penalty", "milp"):
        try: q = cl.cplex_solve(inst, md, lam=jl, tlim=TL)     # lam = J(greedy+LS) is provably sufficient because J >= 0 everywhere
        except Exception as e:                                 # free CPLEX edition: at most 1000 variables / 1000 constraints
            out.append(dict(**rows, method="cplex_" + md, status="SIZE LIMIT" if "1016" in str(e) or "size limit" in str(e).lower() else "ERROR " + str(e)[:80])); continue
        x = q["x"]; out.append(dict(**rows, method="cplex_" + md, time=q["time"], obj=inst.J(x)[0] if x.sum() == k else np.nan, nodes=q["nodes"], gap=q["gap"], status=q["status"]))
    rel = cl.cplex_solve(inst, relax=True)
    for m, t, o in (("greedy", tg, jg), ("greedy_ls", tl, jl), ("sa", ts, min(r)), ("relax", rel["time"], rel["obj"])): out.append(dict(**rows, method=m, time=t, obj=o))
    return out
if __name__ == "__main__":
    J = [(n, n // 4, s) for n in (16, 20, 28, 36, 44, 52, 60, 70, 80, 90) for s in range(5)]
    d = []
    with Pool(4) as P:
        for r in P.imap_unordered(one, J, chunksize=1): d += r; pd.DataFrame(d).to_csv(ROOT / "results/e7_cplex.csv", index=False)
    d = pd.DataFrame(d); c = d[d.method.str.startswith("cplex")]
    print(c.assign(solved=c.time < TL - 1).groupby(["n", "method"]).agg(t=("time", "median"), nodes=("nodes", "median"), gap=("gap", "median"), solved=("solved", "mean")).unstack().round(3).to_string())
    d = pd.read_csv(ROOT / "results/e7_cplex.csv"); d["g"] = d.obj / d[d.method != "relax"].groupby(["n", "seed"]).obj.transform("min") - 1
    print(d.groupby(["n", "method"]).g.median().unstack().round(4).to_string())
