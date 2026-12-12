"""Does in-sample optimality matter in 2025? Best-of-S samples from each method, scored on the hold-out year."""
from runner import *
from scipy.stats import spearmanr
def one(a):
    (n, k, s), g = a; inst = make(n, k, s); F = feasible_idx(n, k); X = bits(n)[F].astype(float); Jf = inst.Jfeas(); N = len(F)
    ins = np.sqrt(252 * ((inst.R @ X.T / k - inst.I[:, None]) ** 2).mean(0)); oos = np.sqrt(252 * ((inst.Rt @ X.T / k - inst.It[:, None]) ** 2).mean(0))
    o = Jf.argmin(); rng = np.random.default_rng([s, 3]); sp = spearmanr(ins, oos)[0]
    rk = lambda i: (oos < oos[i] - 1e-12).mean()
    h = int(np.flatnonzero(F == (inst.h << np.arange(n)).sum())[0])
    rows = [dict(method="optimal", ins=ins[o], oos=oos[o], oos_pct=rk(o)), dict(method="holdings", ins=ins[h], oos=oos[h], oos_pct=rk(h)), dict(method="random_mean", ins=ins.mean(), oos=oos.mean(), oos_pct=.5), dict(method="oos_oracle", ins=ins[oos.argmin()], oos=oos.min(), oos_pct=0.)]
    P = {"random": np.full(N, 1 / N)}
    for m, cfg, th in g: P[m] = feas_probs(build(inst, cfg), th, n, k)
    for m, pf in P.items():
        for S in (16, 256):
            r = []
            for _ in range(50):
                c = rng.multinomial(S, np.r_[pf, max(0, 1 - pf.sum())] / max(1, pf.sum())); hit = np.flatnonzero(c[:-1])
                if len(hit): r.append(hit[Jf[hit].argmin()])
            if r: rows.append(dict(method=f"{m}@{S}", ins=ins[r].mean(), oos=oos[r].mean(), oos_pct=np.mean([rk(i) for i in r])))
    return [dict(n=n, k=k, seed=s, rho=sp, **x) for x in rows]
if __name__ == "__main__":
    from e2_main import M
    d = pd.read_csv(ROOT / "results/e2_main.csv"); d = d[d.p == 3]
    J = [(key, [(r.method_name, M[r.method_name], np.array([float(x) for x in r.theta.split()])) for r in g.itertuples()]) for key, g in d.groupby(["n", "k", "seed"])]
    with Pool(9) as P: e = pd.DataFrame(sum(P.map(one, J, chunksize=2), []))
    e.to_csv(ROOT / "results/e8_oos.csv", index=False); print(e.groupby("method")[["ins", "oos", "oos_pct"]].mean().round(3).to_string()); print("median in/out Spearman", e.rho.median())
