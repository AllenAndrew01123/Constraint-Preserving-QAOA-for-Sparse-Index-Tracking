"""Fixed angles: pick one donor angle set on tuning seeds (n<=12), apply it untrained to every test instance, n up to 20."""
from runner import *; import sys
CF = {"pen_tuned": dict(kind="penalty", lam=.1), "pen_safe": dict(kind="penalty", lam="safe"), "xy_ring": dict(kind="xy", mixer="ring"), "xy_complete": dict(kind="xy", mixer="complete")}
TUNE = [(n, k, s) for n in (8, 10, 12) for k in KS[n] for s in range(1000, 1006)]
BIG = {18: (4, 6, 9), 20: (5, 7)}
def donors(a): m, i = a; return [(m, r["p"], [float(x) for x in r["theta"].split()]) for r in run(make(*i), dict(R=8, maxiter=120, **CF[m]), (1, 2, 3))]
def score(a): m, i, ths = a; an = build(make(*i), CF[m]); return [an.probs(np.array(t)) @ an.dn for t in ths]
def apply(a):
    m, i, best = a; inst = make(*i); an = build(inst, CF[m]); Jf = inst.Jfeas()
    return [dict(n=inst.n, k=inst.k, seed=inst.seed, method_name=m, p=p, mode="transfer", nev=0, **metrics(feas_probs(an, np.array(t), inst.n, inst.k), Jf, inst.n, inst.k)) for p, t in best.items()]
def trained(a):
    (n, k, s), m = a; return [dict(method_name=m, mode="trained", **{q: v for q, v in r.items()}) for r in run(make(n, k, s), dict(R=4, maxiter=80, **CF[m]), (1, 2, 3))]
if __name__ == "__main__":
    with Pool(9) as P:
        D = sum(P.map(donors, [(m, i) for m in CF for i in TUNE], chunksize=1), []); best = {m: {} for m in CF}
        for m in CF:
            for p in (1, 2, 3):
                ths = [t for a, q, t in D if a == m and q == p]; S = np.array(P.map(score, [(m, i, ths) for i in TUNE])).mean(0); best[m][p] = ths[int(S.argmin())]; print(m, p, np.round(best[m][p], 3), S.min())
        rows = sum(P.map(apply, [(m, (n, k, s), best[m]) for m in CF for n in KS for k in KS[n] for s in range(20)], chunksize=4), [])
    with Pool(5, maxtasksperchild=6) as P:
        big = [(n, k, s) for n in BIG for k in BIG[n] for s in range(8)][::-1]
        rows += sum(P.map(apply, [(m, i, best[m]) for m in CF for i in big], chunksize=1), [])
        pd.DataFrame(rows).to_csv(ROOT / "results/e4_transfer.csv", index=False)
        rows += sum(P.map(trained, [(i, m) for i in big for m in ("pen_tuned", "xy_ring", "xy_complete") if i[2] < 5], chunksize=1), [])
    pd.DataFrame(rows).to_csv(ROOT / "results/e4_transfer.csv", index=False)
