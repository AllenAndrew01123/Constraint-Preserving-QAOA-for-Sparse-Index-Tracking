"""Does CVaR rescue the 'start from current holdings' ansatz, whose mean-energy optimum is to not move at all?
Only instances where the holdings are NOT already optimal (otherwise P_opt=1 by doing nothing)."""
from runner import *
B = dict(R=8, maxiter=120)
def moves(i): inst = make(*i); F = feasible_idx(i[0], i[1]); return inst.h @ bits(i[0])[F][inst.Jfeas().argmin()] < i[1]
if __name__ == "__main__":
    I = [(12, k, s) for k in (4, 6) for s in range(20)]; I = [i for i in I if moves(i)]; print(len(I), "instances need a trade")
    J = [(i, dict(method_name="xy_" + mx, kind="xy", mixer=mx, init=ini, alpha=al, **B), (1, 2, 3, 4)) for i in I for mx in ("ring", "complete") for ini in ("dicke", "holdings") for al in (1.0, .25, .1, .05)]
    d = pmap(J); d.to_csv(ROOT / "results/e3b_holdings.csv", index=False)
    print(d.groupby(["method_name", "init", "alpha", "p"]).p_opt.median().unstack().round(5).to_string())
