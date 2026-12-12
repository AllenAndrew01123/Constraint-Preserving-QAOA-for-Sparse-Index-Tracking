import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pytest
from qiskit.quantum_info import Statevector
from instances import *; from sim import *; from qaoa import *; import classical as cl, circuits as qc

@pytest.fixture(params=[(8, 3, 0), (8, 4, 1), (10, 3, 2)])
def inst(request): return make(*request.param)

def test_objective_matches_definition(inst):
    for x in bits(inst.n)[feasible_idx(inst.n, inst.k)][:50]:
        direct = 252 * np.mean((inst.R[:, x == 1].mean(1) - inst.I) ** 2) + inst.kappa * (inst.k - inst.h @ x) / inst.k
        assert np.isclose(inst.J(x)[0], direct)

def test_forms_agree_on_feasible_only(inst):
    F = feasible_idx(inst.n, inst.k); a, b = inst.diag("raw"), inst.diag("excess")
    assert np.allclose(a[F], b[F]); assert not np.allclose(a, b)

def test_ising_equals_qubo(inst):
    A, b, c = penalised(*inst.forms["raw"], inst.k, 7.0); h, J, c0 = to_ising(A, b, c); z = 1 - 2.0 * bits(inst.n)
    assert np.allclose(z @ h + np.einsum("ij,jk,ik->i", z, J, z) + c0, inst.diag("raw", 7.0))

def test_lambda_min_is_threshold(inst):
    for f in ("raw", "excess"):
        l = lambda_min(inst, f); w = bits(inst.n).sum(1)
        assert w[inst.diag(f, l + 1e-6).argmin()] == inst.k
        if l > 1e-6: assert w[inst.diag(f, l * .99).argmin()] != inst.k

def test_dicke(inst):
    v = Statevector(qc.dicke(inst.n, inst.k)).probabilities(); F = feasible_idx(inst.n, inst.k)
    assert np.allclose(v[F], 1 / len(F)) and np.isclose(v.sum(), 1)
    assert np.allclose(np.ptp(np.angle(Statevector(qc.dicke(inst.n, inst.k)).data[F])), 0, atol=1e-9)

def test_sim_matches_qiskit(inst):
    th = np.array([.7, .4, -.5, -.3]); d = inst.diag("raw", 9.0); a = Penalty(inst.n, d)
    assert np.allclose(Statevector(qc.penalty_circuit(inst, th, 9.0, a.scale)).probabilities(), a.probs(th))
    F = feasible_idx(inst.n, inst.k)
    for mix in ("line", "ring", "complete"):
        for ini in ("dicke", "h"):
            hi = int(np.flatnonzero(F == (inst.h << np.arange(inst.n)).sum())[0])
            b = XY(inst.n, inst.k, inst.Jfeas(), mix, "dicke" if ini == "dicke" else hi)
            full = Statevector(qc.xy_circuit(inst, th, b.scale, mix, "dicke" if ini == "dicke" else inst.h)).probabilities()
            assert np.allclose(full[F], b.probs(th)) and np.isclose(full[F].sum(), 1)

def test_complete_mixer_hits_every_pair_once():
    for n in (8, 10, 16): P = [tuple(sorted(x)) for x in mixer_pairs(n, "complete")]; assert len(P) == len(set(P)) == n * (n - 1) // 2

def test_cplex_all_modes_match_brute(inst):
    J = cl.brute(inst)[1]
    assert np.isclose(cl.cplex_solve(inst)["obj"], J)
    assert np.isclose(cl.cplex_solve(inst, "milp")["obj"], J)
    assert np.isclose(cl.cplex_solve(inst, "penalty", lam=lambda_min(inst, "raw") + 1)["obj"], J)

def test_random_feasible_metric(inst):
    N = len(feasible_idx(inst.n, inst.k)); m = metrics(np.full(N, 1 / N), inst.Jfeas(), inst.n, inst.k)
    assert np.isclose(m["enh"], 1) and np.isclose(m["gap_norm"], 1) and np.isclose(m["p_feas"], 1)

def test_basis_start_p1_is_blind_to_objective(inst):
    """From a basis state the first cost layer is a global phase: p=1 output cannot depend on gamma."""
    a = XY(inst.n, inst.k, inst.Jfeas(), "ring", 0); assert np.allclose(a.probs([.2, -.6]), a.probs([2.5, -.6]))
