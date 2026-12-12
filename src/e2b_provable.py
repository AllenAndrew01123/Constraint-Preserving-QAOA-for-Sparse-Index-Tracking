from e2_main import *
if __name__ == "__main__":
    inst = [(n, k, s) for n in KS for k in KS[n] for s in range(20)]
    d = pmap([(i, dict(method_name="pen_provable", kind="penalty", lam="provable", **B), (1, 2, 3)) for i in inst])
    m = pd.read_csv(ROOT / "results/e2_main.csv"); pd.concat([m[m.method_name != "pen_provable"], d]).to_csv(ROOT / "results/e2_main.csv", index=False)
