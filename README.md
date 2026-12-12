# Constraint-preserving QAOA for sparse index tracking

**Question.** When QAOA must pick exactly k of n stocks, is it better to *enforce* the count with an XY mixer or to
*penalise* violations? And does any advantage go beyond feasibility, which random feasible sampling gets for free?

**Answer.** Enforcing it wins. Over 300 test problems, XY QAOA (complete mixer) finds the best portfolio within 100 tries
83% of the time, against 47% for penalty QAOA. About 5.1x of its 7.3x per-try advantage is feasibility; the other 1.4x is
better portfolios. Classical methods still win overall: CPLEX solves every problem in under a second. All QAOA runs are
simulated. Details are in `RESULTS.md`.

| Folder | Contents |
|---|---|
| `src/` | all code: shared modules plus one script per experiment (`e0`-`e9`) |
| `data/` | frozen daily S&P 100 prices |
| `results/` | one CSV per experiment |
| `figures/` | plots made by `src/figures.py` |
| `ppt/` | slides, talk script (`script.md`) and the code that builds them |
| `tests/` | validation tests |

## Running it

    python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python -m pytest -q tests        # validation
    cd src && ../.venv/bin/python <script>.py
    .venv/bin/python ppt/build_deck.py        # rebuild the slides (run from the project folder)

| Script | What it does | Output (`results/`) |
|---|---|---|
| `fetch_data.py` | downloads S&P 100 prices once; already frozen in `data/prices.csv` | - |
| `e0_audit.py` | instance difficulty: feasible spread, relaxation gap, greedy, CPLEX vs brute force | `e0_audit.csv` |
| `e1_tune.py` | chooses penalty strength, QUBO form and mixer on **tuning seeds 1000-1009** | `e1_tune.csv` |
| `e2_main.py`, then `e2b_provable.py` | main comparison on **test seeds 0-19**, plus SA / local search / greedy / random | `e2_main.csv`, `e2_classical.csv` |
| `e3_ablate.py` | start state, CVaR, depth to 8, optimiser, finite shots, turnover cost | `e3_ablate.csv` |
| `e3b_holdings.py` | can CVaR rescue starting from current holdings? | `e3b_holdings.csv` |
| `e4b_rescaled.py` | follow-up: mixer angle scaled by 1/n | `e4b_rescaled.csv` |
| `e4_transfer.py` | fixed angles applied without training, up to n=20 | `e4_transfer.csv` |
| `e5_resources.py` | two-qubit gates on all-to-all, ibm_kingston snapshot, odd-even swap network | `e5_resources.csv` |
| `e6_noise.py` | depolarising noise, n=8 | `e6_noise.csv` |
| `e7_cplex.py` | CPLEX scaling to n=90, three formulations (run on an idle machine) | `e7_cplex.csv` |
| `e8_oos.py` | 2025 hold-out check (needs `e2_main.csv`; run before `e2b`) | `e8_oos.csv` |
| `e9_common.py` | all 8 methods on one measure: chance of finding the best portfolio within 25-400 tries | `e9_common.csv` |
| `analyze.py`, `figures.py` | statistics (`summary.txt`) and `figures/*.png` | |

Data windows: current holdings fitted on 2022, objective on 2023-24, hold-out 2025.
All QAOA metrics are exact functions of the simulated output distribution, not sampled estimates (except the `shots` ablation).
