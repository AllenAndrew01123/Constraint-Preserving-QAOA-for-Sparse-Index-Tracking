# Results (working notes for the report and slides)

**Setup.** Choose exactly k of n S&P 100 stocks to track ^OEX; objective = annualised tracking-error variance (2023-24) + turnover cost.
300 test instances (n = 8-16, k ~ n/4 to n/2, 20 seeds each); every setting tuned on separate seeds. Unless noted: p = 3, noiseless.
"x random" = probability a shot is the optimum, relative to picking a feasible portfolio at random (geometric mean).

## 1. XY vs penalty QAOA - `fig1_main`, `fig11_advantage`
| Method | feasible shots | x random | x random, feasible shots only | median shots for 99% |
|---|---|---|---|---|
| Random feasible | 100% | 1 | 1 | 2277 |
| Penalty, provable lambda | 64% | 0.78 | 1.24 | 3228 |
| Penalty, exact-threshold lambda | 34% | 2.41 | 7.29 | 870 |
| Penalty, tuned lambda | 22% | 2.71 | 13.83 | 825 |
| XY ring | 100% | 8.25 | 8.25 | 275 |
| XY complete | 100% | 19.70 | 19.70 | 102 |
- XY complete / tuned penalty = 7.3x: 5.1x feasibility, 1.4x better portfolios. Wins on ~100% of instances (Holm p < 1e-48).
- XY *ring* is worse than tuned penalty among feasible shots (0.60x): mixer choice matters, not just the constraint.
- p = 1 penalty QAOA loses to random feasible sampling (0.78x). Advantage is ~10x+ at k ~ n/4, 4-6x at k = n/2; weak evidence it shrinks with n.

## 2. The penalty dilemma - `fig2_penalty` (tuning seeds)
- Large lambda: feasible but random (20 sigma: 1.01x among feasible). Small lambda: good portfolios, few feasible.
- Best lambda (0.1 sigma) is *below* the threshold at which the ground state becomes feasible. Safe proof: J >= 0 on all bitstrings, so lambda = J(any feasible x) suffices - and performs worse than random.
- Two QUBOs identical on feasible points respond oppositely to lowering lambda; the excess-return form reproduces Week 7 slide 23.

## 3. CPLEX - `fig6_cplex` (k = n/4, 1 thread, 60 s limit, 50 instances)
- Explicit sum x = k: optimality proven on 50/50, max 9.1 s, median 2.8 s at n = 90.
- Penalty QUBO: median hits the limit from n = 52; 53-1490x more nodes (median) at n = 28-44. It usually *finds* the optimum but cannot prove it.
- Linearised MILP: exceeds the free edition's 1000-constraint limit from n = 44 (1/5) and at n >= 52 (5/5).
- Also CPLEX = brute force on 450/450 small instances. Relaxation gap 15-50%.

## 4. Classical heuristics - `fig3_scaling`, `fig4_shots`
- Greedy optimal 59%, greedy + local search ~95% (n <= 16). Multi-start local search scales as N^0.42 vs XY complete N^0.68 (N = C(n,k)) and overtakes it around n = 12-14.
- No quantum advantage claim is supportable. SA at n >= 60 used a fixed 4000 evaluations and is not a tuned baseline there.

## 5. Fixed angles - `fig9_transfer`
- Plain transfer of XY-complete angles fails (27% of trained performance at n = 16). Scaling beta by 1/n fixes it: 44x random at n = 16, 62x at n = 20, no per-instance training.
- Beats per-instance training (1.14x) only because COBYLA under-converges: fixed angles reach lower cost on 63% of instances. **Post-hoc follow-up - say so.** Still needs sigma of the objective, estimated by sampling.

## 6. Ablations (n = 12) - `fig8_ablations`
- XY complete wins ~7-17x under all 5 optimiser settings. CVaR 0.25: 33x -> 49x; ring at CVaR 0.05: 5x -> 17x. Depth 8: 58x.
- Starting from current holdings: with the mean objective the optimiser never moves (p = 1 is provably blind to the objective). CVaR mostly rescues it.

## 7. Hardware and noise - `fig5_noise`, `fig7_resources`
- n = 16, k = 4, p = 1 two-qubit gates on ibm_kingston: XY complete 1300, XY ring 991, XY ring from holdings 458, penalty 379. Our Dicke circuit is ~1.6x the published CNOT count, which overstates XY's cost.
- n = 8, p = 2: XY complete 10x -> 3.5x random at Kingston's 0.18% error (beats both penalties on 95%), gone by 0.5%. exp(-eG) predicts feasibility to ~1 point. Depolarising gate noise only; not extrapolated to n = 16.

## 8. Out of sample (2025) - `fig10_oos`
- Tracking error: CPLEX optimum 13.4%, XY best-of-16 13.5%, random best-of-16 14.0%, holdings 14.2%, random 16.0%. In/out rank correlation 0.55. Universe has survivorship bias.

## Common comparison - `results/e9_common.csv` (slide 9)
All 8 methods, same 300 problems, chance (%) of finding the best portfolio within 100 tries: random 32, penalty 47, XY ring 68, XY complete 83, greedy 59, simulated annealing 69, local search 62, CPLEX 100. At 400 tries local search (98) passes XY complete (96). QAOA training not counted as tries.
