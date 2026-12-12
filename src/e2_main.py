"""Main comparison on test seeds 0-19 + classical heuristics under the same accounting."""
from runner import *; import classical as cl
B = dict(R=8, maxiter=120)
M = {"pen_safe": dict(kind="penalty", lam="safe", **B), "pen_tuned": dict(kind="penalty", lam=0.1, **B),
     "xy_ring": dict(kind="xy", mixer="ring", **B), "xy_complete": dict(kind="xy", mixer="complete", **B)}
SA_B = (25, 50, 100, 200, 400)
def classical(a):
    n, k, s = a; inst = make(n, k, s); Jf = inst.Jfeas(); js = Jf.min(); N = len(Jf); rng = np.random.default_rng([s, 77]); rows = []
    u = metrics(np.full(N, 1 / N), Jf, n, k); rows.append(dict(method="random", tts=u["tts99"], **u))
    for b in SA_B:
        v = np.array([cl.sa(inst, b, rng)[1] for _ in range(200)]); p = min(max((v <= js + 1e-9).mean(), 1e-3), .9999)
        rows.append(dict(method="sa", budget=b, p_hit=p, tts=b * max(1, np.log(.01) / np.log(1 - p)), gap=(v.mean() - js) / js))
    r = [];
    for _ in range(200):
        x = np.zeros(n, int); x[rng.choice(n, k, replace=False)] = 1; e = cl.Ev(inst); _, f, ne = cl.local_search(inst, x, e); r.append((f <= js + 1e-9, ne))
    p = min(np.mean([i[0] for i in r]), .9999); c = np.mean([i[1] for i in r]); rows.append(dict(method="ls", p_hit=p, budget=c, tts=c * max(1, np.log(.01) / np.log(1 - p))))
    xg, jg, ne = cl.greedy(inst); rows.append(dict(method="greedy", gap=(jg - js) / js, budget=ne, p_hit=float(jg <= js + 1e-9)))
    return [dict(n=n, k=k, seed=s, N=N, **x) for x in rows]
if __name__ == "__main__":
    inst = [(n, k, s) for n in KS for k in KS[n] for s in range(20)]
    with Pool(9) as P: pd.DataFrame(sum(P.map(classical, inst, chunksize=2), [])).to_csv(ROOT / "results/e2_classical.csv", index=False)
    d = pmap([(i, dict(method_name=m, **c), (1, 2, 3)) for i in inst for m, c in M.items()]); d.to_csv(ROOT / "results/e2_main.csv", index=False)
