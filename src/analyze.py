"""All headline numbers, with bootstrap CIs and paired tests -> results/summary.txt"""
import numpy as np, pandas as pd, sys
from scipy.stats import wilcoxon
from instances import ROOT
R = ROOT / "results"; rng = np.random.default_rng(0); out = open(R / "summary.txt", "w")
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.write(s + "\n")
def gm(x): return float(np.exp(np.log(np.maximum(x, 1e-15)).mean()))
def ci(x, f=gm, B=2000): x = np.asarray(x); b = [f(x[rng.integers(0, len(x), len(x))]) for _ in range(B)]; return np.percentile(b, [2.5, 97.5])
def holm(ps): o = np.argsort(ps); a = np.empty(len(ps)); m = 0; [a.__setitem__(i, m := max(m, min(1, ps[i] * (len(ps) - r)))) for r, i in enumerate(o)]; return a
ORD = ["pen_provable", "pen_safe", "pen_tuned", "xy_ring", "xy_complete"]
d = pd.read_csv(R / "e2_main.csv"); key = ["n", "k", "seed"]
P("== E2 main:", d.groupby(key).ngroups, "test instances ==")
for p in (1, 2, 3):
    for m in [x for x in ORD if x in set(d.method_name)]:
        g = d[(d.p == p) & (d.method_name == m)]; l, h = ci(g.enh)
        P(f"p={p} {m:13s} P_feas {g.p_feas.mean():.3f} | P_opt/random {gm(g.enh):6.2f} [{l:.2f},{h:.2f}] | given feasible {gm(g.enh_cond):6.2f} | gap_norm {g.gap_norm.median():.3f} | TTS99 med {g.tts99.median():8.0f} | beats random on {100*(g.enh>1).mean():.0f}% | best64 gap {100*g.best64.median():.2f}% | evals {g.nev.mean():.0f}")
tests = []
for p in (1, 2, 3):
    W = d[d.p == p].pivot(index=key, columns="method_name", values="p_opt"); C = d[d.p == p].pivot(index=key, columns="method_name", values="enh_cond")
    for a, b in (("xy_complete", "pen_tuned"), ("xy_ring", "pen_tuned"), ("xy_complete", "xy_ring"), ("xy_complete", "pen_safe"), ("pen_tuned", "pen_safe")):
        tests += [(p, a, b, "P_opt", gm(W[a] / W[b]), (W[a] > W[b]).mean(), wilcoxon(np.log(W[a] / W[b])).pvalue), (p, a, b, "P_opt|feas", gm(C[a] / C[b]), (C[a] > C[b]).mean(), wilcoxon(np.log(C[a] / C[b])).pvalue)]
ad = holm(np.array([t[-1] for t in tests]))
for t, q in zip(tests, ad): P(f"p={t[0]} {t[1]} / {t[2]:10s} {t[3]:10s} ratio {t[4]:7.2f}  wins {100*t[5]:.0f}%  Holm p={q:.1e}")
P("\n== log-decomposition of XY-complete advantage over pen_tuned: share from feasibility vs from optimising better ==")
for p in (1, 2, 3):
    a, b = [d[(d.p == p) & (d.method_name == m)].set_index(key).sort_index() for m in ("xy_complete", "pen_tuned")]
    f, o = np.log(a.p_feas / b.p_feas).mean(), np.log(a.p_opt_cond / b.p_opt_cond).mean(); P(f"p={p} feasibility x{np.exp(f):.2f}  quality x{np.exp(o):.2f}  share feasibility {100*f/(f+o):.0f}%")
c = pd.read_csv(R / "e2_classical.csv"); P("\n== Scaling: TTS99 ~ N^a, N=C(n,k); (QAOA counted in final-circuit shots only, training excluded) ==")
c["tag"] = c.method + c.budget.fillna(0).astype(int).astype(str).where(c.method == "sa", "")
def fit(x, y): x, y = np.log(x), np.log(y); i = np.isfinite(y); return np.polyfit(x[i], y[i], 1)
def ft(g): N, t = g.N.to_numpy(float), g.t.to_numpy(float); a = fit(N, t); bs = [fit(N[j], t[j])[0] for j in (rng.integers(0, len(N), len(N)) for _ in range(500))]; return a[0], *np.percentile(bs, [2.5, 97.5]), np.median(t)
N = c.drop_duplicates(key).set_index(key).N; dd = d.join(N.rename("N"), on=key)
for m in ORD:
    for p in (1, 3):
        g = dd[(dd.method_name == m) & (dd.p == p)].assign(t=lambda x: x.tts99)
        if len(g): P(f"{m:13s} p={p} exponent %.2f [%.2f,%.2f]  median %.0f" % ft(g))
for t in ["random", "ls"] + sorted(x for x in c.tag.unique() if x.startswith("sa")): P(f"{t:13s}     exponent %.2f [%.2f,%.2f]  median %.0f (objective evaluations)" % ft(c[c.tag == t].assign(t=lambda x: x.tts)))
g = c[c.method == "greedy"]; P(f"greedy optimal on {100*g.p_hit.mean():.0f}% ; median evals {g.budget.median():.0f}; worst gap {100*g.gap.max():.0f}%")
P("\nTraining cost: median evals", d.groupby("p").nev.median().to_dict(), "x 1024 shots vs largest feasible set", int(N.max()))
out.close()
