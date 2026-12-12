"""Exact statevector QAOA. Penalty ansatz on 2^n amplitudes, XY ansatz on the C(n,k) Hamming-weight sector."""
import numpy as np, numba as nb
from functools import lru_cache
from instances import feasible_idx

@nb.njit(cache=True, fastmath=True)
def _rx(psi, n, beta):
    c, s = np.cos(beta), -1j * np.sin(beta)
    for q in range(n):
        m = 1 << q
        for base in range(0, psi.size, 2 * m):
            for a in range(base, base + m):
                u, v = psi[a], psi[a + m]
                psi[a] = c * u + s * v; psi[a + m] = s * u + c * v

@nb.njit(cache=True, fastmath=True)
def _phase(psi, d, g):
    for i in range(psi.size):
        t = g * d[i]; psi[i] *= complex(np.cos(t), -np.sin(t))

@nb.njit(cache=True, fastmath=True)
def _xy(psi, ia, ib, beta):
    c, s = np.cos(beta), -1j * np.sin(beta)
    for p in range(ia.shape[0]):
        for m in range(ia.shape[1]):
            a, b = ia[p, m], ib[p, m]; u, v = psi[a], psi[b]
            psi[a] = c * u + s * v; psi[b] = s * u + c * v

def mixer_pairs(n, kind):
    if kind == "line":   # brickwork, native on a 1-D chain
        return [(i, i + 1) for i in range(0, n - 1, 2)] + [(i, i + 1) for i in range(1, n - 1, 2)]
    if kind == "ring":
        return mixer_pairs(n, "line") + [(n - 1, 0)]
    if kind == "complete":   # odd-even swap network order: n rounds of disjoint pairs, every pair exactly once
        pos = list(range(n)); out = []
        for r in range(n):
            for i in range(r % 2, n - 1, 2):
                out.append((pos[i], pos[i + 1])); pos[i], pos[i + 1] = pos[i + 1], pos[i]
        return out
    raise ValueError(kind)

@lru_cache(128)
def _pair_index(n, k, kind):
    F = feasible_idx(n, k); inv = np.full(1 << n, -1); inv[F] = np.arange(len(F)); A, B = [], []
    for i, j in mixer_pairs(n, kind):
        a = F[((F >> i) & 1 == 1) & ((F >> j) & 1 == 0)]
        A.append(inv[a]); B.append(inv[a ^ (1 << i) ^ (1 << j)])
    return np.array(A, np.int64), np.array(B, np.int64)

class Penalty:
    """Transverse-field QAOA. d: penalised cost on 2^n (what the circuit sees)."""
    def __init__(self, n, d):
        self.n, self.d = n, d; self.scale = d.std(); self.dn = (d - d.mean()) / self.scale
    def state(self, th):
        p = len(th) // 2; psi = np.full(1 << self.n, 2 ** (-self.n / 2), complex)
        for g, b in zip(th[:p], th[p:]): _phase(psi, self.dn, g); _rx(psi, self.n, b)
        return psi
    def probs(self, th): return np.abs(self.state(th)) ** 2

class XY:
    """Hamming-weight preserving QAOA. d: cost on the feasible set. init: 'dicke' or a feasible-sector index."""
    def __init__(self, n, k, d, mixer="ring", init="dicke"):
        self.n, self.k, self.d, self.mixer = n, k, d, mixer; self.scale = d.std(); self.dn = (d - d.mean()) / self.scale
        N = len(d)
        if isinstance(init, str): self.psi0 = np.full(N, N ** -0.5, complex)
        else: self.psi0 = np.zeros(N, complex); self.psi0[init] = 1
        if mixer != "grover": self.ia, self.ib = _pair_index(n, k, mixer)
    def state(self, th):
        p = len(th) // 2; psi = self.psi0.copy(); N = len(psi)
        for g, b in zip(th[:p], th[p:]):
            _phase(psi, self.dn, g)
            if self.mixer == "grover": psi += (np.exp(-1j * b) - 1) * psi.sum() / N     # exp(-ib|D><D|)
            else: _xy(psi, self.ia, self.ib, b)
        return psi
    def probs(self, th): return np.abs(self.state(th)) ** 2
