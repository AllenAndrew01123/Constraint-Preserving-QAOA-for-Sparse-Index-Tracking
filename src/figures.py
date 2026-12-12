import numpy as np, pandas as pd, matplotlib as mpl, matplotlib.pyplot as plt, sys
from instances import ROOT
R, F = ROOT / "results", ROOT / "figures"
INK, MUT, GRID = "#191919", "#666666", "#e6e6e6"
C = dict(xy_complete="#257de0", pen_tuned="#f47230", xy_ring="#00b894", pen_safe="#f2a600", pen_provable="#ee7fac", sa="#6a4ce2", random="#666666", xy_ring_holdings="#008a17")
L = dict(xy_complete="XY mixer, complete", xy_ring="XY mixer, ring", pen_tuned="Penalty, tuned λ", pen_safe="Penalty, exact-threshold λ", pen_provable="Penalty, provable λ", sa="Simulated annealing", random="Random feasible", xy_ring_holdings="XY ring, from current holdings")
MK = dict(xy_complete="o", pen_tuned="s", xy_ring="^", pen_safe="D", pen_provable="v", sa="P", random="", xy_ring_holdings="X")
mpl.rcParams.update({"font.family": "Helvetica Neue", "font.size": 11, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": MUT, "xtick.color": MUT, "ytick.color": MUT, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .7, "axes.axisbelow": True, "lines.linewidth": 2, "lines.markersize": 7, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left", "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 220, "savefig.bbox": "tight"})
gm = lambda x: np.exp(np.log(np.maximum(x, 1e-15)).mean()); rng = np.random.default_rng(1)
def ci(x, f=gm): x = np.asarray(x); return np.percentile([f(x[rng.integers(0, len(x), len(x))]) for _ in range(600)], [2.5, 97.5])
def line(ax, x, y, m, lo=None, hi=None, **k):
    ax.plot(x, y, color=C[m], marker=MK[m], label=k.pop("label", L[m]), mec="white", mew=1, ls=k.pop("ls", "--" if m == "random" else "-"), **k)
    if lo is not None: ax.fill_between(x, lo, hi, color=C[m], alpha=.13, lw=0)
def save(f, n): f.savefig(F / f"{n}.png"); plt.close(f); print(n)
ORD = ["xy_complete", "xy_ring", "pen_tuned", "pen_safe", "pen_provable"]
def main():
    d = pd.read_csv(R / "e2_main.csv"); f, A = plt.subplots(1, 3, figsize=(13.5, 4.1)); ps = [1, 2, 3]
    for ax, col, t in zip(A, ("p_feas", "enh_cond", "enh"), ("Feasible-shot rate", "Optimum rate among feasible shots, ÷ random", "Optimum rate over all shots, ÷ random")):
        for m in [m for m in ORD if m in set(d.method_name)]:
            g = [d[(d.method_name == m) & (d.p == p)][col] for p in ps]; fn = np.mean if col == "p_feas" else gm; c = np.array([ci(x, fn) for x in g]); line(ax, ps, [fn(x) for x in g], m, c[:, 0], c[:, 1])
        ax.set_xticks(ps); ax.set_xlabel("QAOA depth p"); ax.set_title(t, fontsize=11)
        if col != "p_feas": ax.set_yscale("log"); ax.axhline(1, color=MUT, ls="--", lw=1.2); ax.text(3, 1.03, "random feasible", ha="right", va="bottom", color=MUT, fontsize=9)
        else: ax.set_ylim(0, 1.05)
    f.tight_layout(); h, l = A[0].get_legend_handles_labels(); f.legend(h, l, ncol=5, loc="lower center", bbox_to_anchor=(.5, -.07), fontsize=10); save(f, "fig1_main")
def lam():
    d = pd.read_csv(R / "e1_tune.csv"); x = d[(d.kind == "penalty") & (d.p == 3)]; f, A = plt.subplots(1, 3, figsize=(13.5, 4.1)); xy = d[(d.mixer == "complete") & (d.p == 3)]
    a = pd.read_csv(R / "e0_audit.csv"); a = a[(a.seed >= 1000) & (a.n < 16)]
    for ax, col, t, fn in zip(A, ("p_feas", "enh_cond", "enh"), ("Feasible-shot rate", "Optimum rate among feasible shots, ÷ random", "Optimum rate over all shots, ÷ random"), (np.mean, gm, gm)):
        for form, m, lb in (("raw", "pen_tuned", "Raw-return QUBO"), ("excess", "sa", "Excess-return QUBO")):
            g = x[x.form == form].groupby("lam")[col]; xs = np.maximum(list(g.groups), .012); line(ax, xs, g.apply(fn), m, label=lb)
            lm = (a["lmin_raw" if form == "raw" else "lmin_ex"] / a.Jstd).median(); ax.axvline(lm, color=C[m], ls=":", lw=1.5)
        ax.set_xscale("log"); ax.set_xticks([.012, .1, 1, 10], ["0", "0.1", "1", "10"]); ax.set_xlabel("penalty λ / σ(feasible objective)"); ax.set_title(t, fontsize=11)
        if col != "p_feas": ax.set_yscale("log"); ax.axhline(1, color=MUT, ls="--", lw=1.2); ax.axhline(gm(xy[col]), color=C["xy_complete"], lw=2); ax.text(18, gm(xy[col]) * 1.08, "XY complete", ha="right", color=MUT, fontsize=9)
    A[0].legend(fontsize=9, loc="upper left"); f.text(.01, -.03, "Dotted: smallest λ whose ground state is feasible (median). Tuning seeds, n=8–14, p=3.", color=MUT, fontsize=9); f.tight_layout(); save(f, "fig2_penalty")
def scaling():
    d = pd.read_csv(R / "e2_main.csv"); c = pd.read_csv(R / "e2_classical.csv"); key = ["n", "k", "seed"]; d = d.join(c.drop_duplicates(key).set_index(key).N, on=key); f, ax = plt.subplots(figsize=(7.2, 5))
    def pts(g, m, lb, ls="-"):
        x, y = g.index.to_numpy(float), g.to_numpy(float); b, a = np.polyfit(np.log(x), np.log(y), 1); xx = np.array([x.min(), x.max()])
        ax.scatter(x, y, s=34, color=C[m], marker=MK[m] or "_", lw=1.5 if not MK[m] else 0, zorder=3); ax.plot(xx, np.exp(a) * xx ** b, color=C[m], ls=ls, lw=2, marker=MK[m], ms=0, label=f"{lb}")
    pts(c[c.method == "random"].groupby("N").tts.median(), "random", "Random feasible", "--")
    for m in ("pen_tuned", "xy_ring", "xy_complete"): pts(d[(d.method_name == m) & (d.p == 3)].groupby("N").tts99.median(), m, L[m] + " (p=3)")
    pts(c[c.method == "ls"].groupby("N").tts.median(), "sa", "Multi-start local search")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("number of feasible portfolios C(n,k)"); ax.set_ylabel("shots or evaluations, 99% chance of optimum"); ax.legend(fontsize=9); ax.set_title("Sampling cost to find the optimum"); f.text(.02, -.04, "Median of 20 instances per point; lines are log-log fits. QAOA excludes ~960 training evaluations per instance.", color=MUT, fontsize=9); save(f, "fig3_scaling")
def advantage():
    d = pd.read_csv(R / "e2_main.csv"); d = d[d.p == 3]; w = d.pivot(index=["n", "k", "seed"], columns="method_name", values="p_opt").reset_index(); w["r"] = w.xy_complete / w.pen_tuned; w["pos"] = w.groupby("n").k.rank(method="dense").astype(int); f, ax = plt.subplots(figsize=(7.2, 4.6))
    for pos, m, lb in ((1, "xy_complete", "k ≈ n/4"), (2, "xy_ring", "k ≈ 3n/8"), (3, "pen_tuned", "k = n/2")):
        g = w[w.pos == pos].groupby("n").r; c = np.array([ci(x) for _, x in g]); y = g.apply(gm); line(ax, y.index, y, m, c[:, 0], c[:, 1], label=lb)
    ax.axhline(1, color=MUT, ls="--", lw=1.2); ax.text(16, 1.15, "no advantage", ha="right", color=MUT, fontsize=9); ax.set_ylim(0); ax.set_xticks([8, 10, 12, 14, 16]); ax.set_xlabel("stocks n"); ax.set_ylabel("optimum rate, XY complete ÷ penalty tuned"); ax.legend(fontsize=9); ax.set_title("XY advantage over penalty QAOA (p=3)"); save(f, "fig11_advantage")
def shots():
    d = pd.read_csv(R / "e2_main.csv"); d = d[(d.n == 16) & (d.p == 3)]; c = pd.read_csv(R / "e2_classical.csv"); c = c[(c.n == 16) & (c.method == "random")]; S = [1, 4, 16, 64, 256, 1024]; f, ax = plt.subplots(figsize=(7.2, 4.6)); line(ax, S, [100 * c[f"best{s}"].median() for s in S], "random")
    for m in ORD:
        g = d[d.method_name == m]
        if len(g): line(ax, S, [100 * g[f"best{s}"].median() for s in S], m)
    ax.set_xscale("log", base=2); ax.set_xticks(S, S); ax.set_xlabel("shots"); ax.set_ylabel("expected best-of-shots gap to optimum (%)"); ax.set_title("Best solution under a fixed sampling budget (n=16, p=3)"); ax.legend(fontsize=9); save(f, "fig4_shots")
def noise():
    d = pd.read_csv(R / "e6_noise.csv"); d = d[(d.p == 2) & (d.ro == 0)]; f, A = plt.subplots(1, 3, figsize=(13.5, 4.1))
    for ax, col, t, fn in zip(A, ("p_feas", "enh_cond", "enh"), ("Feasible-shot rate", "Optimum rate among feasible shots, ÷ random", "Optimum rate over all shots, ÷ random"), (np.mean, gm, gm)):
        for m in ("xy_complete", "xy_ring", "pen_tuned", "pen_safe"):
            g = d[d.method_name == m].groupby("eps")[col].apply(fn); line(ax, np.maximum(g.index, 4e-5), g, m)
        ax.set_xscale("log"); ax.set_xticks([4e-5, 1e-3, 1e-2], ["0", "0.1%", "1%"]); ax.axvline(.0018, color=MUT, ls=":", lw=1.2); ax.set_xlabel("two-qubit error rate"); ax.set_title(t, fontsize=11)
        if col != "p_feas": ax.axhline(1, color=MUT, ls="--", lw=1.2)
    A[0].text(.0019, .98, "ibm_kingston", color=MUT, fontsize=9, transform=A[0].get_xaxis_transform(), va="top"); A[2].legend(fontsize=9); f.tight_layout(); save(f, "fig5_noise")
def cplex():
    d = pd.read_csv(R / "e7_cplex.csv"); f, ax = plt.subplots(figsize=(7.2, 4.6))
    for me, m, lb in (("cplex_constraint", "xy_complete", "Explicit Σx=k (MIQP)"), ("cplex_penalty", "pen_tuned", "Penalty QUBO"), ("cplex_milp", "xy_ring", "Linearised MILP")):
        g = d[d.method == me].groupby("n").time.median(); line(ax, g.index, g, m, label=lb)
    ax.axhline(60, color=MUT, ls="--", lw=1.2); ax.text(16, 63, "60 s time limit", color=MUT, fontsize=9); ax.set_yscale("log"); ax.set_xlabel("number of stocks n (k = n/4)"); ax.set_ylabel("CPLEX time, one thread (s)"); ax.legend(fontsize=9); ax.set_title("CPLEX time to proven optimum, by formulation"); save(f, "fig6_cplex")
def resources():
    d = pd.read_csv(R / "e5_resources.csv"); d = d[(d.p == 1) & (d.target != "all2all")]; d = d[d.k == d.groupby("n").k.transform("min")].groupby(["n", "method", "init"]).g2.min().reset_index(); f, ax = plt.subplots(figsize=(7.2, 4.6))
    for me, ini, m, lb in (("xy_complete", "dicke", "xy_complete", "XY complete, Dicke start"), ("xy_ring", "dicke", "xy_ring", "XY ring, Dicke start"), ("xy_ring", "holdings", "xy_ring_holdings", "XY ring, from current holdings"), ("penalty", "-", "pen_tuned", "Penalty")):
        g = d[(d.method == me) & (d.init == ini)]; line(ax, g.n, g.g2, m, label=lb)
    ax.axhline(1 / .0018, color=MUT, ls="--", lw=1.2); ax.text(8, 575, "one expected fault per shot", color=MUT, fontsize=9); ax.set_xlabel("stocks n (k ≈ n/4)"); ax.set_ylabel("two-qubit gates at p=1, best of two routings"); ax.set_title("Hardware cost on ibm_kingston"); ax.legend(fontsize=9); save(f, "fig7_resources")
def ablate():
    d = pd.read_csv(R / "e3_ablate.csv"); f, A = plt.subplots(1, 3, figsize=(13.5, 4.1)); x = d[d.exp == "depth"]
    for m in ("xy_complete", "xy_ring", "pen_tuned", "pen_safe"): g = x[x.method_name == m].groupby("p").enh.apply(gm); line(A[0], g.index, g, m)
    x = d[(d.exp == "cvar") & (d.p == 3)]
    for m in ("xy_complete", "xy_ring", "pen_tuned", "pen_safe"): g = x[x.method_name == m].groupby("alpha").enh.apply(gm); line(A[1], g.index, g, m)
    x = pd.read_csv(R / "e3b_holdings.csv"); x = x[x.method_name == "xy_complete"]
    for ini, al, m, lb in (("dicke", 1., "xy_complete", "Dicke start, mean"), ("dicke", .1, "xy_ring", "Dicke start, CVaR 0.1"), ("holdings", 1., "pen_tuned", "Holdings start, mean"), ("holdings", .1, "pen_safe", "Holdings start, CVaR 0.1")): g = x[(x.init == ini) & (x.alpha == al)].groupby("p").enh.median(); line(A[2], g.index, np.maximum(g, 1e-3), m, label=lb)
    for ax, t, xl in zip(A, ("Depth", "CVaR fraction α (p=3)", "Starting state (median, trade needed)"), ("p", "α", "p")): ax.set_yscale("log"); ax.set_title(t); ax.set_xlabel(xl); ax.axhline(1, color=MUT, ls="--", lw=1.2); ax.legend(fontsize=8.5)
    A[0].set_ylabel("optimum rate ÷ random"); A[2].set_xticks([1, 2, 3, 4]); A[2].text(1, 1.4e-3, "≈ 0: never leaves the starting portfolio", color=MUT, fontsize=9); [a.set_ylim(.6) for a in A[:2]]; f.tight_layout(); save(f, "fig8_ablations")
def transfer():
    e = pd.read_csv(R / "e4_transfer.csv"); t = pd.read_csv(R / "e2_main.csv").assign(mode="trained"); parts = [e, t]
    if (R / "e4b_rescaled.csv").exists(): parts.append(pd.read_csv(R / "e4b_rescaled.csv"))
    d = pd.concat(parts); d = d[d.p == 3]; f, A = plt.subplots(1, 3, figsize=(13.5, 4.1), sharey=True)
    for ax, m in zip(A, ("xy_complete", "xy_ring", "pen_tuned")):
        for mo, ls, lb in (("trained", "-", "trained per instance"), ("transfer", ":", "fixed angles"), ("transfer_rescaled", "--", "fixed angles, mixer scaled by 1/n")):
            g = d[(d.method_name == m) & (d["mode"] == mo)].groupby("n").enh.apply(gm)
            if len(g): line(ax, g.index, g, m, ls=ls, label=lb)
        ax.set_yscale("log"); ax.axhline(1, color=MUT, ls="--", lw=1); ax.axvspan(12, 20, color="#f5f5f5", zorder=0); ax.set_title(L[m]); ax.set_xlabel("stocks n (shaded: larger than fitted)"); ax.legend(fontsize=9, loc="lower right", bbox_to_anchor=(1, .06))
    A[0].set_ylabel("optimum rate ÷ random (p=3)"); f.tight_layout(); save(f, "fig9_transfer")
def oos():
    d = pd.read_csv(R / "e8_oos.csv"); g = d.groupby("method")[["ins", "oos"]].mean(); order = ["random_mean", "holdings", "pen_tuned@16", "xy_complete@16", "optimal", "oos_oracle"]; nm = ["Random portfolio (average)", "Current holdings", "Penalty tuned, best of 16", "XY complete, best of 16", "CPLEX optimum", "Best possible in hindsight"]; f, ax = plt.subplots(figsize=(8, 3.8)); y = np.arange(len(order))[::-1]
    for i, o in zip(y, order): ax.plot(g.loc[o], [i, i], color="#bbbbbb", lw=2, zorder=1)
    ax.scatter(g.loc[order].ins, y, s=70, color=C["xy_complete"], label="2023–24 (fitted)", zorder=2); ax.scatter(g.loc[order].oos, y, s=70, color=C["pen_tuned"], marker="s", label="2025 (unseen)", zorder=2); ax.set_yticks(y, nm); ax.set_xlabel("annualised tracking error (%)"); ax.legend(fontsize=9); ax.set_title("Tracking error in and out of sample"); save(f, "fig10_oos")
if __name__ == "__main__":
    for fn in (main, lam, scaling, shots, noise, cplex, resources, ablate, transfer, oos, advantage):
        if len(sys.argv) > 1 and fn.__name__ not in sys.argv[1:]: continue
        try: fn()
        except FileNotFoundError as e: print("skip", fn.__name__, e.filename)
