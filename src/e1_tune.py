"""Hyper-parameters chosen ONLY on tuning seeds 1000-1009 (never reused for evaluation)."""
from runner import *
B = dict(R=8, maxiter=120)
LAMS = (0.0, .03, .1, .2, .4, .7, 1.0, 2.0, 5.0, 20.0)
cfgs = [dict(kind="penalty", form=f, lam=l, **B) for f in ("raw", "excess") for l in LAMS] + [dict(kind="xy", mixer=m, **B) for m in ("line", "ring", "complete", "grover")]
if __name__ == "__main__":
    inst = [(n, k, s) for n in (8, 10, 12, 14) for k in KS[n] for s in range(1000, 1010)]
    d = pmap([(i, c, (1, 2, 3)) for i in inst for c in cfgs]); d.to_csv(ROOT / "results/e1_tune.csv", index=False)
    g = lambda x: np.exp(np.log(np.maximum(x, 1e-12)).mean())
    t = d.fillna({"form": "-", "mixer": "-", "lam": -1}).groupby(["kind", "mixer", "form", "lam", "p"]).agg(feas=("p_feas", "mean"), popt_g=("p_opt", g), enh=("enh", g), enh_cond=("enh_cond", g), gap_norm=("gap_norm", "median"), tts=("tts99", "median"), best64=("best64", "median"), nev=("nev", "mean"))
    print(t.round(4).to_string())
