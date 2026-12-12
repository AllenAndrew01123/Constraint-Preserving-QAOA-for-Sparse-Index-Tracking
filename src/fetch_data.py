"""Download the S&P 100 universe + index once and freeze it to CSV (all experiments read the CSV)."""
import yfinance as yf, pandas as pd, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
T = """AAPL ABBV ABT ACN ADBE AIG AMD AMGN AMT AMZN AVGO AXP BA BAC BK BKNG BLK BMY BRK-B C CAT CHTR CL CMCSA
COF COP COST CRM CSCO CVS CVX DE DHR DIS DUK EMR FDX GD GE GILD GM GOOG GOOGL GS HD HON IBM INTC INTU ISRG JNJ
JPM KHC KO LIN LLY LMT LOW MA MCD MDLZ MDT MET META MMM MO MRK MS MSFT NEE NFLX NKE NOW NVDA ORCL PEP PFE PG PLTR
PM PYPL QCOM RTX SBUX SCHW SO SPG T TGT TMO TMUS TSLA TXN UNH UNP UPS USB V VZ WFC WMT XOM""".split()
px = yf.download(T + ["^OEX"], start="2021-12-30", end="2026-01-01", auto_adjust=False, progress=False)["Close"]
px.index = px.index.tz_localize(None) if px.index.tz else px.index
bad = px.columns[px.isna().sum() > 0].tolist()
print("shape", px.shape, "dropped (incomplete):", bad)
px = px.drop(columns=bad); assert "^OEX" in px
r = px.pct_change().iloc[1:]
big = r.stack(); print(big[big.abs() > .2].to_string())
px.round(6).to_csv(ROOT / "data/prices.csv")
print(r.index[0], r.index[-1], r.shape)
