"""Instance audit (Week 7 checklist 1 & 2): is there anything to optimise, and how tight is the relaxation?"""
import sys; from instances import *; import classical as cl, pandas as pd
from multiprocessing import Pool
TEST_SEEDS, TUNE_SEEDS = range(0, 20), range(1000, 1010)
def one(a):
    n, k, s = a; inst = make(n, k, s); J = np.sort(inst.Jfeas()); x, js = cl.brute(inst)
    r = cl.cplex_solve(inst); rel = cl.cplex_solve(inst, relax=True); xg, jg, ne = cl.greedy(inst); xl, jl, nel = cl.local_search(inst, xg)
    return dict(n=n, k=k, seed=s, N=len(J), Jopt=js, Jmean=J.mean(), Jmax=J[-1], Jstd=J.std(), J2=J[1], rand_gap=(J.mean() - js) / js,
        spread=(J[-1] - js) / js, rel_gap=(js - rel["obj"]) / js, cplex_ok=abs(r["obj"] - js) < 1e-6, cplex_ms=1e3 * r["time"], nodes=r["nodes"],
        greedy_gap=(jg - js) / js, greedy_ev=ne, gls_gap=(jl - js) / js, gls_ev=ne + nel, te_opt=inst.te_vol(x), te_opt_oos=inst.te_vol(x, True),
        swaps=k - inst.h @ x, te_h=inst.te_vol(inst.h), near5=(J <= js * 1.05).mean(), lmin_raw=lambda_min(inst, "raw"), lmin_ex=lambda_min(inst, "excess"),
        corr=np.corrcoef(inst.R.T)[np.triu_indices(n, 1)].mean())
if __name__ == "__main__":
    jobs = [(n, k, s) for n in KS for k in KS[n] for s in list(TEST_SEEDS) + list(TUNE_SEEDS)]
    with Pool(9) as p: d = pd.DataFrame(p.map(one, jobs))
    d.to_csv(ROOT / "results/e0_audit.csv", index=False)
    print("CPLEX==brute on", d.cplex_ok.sum(), "of", len(d))
    print(d.groupby(["n", "k"])[["N","Jopt","Jmean","Jstd","rand_gap","spread","rel_gap","cplex_ms","nodes","greedy_gap","gls_gap","te_opt","te_opt_oos","te_h","swaps","near5","lmin_raw","lmin_ex","corr"]].median().round(3).to_string())
    print("greedy optimal:", (d.greedy_gap < 1e-9).mean(), " greedy+LS optimal:", (d.gls_gap < 1e-9).mean())
