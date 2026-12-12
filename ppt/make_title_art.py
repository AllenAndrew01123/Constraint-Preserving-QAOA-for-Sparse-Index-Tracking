"""Title-slide artwork: backdrop, candlesticks (real weekly S&P 100 closes) with an example portfolio line, and a ticker tape."""
import sys, numpy as np, pandas as pd, pathlib
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src")); A = ROOT / "ppt/assets"
from instances import make, bits, feasible_idx, returns
D = "/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts/"
import os
def font(pat, px):
    import matplotlib.font_manager as fm
    for f in os.listdir(D):
        if f.lower().endswith((".ttf", ".otf")):
            try:
                g = ImageFont.truetype(D + f, px)
                if g.getname()[0] == pat and 'Italic' not in g.getname()[1]: return ImageFont.truetype(D + f, px)
            except Exception: pass
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", px)
H = lambda s: tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
BG, INK, GOLD, CORAL, ICE, GREEN, PANEL, MUT = map(H, ("0B1316", "F4F1E8", "F0B840", "F26B5B", "7CB7F0", "3FBF8F", "142025", "A3B5B8"))
P = 180; W, HH = int(13.333 * P), int(7.5 * P); SS = 2; q = P * SS                    # px per inch, supersampled
rng = np.random.default_rng(4)

# ---- backdrop: deep gradient, soft glows, dotted wave floor ----
yy, xx = np.mgrid[0:HH, 0:W] / P; img = np.ones((HH, W, 3)) * np.array(BG)
for cx, cy, rx, ry, col, a in ((10.6, 2.6, 6.2, 4.4, (24, 96, 92), .55), (13.2, .6, 4, 3, (120, 92, 30), .28), (1.5, 8.2, 7, 3, (20, 62, 84), .55)):
    g = a * np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) * 1.6); img = img + g[..., None] * (np.array(col) - img)
bg = Image.fromarray(np.clip(img + rng.normal(0, 1.1, img.shape), 0, 255).astype(np.uint8)).resize((W, HH))
mesh = Image.new("RGBA", (W, HH), (0, 0, 0, 0)); d = ImageDraw.Draw(mesh)
for v in np.linspace(0, 1, 34):                                                        # v=0 far, 1 near
    z = 1 / (.16 + .84 * v); y0 = 4.95 + 2.5 * (.16 / z * 0 + v ** 1.5); n = 150
    for u in np.linspace(-1.25, 1.25, n):
        x = 6.67 + u * 6.67 * (.95 + .9 * v); h = (np.sin(u * 7 + v * 5) + .6 * np.sin(u * 13 - v * 7)) * (.10 + .20 * v); y = y0 - h
        if not (0 <= x <= 13.4): continue
        t = (np.sin(u * 7 + v * 5) + 1) / 2; col = tuple(int(a + (b - a) * t) for a, b in zip((34, 110, 120), (110, 200, 210))); al = int((30 + 105 * t) * (.25 + .75 * v)); r = (.007 + .011 * v) * P
        d.ellipse([x * P - r, y * P - r, x * P + r, y * P + r], fill=col + (al,))
bg.paste(mesh, (0, 0), mesh)
bg.save(A / "title_bg.jpg", quality=93, subsampling=0)

# ---- candlesticks ----
r = returns(); idx = (1 + r["^OEX"] / 100).cumprod(); NW = 58
wk = idx.loc["2023":"2024"]; wk = wk.groupby(wk.index.to_period("W")); O = pd.DataFrame({"hi": wk.max(), "lo": wk.min(), "c": wk.last()}); O["o"] = O.c.shift(); O = O.iloc[-NW:]; O["hi"] = O[["hi", "o"]].max(axis=1); O["lo"] = O[["lo", "o"]].min(axis=1)
def line(seed):                                # a real best 8-of-16 portfolio, rebased to the index at the left edge
    ex = make(16, 8, seed); X = bits(16)[feasible_idx(16, 8)].astype(float); b = X[ex.Jfeas().argmin()]
    v = (1 + r[[t for t, z in zip(ex.names, b) if z]].loc["2023":"2024"].mean(axis=1) / 100).cumprod(); v = v.groupby(v.index.to_period("W")).last().iloc[-NW:]; return v / v.iloc[0] * O.c.iloc[0]
pf = min((line(i) for i in range(20)), key=lambda v: np.abs(v - O.c).max())          # decorative: the closest-looking of the 20 examples
lo, hi = O.lo.min(), max(O.hi.max(), pf.max()); X0, X1, Y0, Y1 = 2.6, 12.75, 6.45, 1.25; xs = np.linspace(X0, X1, NW); step = xs[1] - xs[0]; Yv = lambda v: Y0 + (v - lo) / (hi - lo) * (Y1 - Y0)
fade = lambda x: float(np.clip((x - 2.6) / 4.5, .10, 1))
lay = Image.new("RGBA", (W * SS, HH * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
for x, (_, b) in zip(xs, O.iterrows()):
    col = GREEN if b.c >= b.o else CORAL; a = int(255 * fade(x)); hw = step * .32
    d.rectangle([(x - .012) * q, Yv(b.hi) * q, (x + .012) * q, Yv(b.lo) * q], fill=col + (a,))
    y1, y2 = sorted((Yv(b.c), Yv(b.o))); y2 = max(y2, y1 + .03); d.rounded_rectangle([(x - hw) * q, y1 * q, (x + hw) * q, y2 * q], radius=.018 * q, fill=col + (a,))
ln = Image.new("RGBA", lay.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(ln); ys = Yv(pf.to_numpy()); fx = np.linspace(X0, X1, 900); k = np.interp(fx, xs, ys); k = np.convolve(np.pad(k, 20, mode="edge"), np.hanning(41) / np.hanning(41).sum(), "valid")
for i in range(len(fx) - 1): dl.line([fx[i] * q, k[i] * q, fx[i + 1] * q, k[i + 1] * q], fill=GOLD + (int(255 * fade(fx[i])),), width=int(.04 * q))
rr = .085; dl.ellipse([(X1 - rr) * q, (k[-1] - rr) * q, (X1 + rr) * q, (k[-1] + rr) * q], fill=(255, 226, 150, 255))
down = lambda im: im.resize((W, HH), Image.LANCZOS); lay, ln = down(lay), down(ln); out = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
def glow(im, rad, s): a = im.filter(ImageFilter.GaussianBlur(rad)); al = a.getchannel("A").point(lambda v: min(255, int(v * s))); a.putalpha(al); return a
for g in (glow(lay, 22, 1.3), lay, glow(ln, 26, 2.6), glow(ln, 9, 1.6), ln): out = Image.alpha_composite(out, g)
out.save(A / "title_candles.png"); print("title overlap check: highest candle pixel x<9.2in is y=", min(Yv(b.hi) for x, (_, b) in zip(xs, O.iterrows()) if x < 9.2))

# ---- ticker tape: one loop = 2 slide widths, plus 1 slide width repeated so it scrolls without a seam ----
T = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "JPM", "V", "KO", "DIS", "NKE", "WMT", "BA", "MCD", "XOM", "TSLA", "COST", "INTC"]
yr = ((1 + r.loc["2024"] / 100).prod() - 1) * 100; tp = 150; TW, TH = int(round(26.6667 * tp)), int(.46 * tp); f1, f2 = font("Franklin Gothic Demi", 25), font("Franklin Gothic Book", 25)
tape = Image.new("RGB", (TW, TH), (8, 14, 17)); d = ImageDraw.Draw(tape); cell = TW / len(T)
for i, t in enumerate(T):
    x = i * cell + 22; cy = TH / 2; v = yr[t]; col = GREEN if v >= 0 else CORAL; d.text((x, cy), t, font=f1, fill=INK, anchor="lm"); x += d.textlength(t, font=f1) + 16
    d.polygon([(x, cy + 7), (x + 8, cy - 8), (x + 16, cy + 7)] if v >= 0 else [(x, cy - 7), (x + 8, cy + 8), (x + 16, cy - 7)], fill=col); d.text((x + 24, cy), f"{abs(v):.1f}%", font=f2, fill=col, anchor="lm")
full = Image.new("RGB", (TW + TW // 2, TH)); full.paste(tape, (0, 0)); full.paste(tape.crop((0, 0, TW // 2, TH)), (TW, 0)); ImageDraw.Draw(full).line([0, 0, full.width, 0], fill=(36, 53, 59), width=2); full.save(A / "title_ticker.png")
