"""Depolarising noise on routed circuits (n=8 line, exact density matrix). Is XY's feasibility advantage robust?"""
from runner import *; import circuits as C
from e5_resources import network, count, CZ, RO
from qiskit import transpile
from qiskit.transpiler import CouplingMap
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error
EPS = (0., 1e-4, 3e-4, 1e-3, 2e-3, CZ, 5e-3, 1e-2, 2e-2)
CF = {"pen_tuned": dict(kind="penalty", lam=.1), "pen_safe": dict(kind="penalty", lam="safe"), "xy_ring": dict(kind="xy", mixer="ring"), "xy_complete": dict(kind="xy", mixer="complete"), "xy_ring_holdings": dict(kind="xy", mixer="ring", init="holdings")}
def sim(qc, eps, ro=0.):
    nm = NoiseModel(); nm.add_all_qubit_quantum_error(depolarizing_error(eps * 16 / 15, 2), ["cz"]); nm.add_all_qubit_quantum_error(depolarizing_error(eps / 10 * 4 / 3, 1), ["sx", "x"])
    q = qc.copy(); q.save_probabilities(); n = qc.num_qubits
    pr = np.array(AerSimulator(method="density_matrix", noise_model=nm if eps > 0 else None, max_parallel_threads=1).run(q).result().data()["probabilities"])
    if ro:                                       # symmetric readout flips
        pr = pr.reshape([2] * n); M = np.array([[1 - ro, ro], [ro, 1 - ro]])
        for ax in range(n): pr = np.moveaxis(np.tensordot(M, pr, axes=(1, ax)), 0, ax)
        pr = pr.ravel()
    return pr
def one(a):
    k, s, m = a; n = 8; inst = make(n, k, s); cfg = CF[m]; an = build(inst, cfg); Jf = inst.Jfeas(); F = feasible_idx(n, k); out = []; th = None
    for p in (1, 2, 3):
        th, _, _ = optimise(an, p, seed=s, warm=th, maxiter=120)
        if cfg["kind"] == "penalty":
            lam = 1.1 * lambda_min(inst, "raw") if cfg["lam"] == "safe" else cfg["lam"] * Jf.std(); qc = C.penalty_circuit(inst, th, lam, an.scale)
        else: qc = C.xy_circuit(inst, th, an.scale, cfg["mixer"], "dicke" if cfg.get("init", "dicke") == "dicke" else inst.h)
        qc.measure_all(); best = None
        for sd in range(6):
            t = transpile(qc, basis_gates=["rz", "sx", "x", "cz"], coupling_map=CouplingMap.from_line(n), optimization_level=3, seed_transpiler=sd)
            if best is None or count(t)[0] < count(best)[0]: best = t
        mp = [None] * n                          # clbit -> physical wire, from the measurements
        for ins in best.data:
            if ins.operation.name == "measure": mp[best.find_bit(ins.clbits[0]).index] = best.find_bit(ins.qubits[0]).index
        bare = best.remove_final_measurements(inplace=False); g2 = count(bare)[0]
        idx = np.array([sum(((x >> l) & 1) << mp[l] for l in range(n)) for x in F])
        for eps, ro in [(e, 0.) for e in EPS] + [(CZ, RO)]:
            pr = sim(bare, eps, ro); out.append(dict(n=n, k=k, seed=s, method_name=m, p=p, eps=eps, ro=ro, g2=g2, d2=count(bare)[1], **metrics(pr[idx], Jf, n, k)))
        if abs(out[-len(EPS) - 1]["p_opt"] - metrics(feas_probs(an, th, n, k), Jf, n, k)["p_opt"]) > 1e-6: print("MISMATCH", a, p)
    return out
if __name__ == "__main__":
    J = [(k, s, m) for k in (3, 4) for s in range(10) for m in CF]
    with Pool(9) as P: d = pd.DataFrame(sum(P.imap_unordered(one, J), []))
    d.to_csv(ROOT / "results/e6_noise.csv", index=False)
    print(d.groupby(["p", "eps", "ro", "method_name"])[["g2", "p_feas", "p_opt", "enh_cond", "gap_norm"]].mean().unstack().round(3).to_string())
