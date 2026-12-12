"""Post-hoc follow-up to e4: the complete mixer has O(n) gates per qubit, so reuse beta*n instead of beta across sizes.
Rule and donor are fixed on tuning seeds (n<=12); test instances only ever see the final angles."""
from e4_transfer import *
CF = {"xy_complete": dict(kind="xy", mixer="complete")}
def resc(t, n0, n): t = np.array(t); p = len(t) // 2; return np.r_[t[:p], t[p:] * n0 / n]
def donors(a): m, i = a; return [(m, r["p"], i[0], [float(x) for x in r["theta"].split()]) for r in run(make(*i), dict(R=8, maxiter=120, **CF[m]), (1, 2, 3))]
def score(a): m, i, ds = a; an = build(make(*i), CF[m]); return [an.probs(resc(t, n0, i[0])) @ an.dn for n0, t in ds]
def apply(a):
    m, i, best = a; inst = make(*i); an = build(inst, CF[m]); Jf = inst.Jfeas()
    return [dict(n=inst.n, k=inst.k, seed=inst.seed, method_name=m, p=p, mode="transfer_rescaled", **metrics(feas_probs(an, resc(t, n0, inst.n), inst.n, inst.k), Jf, inst.n, inst.k)) for p, (n0, t) in best.items()]
if __name__ == "__main__":
    m = "xy_complete"; best = {}
    with Pool(9) as P:
        D = sum(P.map(donors, [(m, i) for i in TUNE], chunksize=1), [])
        for p in (1, 2, 3):
            ds = [(n0, t) for _, q, n0, t in D if q == p]; S = np.array(P.map(score, [(m, i, ds) for i in TUNE])).mean(0); best[p] = ds[int(S.argmin())]; print(p, best[p][0], np.round(best[p][1], 3), S.min())
        rows = sum(P.map(apply, [(m, (n, k, s), best) for n in KS for k in KS[n] for s in range(20)], chunksize=4), [])
    with Pool(5) as P: rows += sum(P.map(apply, [(m, (n, k, s), best) for n in BIG for k in BIG[n] for s in range(8)], chunksize=1), [])
    d = pd.DataFrame(rows); d.to_csv(ROOT / "results/e4b_rescaled.csv", index=False)
    print(d.groupby(["p", "n"]).enh.apply(lambda x: np.exp(np.log(x).mean())).unstack().round(2).to_string())
