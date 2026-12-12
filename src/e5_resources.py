"""Two-qubit cost of each ansatz: all-to-all, transpiled to ibm_kingston, and Week-7 odd-even swap network on a chain."""
from runner import *; import circuits as C
from qiskit import transpile, QuantumCircuit
from qiskit.circuit.library import XXPlusYYGate
from qiskit.transpiler import CouplingMap
from qiskit_ibm_runtime.fake_provider import FakeKingston
BK = FakeKingston(); CZ = float(np.median([p.error for p in BK.target["cz"].values() if p and p.error < .5])); RO = float(np.median([p.error for p in BK.target["measure"].values()]))
TWO = ("cx", "cz", "ecr", "rzz", "swap")
def count(q): return sum(v for g, v in q.count_ops().items() if g in TWO), q.depth(lambda i: i.operation.num_qubits == 2)

def network(inst, method, p, g=.5, be=-.3, lam=10.0, init="dicke"):
    """Swap-network circuit on a line; commuting cost terms ride along the odd-even transpositions."""
    n, k = inst.n, inst.k; A, b, c = inst.forms["raw"]
    if method == "penalty": A, b, c = C.penalised(A, b, c, k, lam)
    h, J, _ = C.to_ising(A, b, c); J = J + J.T; sc = 1 / np.abs(J).max()
    qc = QuantumCircuit(n)
    if method == "penalty": qc.h(range(n))
    elif init == "dicke": qc.compose(C.dicke(n, k), inplace=True)
    else: [qc.x(int(i)) for i in np.flatnonzero(inst.h)]
    pos = list(range(n))                                          # pos[wire] = logical variable
    def net(gate):
        for r in range(n):
            for i in range(r % 2, n - 1, 2): gate(i, pos[i], pos[i + 1]); qc.swap(i, i + 1); pos[i], pos[i + 1] = pos[i + 1], pos[i]
    for _ in range(p):
        for w in range(n): qc.rz(2 * g * h[pos[w]] * sc, w)
        net(lambda w, a, b_: qc.rzz(2 * g * J[a, b_] * sc, w, w + 1))
        if method == "penalty": qc.rx(2 * be, range(n))
        elif method == "xy_complete": net(lambda w, a, b_: qc.append(XXPlusYYGate(2 * be), [w, w + 1]))
        else:
            for a, b_ in C.mixer_pairs(n, "line"): qc.append(XXPlusYYGate(2 * be), [a, b_])
            if method == "xy_ring": qc.append(XXPlusYYGate(2 * be), [n - 1, 0])
    return qc

VAR = [("penalty", "-"), ("xy_ring", "dicke"), ("xy_complete", "dicke"), ("xy_ring", "holdings"), ("xy_line", "dicke")]
def plain(inst, m, p, init):
    th = np.r_[[.5] * p, [-.3] * p]
    if m == "penalty": return C.penalty_circuit(inst, th, 10., 20.)
    return C.xy_circuit(inst, th, 20., m[3:], "dicke" if init == "dicke" else inst.h)
def one(a):
    n, k, p, (m, init) = a; inst = make(n, k, 0); out = []
    qc = plain(inst, m, p, init); line = CouplingMap.from_line(n, bidirectional=True)
    f = lambda q, **kw: min((count(transpile(q, seed_transpiler=s, optimization_level=3, **kw)) for s in range(5)), key=lambda t: t[0])
    for tgt, r in (("all2all", f(qc, basis_gates=["rz", "sx", "x", "cz"])), ("kingston", f(qc, backend=BK)),
                   ("swapnet", f(network(inst, m, p, init=init), basis_gates=["rz", "sx", "x", "cz"], coupling_map=line, initial_layout=list(range(n))))):
        out.append(dict(n=n, k=k, p=p, method=m, init=init, target=tgt, g2=r[0], d2=r[1], eps=CZ, eG=CZ * r[0], clean=np.exp(-CZ * r[0])))
    if init == "dicke": t = f(C.dicke(n, k), backend=BK); out.append(dict(n=n, k=k, p=0, method="dicke_prep", init=init, target="kingston", g2=t[0], d2=t[1], eps=CZ, eG=CZ * t[0], clean=np.exp(-CZ * t[0])))
    return out
if __name__ == "__main__":
    print("kingston median cz err", CZ, "readout", RO)
    J = [(n, k, p, v) for n in KS for k in sorted({KS[n][0], KS[n][-1]}) for p in (1, 2, 3) for v in VAR]
    with Pool(9) as P: d = pd.DataFrame(sum(P.map(one, J[::-1], chunksize=1), [])).drop_duplicates(["n", "k", "p", "method", "init", "target"])
    d.to_csv(ROOT / "results/e5_resources.csv", index=False)
    print(d[(d.p == 1) | (d.p == 0)].pivot_table(index=["n", "k"], columns=["target", "method", "init"], values="g2").to_string())
