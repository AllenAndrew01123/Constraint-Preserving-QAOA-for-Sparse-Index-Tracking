"""Animation for the problem slide: all 15 (candidates, picks) versions, each with the real optimal picks of test problem seed 0."""
import sys, pathlib, io; ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import matplotlib as mpl; mpl.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from PIL import Image
from instances import make, universe, KS
import classical as cl
D = "/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts/"
for f in ("Franklin Gothic Book.ttf", "Franklin Gothic Demi.ttf"):
    try: fm.fontManager.addfont(D + f)
    except Exception: pass
BOOK, DEMI = fm.FontProperties(family=["Franklin Gothic Book", "Arial"]), fm.FontProperties(family=["Franklin Gothic Demi", "Arial"])
BG, PANEL, INK, MUT, GRAY, ICE, GOLD = "#0B1316", "#142025", "#F4F1E8", "#A3B5B8", "#7F9094", "#7CB7F0", "#F0B840"
WI, HI = 7.75, 4.15; U = universe(); fig = plt.figure(figsize=(WI, HI), dpi=140, facecolor=BG); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, WI); ax.set_ylim(HI, 0); ax.axis("off"); R, L = {}, {}
for i, t in enumerate(U):
    x, y = (i % 10) * .7775, .47 + (i // 10) * .369; R[t] = ax.add_patch(plt.Rectangle((x, y), .73, .33, lw=0)); L[t] = ax.text(x + .365, y + .168, t, ha="center", va="center", fontproperties=BOOK); L[t].set_fontsize(10)
head = ax.text(0, .16, "", va="center", fontproperties=DEMI); head.set_fontsize(20)
def frame(n, k, show):
    inst = make(n, k, 0); b, _ = cl.brute(inst); pick = {t for t, v in zip(inst.names, b) if v}; cand = set(inst.names)
    for t in U:
        c, tc = (GOLD, BG) if show and t in pick else (ICE, BG) if t in cand else (PANEL, GRAY); R[t].set_facecolor(c); L[t].set_color(tc)
    head.set_text(f"Pick {k} out of {n}" if show else f"Take a group of {n} stocks"); head.set_color(GOLD if show else ICE); buf = io.BytesIO(); fig.savefig(buf, format="png", facecolor=BG); buf.seek(0); return Image.open(buf).convert("RGB")
V = [(n, k) for n in KS for k in KS[n]]; F, T = [frame(8, 3, True)], [900]          # first frame = what a static view shows
for n, k in V: F += [frame(n, k, False), frame(n, k, True)]; T += [800, 1300]
pal = F[0].quantize(96); G = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in F]
G[0].save(ROOT / "ppt/assets/versions.gif", save_all=True, append_images=G[1:], duration=T, loop=0, disposal=1); print(len(F), sum(T) / 1000, F[0].size)
