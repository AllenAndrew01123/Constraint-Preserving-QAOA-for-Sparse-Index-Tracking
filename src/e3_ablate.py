"""Ablations on test seeds (n=12; k=4,6): initial state, outer-loop objective, depth, optimiser, finite shots, kappa."""
from runner import *
B = dict(R=8, maxiter=120); I = [(12, k, s) for k in (4, 6) for s in range(20)]
PT, PS = dict(kind="penalty", lam=.1), dict(kind="penalty", lam="safe"); XR, XC = dict(kind="xy", mixer="ring"), dict(kind="xy", mixer="complete")
NM = {"pen_safe": PS, "pen_tuned": PT, "xy_ring": XR, "xy_complete": XC}
J = []
for m, c in (("xy_ring", XR), ("xy_complete", XC)):
    for ini in ("dicke", "holdings", "random"): J += [(i, dict(exp="init", method_name=m, init=ini, **c, **B), (1, 2, 3, 4)) for i in I]
for m, c in NM.items():
    for al in (1.0, .5, .25, .1, .05): J += [(i, dict(exp="cvar", method_name=m, alpha=al, **c, **B), (1, 2, 3)) for i in I]
    J += [(i, dict(exp="depth", method_name=m, **c, R=6, maxiter=200), tuple(range(1, 9))) for i in I]
    for nm, o in {"COBYLA 1x80": dict(R=1, maxiter=80), "COBYLA 8x120": B, "COBYLA 24x300": dict(R=24, maxiter=300), "NM 8x120": dict(R=8, maxiter=120, method="Nelder-Mead"), "Powell 8x120": dict(R=8, maxiter=120, method="Powell")}.items():
        J += [(i, dict(exp="opt", method_name=m, opt=nm, **c, **o), (1, 2, 3)) for i in I]
    for sh in (128, 512, 2048): J += [(i, dict(exp="shots", method_name=m, shots=sh, **c, R=2, maxiter=60), (1, 2, 3)) for i in I]
    for kap in (0., 5., 20., 50.): J += [(i, dict(exp="kappa", method_name=m, kappa=kap, **c, **B), (1, 2, 3), dict(kappa=kap)) for i in I]
if __name__ == "__main__": pmap(J).to_csv(ROOT / "results/e3_ablate.csv", index=False)
