import numpy as np, time, itertools
from instances import feasible_idx, bits, penalised

def brute(inst):
    F = feasible_idx(inst.n, inst.k); J = inst.Jfeas(); i = J.argmin(); return bits(inst.n)[F[i]].astype(int), J[i]

# ---------- CPLEX ----------
def cplex_solve(inst, mode="constraint", form="raw", lam=None, tlim=60, threads=1, relax=False, gap=1e-9):
    """mode: 'constraint' (convex MIQP + sum x=k) | 'penalty' (QUBO, no constraint) | 'milp' (Glover/Fortet linearised)"""
    import cplex
    n, k = inst.n, inst.k; A, b, c = inst.forms[form]
    if mode == "penalty": A, b, c = penalised(A, b, c, k, lam)
    m = cplex.Cplex()
    for s in (m.set_log_stream, m.set_results_stream, m.set_warning_stream, m.set_error_stream): s(None)
    m.parameters.threads.set(threads); m.parameters.timelimit.set(tlim)
    m.parameters.mip.tolerances.mipgap.set(gap); m.parameters.mip.tolerances.absmipgap.set(1e-9)
    xs = [f"x{i}" for i in range(n)]
    if mode == "milp":
        m.variables.add(names=xs, obj=list(b + np.diag(A)), types="B" * n)
        P = list(itertools.combinations(range(n), 2))
        m.variables.add(names=[f"y{i}_{j}" for i, j in P], obj=[2 * A[i, j] for i, j in P], lb=[0] * len(P), ub=[1] * len(P))
        rows, sen, rhs = [], "", []
        for i, j in P:
            y = f"y{i}_{j}"
            if A[i, j] >= 0: rows.append([[y, xs[i], xs[j]], [1, -1, -1]]); sen += "G"; rhs.append(-1)
            else: rows += [[[y, xs[i]], [1, -1]], [[y, xs[j]], [1, -1]]]; sen += "LL"; rhs += [0, 0]
        m.linear_constraints.add(lin_expr=rows, senses=sen, rhs=rhs)
    else:
        if relax: m.variables.add(names=xs, obj=list(b), lb=[0] * n, ub=[1] * n)
        else: m.variables.add(names=xs, obj=list(b), types="B" * n)
        Q = 2 * A; Q = (Q + Q.T) / 2
        if relax and mode == "constraint": Q = Q + 1e-9 * np.eye(n)
        m.objective.set_quadratic([[list(range(n)), list(map(float, Q[i]))] for i in range(n)])
        if mode == "penalty" and relax: m.parameters.optimalitytarget.set(3)
    m.objective.set_offset(float(c))
    if mode != "penalty": m.linear_constraints.add(lin_expr=[[xs, [1] * n]], senses="E", rhs=[k])
    t = time.perf_counter(); m.solve(); t = time.perf_counter() - t
    x = np.array(m.solution.get_values(xs)); obj = m.solution.get_objective_value()
    out = dict(time=t, obj=obj, x=x if relax else x.round().astype(int), status=m.solution.get_status_string())
    if not relax: out.update(nodes=m.solution.progress.get_num_nodes_processed(), gap=m.solution.MIP.get_mip_relative_gap(), bound=m.solution.MIP.get_best_objective())
    return out

# ---------- heuristics (all count objective evaluations) ----------
class Ev:
    def __init__(self, inst): self.A, self.b, self.c = inst.forms["raw"]; self.n, self.k = inst.n, inst.k; self.ne = 0
    def J(self, x): self.ne += 1; return x @ self.A @ x + self.b @ x + self.c

def greedy(inst):
    """forward selection: add the name that lowers J most. Partial portfolios are scored equal-weight (w=1/|x|)."""
    e = Ev(inst); n, k = inst.n, inst.k; x = np.zeros(n, int)
    A, b, _ = inst.forms["raw"]; kap = inst.kappa; bte = b + kap / k * inst.h; cte = inst.forms["raw"][2] - kap
    for m in range(1, k + 1):
        best = None
        for i in np.flatnonzero(x == 0):
            y = x.copy(); y[i] = 1; e.ne += 1; s = k / m
            v = s * s * (y @ A @ y) + s * (bte @ y) + cte - kap / k * (inst.h @ y)
            if best is None or v < best[0]: best = (v, i)
        x[best[1]] = 1
    return x, x @ A @ x + b @ x + inst.forms["raw"][2], e.ne

def local_search(inst, x, e=None):
    e = e or Ev(inst); f = e.J(x)
    while True:
        best = (f, None)
        for i in np.flatnonzero(x == 1):
            for j in np.flatnonzero(x == 0):
                y = x.copy(); y[i], y[j] = 0, 1; v = e.J(y)
                if v < best[0] - 1e-12: best = (v, y)
        if best[1] is None: return x, f, e.ne
        f, x = best

def sa(inst, budget, rng, T0=None, T1=None):
    """Swap-move simulated annealing from a random feasible start: stays at |x|=k, the classical twin of the XY mixer."""
    e = Ev(inst); n, k = inst.n, inst.k; x = np.zeros(n, int); x[rng.choice(n, k, replace=False)] = 1
    f = e.J(x); best = (f, x.copy()); T0 = T0 or 0.3 * abs(f); T1 = T1 or 0.005 * abs(f)
    for t in range(budget - 1):
        T = T0 * (T1 / T0) ** (t / max(1, budget - 2))
        i = rng.choice(np.flatnonzero(x)); j = rng.choice(np.flatnonzero(x == 0)); y = x.copy(); y[i], y[j] = 0, 1
        v = e.J(y)
        if v < f or rng.random() < np.exp(-(v - f) / T):
            x, f = y, v
            if f < best[0]: best = (f, x.copy())
    return best[1], best[0], e.ne
