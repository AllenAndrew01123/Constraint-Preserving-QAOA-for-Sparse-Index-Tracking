"""Gate-level versions of both ansatze (used for validation, resource counts and noise)."""
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import XXPlusYYGate
from instances import to_ising, penalised
from sim import mixer_pairs

def dicke(n, k):
    """Deterministic Dicke state |D^n_k> (Bartschi & Eidenbenz 2019), O(nk) CNOTs, no ancilla."""
    qc = QuantumCircuit(n)
    if k == 0: return qc
    for i in range(n - k, n): qc.x(i)
    for m in range(n, 1, -1):                       # SCS_{m, min(k, m-1)} on qubits ..., m-1
        for l in range(1, min(k, m - 1) + 1):
            t, c = m - 1 - l, m - 1                  # target, "last" qubit
            th = 2 * np.arccos(np.sqrt(l / m))          # sqrt(l/m) stays, sqrt(1-l/m) hops
            qc.cx(t, c)
            if l == 1: qc.ry(th / 2, t); qc.cx(c, t); qc.ry(-th / 2, t); qc.cx(c, t)
            else:                                    # CCRy as a 4-CNOT Gray-code sequence
                for a, q in ((th, c), (-th, t + 1), (th, c), (-th, t + 1)): qc.ry(a / 4, t); qc.cx(q, t)
            qc.cx(t, c)
    return qc

def cost_layer(qc, h, J, g, order=None):
    n = len(h)
    for i in range(n):
        if abs(h[i]) > 1e-12: qc.rz(2 * g * h[i], i)
    for i, j in order or [(i, j) for i in range(n) for j in range(i + 1, n)]:
        v = J[min(i, j), max(i, j)]
        if abs(v) > 1e-12: qc.rzz(2 * g * v, i, j)

def penalty_circuit(inst, th, lam, scale, form="raw"):
    A, b, c = penalised(*inst.forms[form], inst.k, lam); h, J, _ = to_ising(A, b, c); p = len(th) // 2
    qc = QuantumCircuit(inst.n); qc.h(range(inst.n))
    for g, be in zip(th[:p], th[p:]): cost_layer(qc, h, J, g / scale); qc.rx(2 * be, range(inst.n))
    return qc

def xy_circuit(inst, th, scale, mixer="ring", init="dicke", form="raw"):
    h, J, _ = to_ising(*inst.forms[form]); p = len(th) // 2
    if isinstance(init, str): qc = dicke(inst.n, inst.k)
    else:
        qc = QuantumCircuit(inst.n); [qc.x(int(i)) for i in np.flatnonzero(init)]
    for g, be in zip(th[:p], th[p:]):
        cost_layer(qc, h, J, g / scale)
        for i, j in mixer_pairs(inst.n, mixer): qc.append(XXPlusYYGate(2 * be), [i, j])
    return qc
