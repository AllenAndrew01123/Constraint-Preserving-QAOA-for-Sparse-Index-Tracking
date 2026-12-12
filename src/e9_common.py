"""One yardstick for every method on the same 300 test problems: chance the best portfolio is seen within B tries.
A try = one measured shot (QAOA) or one portfolio scored (classical). QAOA angle training and CPLEX run time are not counted as tries."""
from runner import *; import classical as cl
BUD = (25, 50, 100, 200, 400)
NAMES = {"random": "Random guess", "pen_tuned": "Penalty QAOA", "xy_ring": "XY ring", "xy_complete": "XY complete", "greedy": "Greedy", "sa": "Simulated annealing", "ls": "Local search", "cplex": "CPLEX"}
class Stop(Exception): pass
class EvB(cl.Ev):
    """stops as soon as the optimum is scored or the budget runs out"""
    def __init__(self, inst, js, B): super().__init__(inst); self.js, self.B = js, B
    def J(self, x):
        v = super().J(x)
        if v <= self.js + 1e-9: raise Stop(True)
        if self.ne >= self.B: raise Stop(False)
        return v
def ls_first_hit(inst, js, B, rng):
    """restarted swap local search: evaluation index at which the optimum is first scored (inf if not within B)"""
    e = EvB(inst, js, B)
    try:
        while True:
            x = np.zeros(inst.n, int); x[rng.choice(inst.n, inst.k, replace=False)] = 1; cl.local_search(inst, x, e)
    except Stop as st: return e.ne if st.args[0] else np.inf
def one(a):
    n, k, s = a; inst = make(n, k, s); js = inst.Jfeas().min(); rng = np.random.default_rng([s, n, k, 99])
    h = np.array([ls_first_hit(inst, js, max(BUD), rng) for _ in range(500)])
    return [dict(n=n, k=k, seed=s, method="ls", B=b, hit=(h <= b).mean()) for b in BUD]
if __name__ == "__main__":
    inst = [(n, k, s) for n in KS for k in KS[n] for s in range(20)]
    with Pool(9) as P: rows = sum(P.map(one, inst, chunksize=2), [])
    c = pd.read_csv(ROOT / "results/e2_classical.csv"); q = pd.read_csv(ROOT / "results/e2_main.csv"); q = q[q.p == 3]; a = pd.read_csv(ROOT / "results/e0_audit.csv"); a = a[a.seed < 20]
    for b in BUD:
        for df, col in ((c[c.method == "random"], "method"), (q[q.method_name.isin(NAMES)], "method_name")):
            rows += [dict(n=r.n, k=r.k, seed=r.seed, method=getattr(r, col), B=b, hit=1 - (1 - r.p_opt) ** b) for r in df.itertuples()]
        rows += [dict(n=r.n, k=r.k, seed=r.seed, method="sa", B=b, hit=r.p_hit) for r in c[(c.method == "sa") & (c.budget == b)].itertuples()]
        rows += [dict(n=r.n, k=r.k, seed=r.seed, method="greedy", B=b, hit=r.p_hit if r.budget <= b else 0.0) for r in c[c.method == "greedy"].itertuples()]
        rows += [dict(n=r.n, k=r.k, seed=r.seed, method="cplex", B=b, hit=float(r.cplex_ok)) for r in a.itertuples()]
    d = pd.DataFrame(rows); d.to_csv(ROOT / "results/e9_common.csv", index=False)
    print("problems per method", d[d.B == 100].groupby("method").size().to_dict())
    for b in BUD: print("B", b, (100 * d[d.B == b].groupby("method").hit.mean()).round(1).reindex(NAMES).to_dict())
    print((100 * d[d.B == 100].pivot_table(index="method", columns=["n", "k"], values="hit")).round(0).astype(int).reindex(NAMES).to_string())
    print((100 * d[d.B == 100].pivot_table(index="method", columns="n", values="hit")).round(0).astype(int).reindex(NAMES).to_string())
    g = c[c.method == "greedy"]; print("greedy evals max", g.budget.max())
