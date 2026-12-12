"""Builds ppt/index_tracking_qaoa.pptx. Every number comes from results/*.csv."""
import sys, pathlib, copy, re; ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from lxml import etree
from pptx import Presentation
from pptx.util import Inches as In, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR as T
from pptx.enum.shapes import MSO_SHAPE as S
from pptx.enum.text import PP_ALIGN as AL, MSO_ANCHOR as AN
from pptx.enum.chart import XL_CHART_TYPE as CT, XL_LABEL_POSITION as LP, XL_MARKER_STYLE as MS
from pptx.chart.data import CategoryChartData
from pptx.oxml.ns import qn
from instances import make, returns, universe
import classical as cl
A = ROOT / "ppt/assets"
COL = dict(dk1="0B1316", lt1="F4F1E8", dk2="142025", lt2="A3B5B8", accent1="F0B840", accent2="F26B5B", accent3="7CB7F0", accent4="7F9094", accent5="3FBF8F", accent6="24353B", hlink="7CB7F0", folHlink="A3B5B8")
BG, INK, PANEL, MUT, GOLD, CORAL, ICE, GRAY, GREEN, LINE = T.BACKGROUND_1, T.TEXT_1, T.BACKGROUND_2, T.TEXT_2, T.ACCENT_1, T.ACCENT_2, T.ACCENT_3, T.ACCENT_4, T.ACCENT_5, T.ACCENT_6
HEAD, BODY, HEAVY = "Georgia", "Franklin Gothic Book", "Franklin Gothic Demi"
prs = Presentation(); prs.slide_width, prs.slide_height = In(13.333), In(7.5)

# ---------- theme, master, layouts ----------
def fill(sh, c, line=None):
    if c is None: sh.fill.background()
    else: sh.fill.solid(); sh.fill.fore_color.theme_color = c
    if line is None: sh.line.fill.background()
    else: sh.line.color.theme_color = line; sh.line.width = Pt(1.25)
    sh.shadow.inherit = False
M = prs.slide_master
for rel in M.part.rels.values():
    if rel.reltype.endswith("/theme"):
        th = rel.target_part; x = etree.fromstring(th.blob); ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
        x.set("name", "Trading Desk"); x.find(".//a:clrScheme", ns).set("name", "Trading Desk")
        for k, v in COL.items():
            e = x.find(f".//a:clrScheme/a:{k}", ns); [e.remove(c) for c in list(e)]; etree.SubElement(e, qn("a:srgbClr")).set("val", v)
        x.find(".//a:majorFont/a:latin", ns).set("typeface", HEAD); x.find(".//a:minorFont/a:latin", ns).set("typeface", BODY); th._blob = etree.tostring(x, xml_declaration=True, encoding="UTF-8", standalone=True)
m = M._element; cm = m.find(qn("p:clrMap"))
for a, b in (("bg1", "dk1"), ("tx1", "lt1"), ("bg2", "dk2"), ("tx2", "lt2")): cm.set(a, b)
keep = {"Title Slide", "Title Only"}
for l in list(prs.slide_layouts):
    if l.name not in keep: prs.slide_layouts.remove(l)
LT, LO = [next(l for l in prs.slide_layouts if l.name == n) for n in ("Title Slide", "Title Only")]
def place(sh, x, y, w, h): sh.left, sh.top, sh.width, sh.height = In(x), In(y), In(w), In(h)
def lstyle(sp, size, col="tx1", anchor="b"):
    bp = sp._element.txBody.find(qn("a:bodyPr")); [bp.set(k, "0") for k in ("lIns", "rIns", "tIns", "bIns")]; bp.set("anchor", anchor); [bp.remove(c) for c in list(bp)]; etree.SubElement(bp, qn("a:normAutofit"))
    ls = sp._element.txBody.find(qn("a:lstStyle")); [ls.remove(c) for c in list(ls)]
    p = etree.SubElement(ls, qn("a:lvl1pPr")); p.set("algn", "l"); p.set("marL", "0"); p.set("indent", "0"); etree.SubElement(p, qn("a:buNone")); d = etree.SubElement(p, qn("a:defRPr")); d.set("sz", str(size * 100)); d.set("b", "0"); f = etree.SubElement(d, qn("a:solidFill")); etree.SubElement(f, qn("a:schemeClr")).set("val", col)
for holder in (M, LT, LO):
    for ph in list(holder.placeholders):
        t = ph.placeholder_format.type
        if "DATE" in str(t) or "FOOTER" in str(t) or "SLIDE_NUMBER" in str(t): ph._element.getparent().remove(ph._element)
for ph in M.placeholders:
    if "TITLE" in str(ph.placeholder_format.type): place(ph, .6, .45, 12.1, .85); lstyle(ph, 34, anchor="ctr")
    else: place(ph, .6, 1.6, 12.1, 5)
for ph in LT.placeholders:
    if "TITLE" in str(ph.placeholder_format.type) and "SUB" not in str(ph.placeholder_format.type): place(ph, .6, .75, 10.6, 1.75); lstyle(ph, 48, anchor="t")
    else: place(ph, .6, 2.65, 10, .8); lstyle(ph, 20, "tx2", "t")
for ph in LO.placeholders: place(ph, .6, .45, 12.1, .85); lstyle(ph, 34, anchor="ctr")
def box(where, x, y, w, h): tb = where.add_textbox(In(x), In(y), In(w), In(h)); tf = tb.text_frame; tf.word_wrap = True; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; return tb
def add_on_layout(l):                       # candlestick mark + footer + slide number, once, on the layout
    sh = l.shapes._spTree
    tmp = prs.slides.add_slide(LO); s = tmp.shapes
    for i, (c, y, h, wy, wh) in enumerate(((GREEN, 6.98, .16, 6.93, .27), (CORAL, 6.95, .12, 6.9, .24), (GOLD, 6.86, .22, 6.8, .34))):
        w = s.add_shape(S.RECTANGLE, In(.655 + i * .17), In(wy), In(.016), In(wh)); fill(w, c); b = s.add_shape(S.RECTANGLE, In(.61 + i * .17), In(y), In(.106), In(h)); fill(b, c)
    t = box(s, 1.25, 6.93, 6, .25); r = t.text_frame.paragraphs[0].add_run(); r.text = "COMS 6998 Quantum Optimization"; r.font.size = Pt(11); r.font.color.theme_color = MUT
    c_ = box(s, 8.6, 6.93, 3.55, .25); p = c_.text_frame.paragraphs[0]; p.alignment = AL.RIGHT; r = p.add_run(); r.text = "Edited with Claude"; r.font.size = Pt(11); r.font.color.theme_color = MUT
    n = box(s, 12.2, 6.93, .53, .25); p = n.text_frame.paragraphs[0]; p.alignment = AL.RIGHT
    f = etree.SubElement(p._p, qn("a:fld")); f.set("id", "{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}"); f.set("type", "slidenum"); rp = etree.SubElement(f, qn("a:rPr")); rp.set("lang", "en-US"); rp.set("sz", "1100"); sf = etree.SubElement(rp, qn("a:solidFill")); etree.SubElement(sf, qn("a:schemeClr")).set("val", "tx2"); etree.SubElement(f, qn("a:t")).text = "‹#›"
    for e in list(tmp.shapes._spTree)[2:]:
        if e.find(".//" + qn("p:ph")) is None: sh.append(e)
    sl = prs.slides._sldIdLst; prs.part.drop_rel(sl[-1].rId); sl.remove(sl[-1])
add_on_layout(LO)
for i, e in enumerate(LO.shapes._spTree.iter(qn("p:cNvPr"))): e.set("id", str(100 + i))

# ---------- helpers ----------
def text(where, x, y, w, h, paras, size=16, color=INK, bold=False, align=None, anchor=None, after=0, font=None, name=None):
    """paras: str, or list of paragraphs; a paragraph is str or list of (text, {size,color,bold,font})"""
    tb = box(where, x, y, w, h); tf = tb.text_frame
    if anchor: tf.vertical_anchor = anchor
    if name: tb.name = name
    for i, para in enumerate([paras] if isinstance(paras, str) else paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if align: p.alignment = align
        p.space_after = Pt(after)
        for tx, o in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run(); r.text = tx; r.font.size = Pt(o.get("size", size)); b = o.get("bold", bold); r.font.bold = False; r.font.color.theme_color = o.get("color", color)
            if b: r.font.name = HEAVY                 # real heavy cut: Franklin Gothic Book has no bold
    return tb
def panel(where, x, y, w, h, c=PANEL, line=None):
    r = where.add_shape(S.ROUNDED_RECTANGLE, In(x), In(y), In(w), In(h)); r.adjustments[0] = .12 / min(w, h); fill(r, c, line); return r
def load_script():
    """speaker notes, one entry per slide, from ppt/script.md (the only place the talk is written)"""
    out = []
    for sec in re.split(r"^## Slide \d+: ", (ROOT / "ppt/script.md").read_text(), flags=re.M)[1:]:
        head, body = sec.split("\n", 1); body = re.sub(r"^> (.*)$", r"(\1)", body.strip(), flags=re.M).replace("**", "")
        out.append(f"[{re.search(r'[(](.*)[)]', head).group(1)}]\n{body}")
    return out
SCRIPT = load_script()
def slide(title, layout=None):
    s = prs.slides.add_slide(layout or LO); s.shapes.title.text = title; s.notes_slide.notes_text_frame.text = SCRIPT[len(prs.slides) - 1]; return s
def descr(sh, t): sh._element.find(".//" + qn("p:cNvPr")).set("descr", t)
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
def transition(s):
    e = etree.fromstring(f'<p:transition xmlns:p="{P_NS}" spd="med"><p:fade/></p:transition>'); s._element.find(qn("p:clrMapOvr")).addnext(e)
def animate(s, steps, loop=None):
    """steps: list of click steps; a step is (shapes, effect, auto). auto=True plays on its own after the slide appears."""
    k = [2]; nid = lambda: (k.__setitem__(0, k[0] + 1), k[0])[1]; out, bld = "", ""
    for shapes, eff, auto in steps:
        pid, sub, filt, dur = {"fade": (10, 0, "fade", 500), "wipe": (22, 8, "wipe(left)", 1400 if auto else 800)}[eff]; inner = ""
        g, d = nid(), nid()
        for j, sh in enumerate(shapes):
            tag = etree.QName(sh._element).localname; grp = ""
            if tag == "graphicFrame": grp = ' grpId="0"'; bld += f'<p:bldGraphic spid="{sh.shape_id}" grpId="0"><p:bldAsOne/></p:bldGraphic>'
            elif tag == "sp": grp = ' grpId="0"'; bld += f'<p:bldP spid="{sh.shape_id}" grpId="0"/>'
            tgt = f'<p:tgtEl><p:spTgt spid="{sh.shape_id}"/></p:tgtEl>'; node = "withEffect" if j else ("afterEffect" if auto else "clickEffect"); a, b, c = nid(), nid(), nid()
            inner += f'<p:par><p:cTn id="{a}" presetID="{pid}" presetClass="entr" presetSubtype="{sub}" fill="hold"{grp} nodeType="{node}"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst><p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>{tgt}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set><p:animEffect transition="in" filter="{filt}"><p:cBhvr><p:cTn id="{c}" dur="{dur}"/>{tgt}</p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>'
        if loop and not out:                      # endless motion path that starts with the first (automatic) step
            lsh, path, ms = loop; a, b = nid(), nid()
            inner += f'<p:par><p:cTn id="{a}" presetID="0" presetClass="path" presetSubtype="0" repeatCount="indefinite" fill="hold" nodeType="withEffect"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst><p:animMotion origin="layout" path="{path}" pathEditMode="relative" ptsTypes="AA"><p:cBhvr><p:cTn id="{b}" dur="{ms}" fill="hold"/><p:tgtEl><p:spTgt spid="{lsh.shape_id}"/></p:tgtEl><p:attrNameLst><p:attrName>ppt_x</p:attrName><p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr></p:animMotion></p:childTnLst></p:cTn></p:par>'
        trig = '<p:cond delay="indefinite"/>' + ('<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>' if auto else "")
        out += f'<p:par><p:cTn id="{g}" fill="hold"><p:stCondLst>{trig}</p:stCondLst><p:childTnLst><p:par><p:cTn id="{d}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{inner}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>'
    sld = '<p:tgtEl><p:sldTgt/></p:tgtEl>'
    xml = f'<p:timing xmlns:p="{P_NS}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{out}</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0">{sld}</p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0">{sld}</p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>{"<p:bldLst>" + bld + "</p:bldLst>" if bld else ""}</p:timing>'
    s._element.append(etree.fromstring(xml))
def axis(ax, size=14, grid=False, vis=True, fmt=None):
    ax.visible = vis; ax.has_major_gridlines = grid
    if grid: ax.major_gridlines.format.line.color.theme_color = LINE; ax.major_gridlines.format.line.width = Pt(.75)
    if vis:
        ax.tick_labels.font.size = Pt(size); ax.tick_labels.font.color.theme_color = MUT; ax.format.line.color.theme_color = LINE
        if fmt: ax.tick_labels.number_format = fmt; ax.tick_labels.number_format_is_linked = False
def axtitle(ax, t):
    ax.has_title = True; tf = ax.axis_title.text_frame; tf.text = t; f = tf.paragraphs[0].runs[0].font; f.size = Pt(13); f.bold = False; f.color.theme_color = MUT
def chart(s, kind, x, y, w, h, cats, series, alt):
    cd = CategoryChartData(); cd.categories = cats
    for n, v in series: cd.add_series(n, v)
    gf = s.shapes.add_chart(kind, In(x), In(y), In(w), In(h), cd); c = gf.chart; c.has_legend = False; c.has_title = False; c.font.size = Pt(14); c.font.color.theme_color = MUT; descr(gf, alt); return gf, c
def style_line(ser, col, width=3, marker=MS.CIRCLE, dash=None):
    ser.smooth = False; ser.format.line.color.theme_color = col; ser.format.line.width = Pt(width); ser.marker.style = marker
    if marker != MS.NONE: ser.marker.size = 9; ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.theme_color = col; ser.marker.format.line.fill.background()
    if dash: ser.format.line.dash_style = dash
def endlabel(ser, idx, t, col, pos):
    dl = ser.points[idx].data_label; tf = dl.text_frame; tf.text = t; r = tf.paragraphs[0].runs[0].font; r.size = Pt(14); r.bold = False; r.name = HEAVY; r.color.theme_color = col; dl.position = pos
def plot_area(c, x, y, w, h):
    pa = c._chartSpace.find(".//" + qn("c:plotArea")); l = pa.find(qn("c:layout"))
    if l is None: l = etree.Element(qn("c:layout")); pa.insert(0, l)
    [l.remove(e) for e in list(l)]; ml = etree.SubElement(l, qn("c:manualLayout"))
    for k, v in (("layoutTarget", "inner"), ("xMode", "edge"), ("yMode", "edge"), ("x", x), ("y", y), ("w", w), ("h", h)): etree.SubElement(ml, qn("c:" + k)).set("val", str(v))

# ---------- numbers ----------
from math import comb
from instances import bits, feasible_idx, KS
gm = lambda v: float(np.exp(np.log(v).mean())); m2 = pd.read_csv(ROOT / "results/e2_main.csv"); m3 = m2[m2.p == 3]; enh = m3.groupby("method_name").enh.apply(gm)
W = m3.pivot(index=["n", "k", "seed"], columns="method_name", values=["p_opt", "p_feas", "p_opt_cond"])
tot, fx, qx = [gm(W[c].xy_complete / W[c].pen_tuned) for c in ("p_opt", "p_feas", "p_opt_cond")]; ratio = W.p_opt.xy_complete / W.p_opt.pen_tuned; wins = int((ratio > 1).sum()); ver = ratio.groupby(["n", "k"]).apply(gm); print("ratio", tot, fx, qx, "wins", wins, "by version", ver.min(), ver.max())
cm = pd.read_csv(ROOT / "results/e9_common.csv"); at100 = 100 * cm[cm.B == 100].pivot_table(index="method", columns=["n", "k"], values="hit"); avg100 = 100 * cm[cm.B == 100].groupby("method").hit.mean(); curve = 100 * cm.pivot_table(index="B", columns="method", values="hit")
assert (cm[cm.B == 100].groupby("method").size() == 300).all() and (at100.loc["xy_complete"] > at100.loc["pen_tuned"]).all() and (at100.loc["xy_ring"] > at100.loc["pen_tuned"]).all()
z = pd.read_csv(ROOT / "results/e6_noise.csv"); z = 100 * z[(z.p == 2) & (z.ro == 0)].groupby(["eps", "method_name"]).p_opt.mean().unstack(); eps = [0, 3e-4, 1e-3, z.index[np.argmin(abs(z.index - .0018))], 5e-3, 1e-2]

# ---------- 1 intro ----------
s = slide("Constraint-preserving QAOA\nfor sparse index tracking", LT)
s.placeholders[1].text = "Can we track the S&P 100 using only a few stocks?"
text(s.shapes, .6, 3.2, 8, .35, [[("Allen Andrew", dict(bold=True)), ("     COMS 6998 Quantum Optimization", dict(color=MUT))]], 18)
bgp = s.shapes.add_picture(str(A / "title_bg.jpg"), 0, 0, prs.slide_width, prs.slide_height); cnd = s.shapes.add_picture(str(A / "title_candles.png"), 0, 0, prs.slide_width, prs.slide_height)
for p_ in (cnd, bgp): s.shapes._spTree.remove(p_._element); s.shapes._spTree.insert(2, p_._element)      # behind the text
tick = s.shapes.add_picture(str(A / "title_ticker.png"), 0, In(7.04), In(40), In(.46))
text(s.shapes, 9.2, 6.66, 3.53, .25, "Edited with Claude", 11, MUT, align=AL.RIGHT)
descr(bgp, "Decorative dark backdrop"); descr(cnd, "Decorative candlestick chart of the S&P 100 with a gold portfolio line"); descr(tick, "Decorative stock ticker tape")
animate(s, [([cnd], "wipe", True)], loop=(tick, "M 0 0 L -2 0 E", 70000)); transition(s)

# ---------- 2 problem ----------
s = slide("The problem: owning the whole index is hard")
text(s.shapes, .6, 1.36, 12.1, .9, [[("Today: ", dict(color=MUT)), ("the S&P 100 is 100 big US companies, which is a lot to buy and manage.", {})], [("Can we pick just a few stocks that closely track the whole index?", dict(bold=True, color=GOLD, size=22))]], 20, after=3)
pic = s.shapes.add_picture(str(A / "versions.gif"), In(.6), In(2.5), In(7.75)); descr(pic, "Animation over a grid of 100 stocks: for each of 15 combinations, a random group turns blue, then the best picks turn gold, for example 3 out of 8")
text(s.shapes, 8.85, 2.47, 3.9, .4, "How each test works", 20, INK, True)
for y, col, h, b in ((3.1, PANEL, "1. Start with all 100", "The whole S&P 100."), (4.1, ICE, "2. Take a small group", "8 to 16 random stocks. 100 is too many to simulate (one qubit each)."), (5.4, GOLD, "3. Pick the best few", "The ones that together move most like the index.")):
    b_ = s.shapes.add_shape(S.RECTANGLE, In(8.85), In(y + .04), In(.6), In(.28)); fill(b_, col, LINE if col == PANEL else None); text(s.shapes, 9.65, y, 3.1, 1.1, [[(h, dict(size=18, bold=True, color=INK if col == PANEL else col))], [(b, dict(size=15))]], after=2)
transition(s)

# ---------- 3 brute force ----------
s = slide("Why not just check every portfolio?")
text(s.shapes, .6, 1.45, 7.8, .4, "Time to check every portfolio, at 1 million per second", 18, INK, True)
ns = [20, 40, 60, 80, 100]; lab = ["instant", "14 minutes", "1.7 years", "112,000 years", "7.7 billion years"]
gf, c = chart(s, CT.COLUMN_CLUSTERED, .5, 1.9, 7.9, 4.75, [str(n) for n in ns], [("Possible portfolios", [comb(n, n // 4) for n in ns])], "Column chart of time to brute-force: 20 stocks instant, 40 stocks 14 minutes, 60 stocks 1.7 years, 80 stocks 112,000 years, 100 stocks 7.7 billion years")
axis(c.value_axis, vis=False); axis(c.category_axis, 16); c.category_axis.tick_labels.font.color.theme_color = INK; axtitle(c.category_axis, "Number of candidate stocks, picking a quarter (log scale)")
sc = c.value_axis._element.find(qn("c:scaling")); lb = etree.Element(qn("c:logBase")); lb.set("val", "10"); sc.insert(0, lb); c.value_axis.minimum_scale = 1; c.value_axis.maximum_scale = 1e27
pl = c.plots[0]; pl.gap_width = 45
for i, l in enumerate(lab):
    pt = pl.series[0].points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.theme_color = ICE if i < 2 else CORAL; dl = pt.data_label; dl.position = LP.OUTSIDE_END; tf = dl.text_frame; tf.text = l; q = tf.paragraphs[0].runs[0].font; q.size = Pt(15); q.name = HEAVY; q.color.theme_color = INK
g = s.shapes.add_group_shape(); panel(g.shapes, 8.75, 1.5, 4.0, 2.35); text(g.shapes, 9.05, 1.7, 3.4, .4, "Fine for small problems", 20, ICE, True); text(g.shapes, 9.05, 2.2, 3.45, 1.5, "Mine have at most 12,870 portfolios, so I used brute force to double-check my answers.", 19)
panel(g.shapes, 8.75, 4.1, 4.0, 2.35); text(g.shapes, 9.05, 4.3, 3.4, .4, "Too slow at real size", 20, CORAL, True); text(g.shapes, 9.05, 4.75, 3.45, 1.6, "So we need a smarter search. Can QAOA be one? I test it against classical methods.", 19)
animate(s, [([gf], "wipe", True), ([g], "fade", False)]); transition(s)

# ---------- 4-7 methods ----------
import matplotlib as mpl; mpl.use("Agg"); import matplotlib.pyplot as plt
from runner import build
HEXC = {INK: "#F4F1E8", CORAL: "#F26B5B", GOLD: "#F0B840", ICE: "#7CB7F0", MUT: "#A3B5B8"}
from pptx.enum.shapes import MSO_CONNECTOR
def eq(s, name, x, yc, parts, size=23, alt="", cx=None):
    """parts: [(mathtext, color, label or None)]; drawn on one baseline, vertically centred on yc; labels go under their part"""
    with mpl.rc_context({"mathtext.fontset": "stix"}):
        fig = plt.figure(figsize=(14, 2), dpi=300); rd = fig.canvas.get_renderer(); px = 60; spans = []; y0, y1 = 1e9, -1e9
        for tx_, col, lab, *pad in parts:
            px += 300 * (pad[0] if pad else 0)
            t_ = fig.text(px / 4200, .5, f"${tx_}$", fontsize=size, color=HEXC[col], va="baseline"); bb = t_.get_window_extent(rd); spans.append((bb.x0, bb.x1, lab, col)); px = bb.x1 + 3 * size / 23 * 4; y0, y1 = min(y0, bb.y0), max(y1, bb.y1)
        x1 = max(b for _, b, _, _ in spans); box_ = mpl.transforms.Bbox([[54 / 300, y0 / 300 - .03], [x1 / 300 + .04, y1 / 300 + .03]]); fn = A / f"eq_{name}.png"; fig.savefig(fn, transparent=True, bbox_inches=box_, pad_inches=0); plt.close(fig)
    w_, h_ = box_.width, box_.height; x = x if cx is None else cx - w_ / 2; pic = s.shapes.add_picture(str(fn), In(x), In(yc - h_ / 2), In(w_), In(h_)); descr(pic, alt or name)
    for a_, b_, lab, col in spans:
        if lab: cx = x + ((a_ + b_) / 2 - 54) / 300; text(s.shapes, cx - 1.5, yc + h_ / 2 + .0, 3.0, .26, lab, 13, col, align=AL.CENTER)
    return w_, h_
def picks_chart(s, x, y, w, h, vals, col, cats):
    gf, c = chart(s, CT.COLUMN_CLUSTERED, x, y, w, h, cats, [("Share of tries", vals)], "Column chart: share of tries by number of stocks picked; the rule is exactly 3"); axis(c.value_axis, vis=False); c.value_axis.minimum_scale = 0; c.value_axis.maximum_scale = max(vals) * 1.2; axis(c.category_axis, 14); pl = c.plots[0]; pl.gap_width = 30
    for q_, v in enumerate(vals):
        pt = pl.series[0].points[q_]; pt.format.fill.solid(); pt.format.fill.fore_color.theme_color = col
        if q_ != 3: pt.format.fill.fore_color.brightness = -.6
        dl = pt.data_label; dl.position = LP.OUTSIDE_END; tf = dl.text_frame; tf.text = f"{v:.0f}%"; fo = tf.paragraphs[0].runs[0].font; fo.size = Pt(15); fo.name = HEAVY; fo.color.theme_color = INK if q_ == 3 else MUT
    return gf, c
hw = bits(12).sum(1); HP = []
for r_ in m3[(m3.n == 12) & (m3.k == 3) & (m3.method_name == "pen_tuned")].itertuples(): HP.append(np.bincount(hw, weights=build(make(12, 3, r_.seed), dict(kind="penalty", lam=.1)).probs(np.array([float(v) for v in r_.theta.split()])), minlength=13))
HP = 100 * np.mean(HP, 0); print("penalty picks, 3 of 12:", HP.round(1))

def what(s, t): text(s.shapes, .6, 1.42, 12.1, .4, [[("What we do:  ", dict(bold=True, color=GOLD)), (t, {})]], 19, name="What we do")
def dots(s, cx, y, pattern, col, d=.3, pitch=.44, ring=()):
    """row of stocks centred on cx; '1' = picked; ring = positions that just changed"""
    g = s.shapes.add_group_shape(); descr(g, f"{pattern.count('1')} of {len(pattern)} stocks picked"); x0 = cx - (pitch * (len(pattern) - 1) + d) / 2
    for q_, ch in enumerate(pattern):
        o = g.shapes.add_shape(S.OVAL, In(x0 + q_ * pitch), In(y), In(d), In(d)); fill(o, col if ch == "1" else BG, INK if q_ in ring else (col if ch == "1" else GRAY))
        if q_ in ring: o.line.width = Pt(2.75)
def med_angles(method): return np.median([[float(v) for v in th.split()] for th in m3[m3.method_name == method].theta], 0)
def angles(v): return ",  ".join(f"{q_:.2f}".replace("-0.00", "0.00").replace("-", "−") for q_ in v)
def circuit(s, cards, names, rows):
    """three step cards: (heading, color, mathtext, [two lines]); rows: (label, method, mix color) -> trained angles under Mark and Mix"""
    for q_, ((h_, col, tx_, lines), nm) in enumerate(zip(cards, names)):
        x = .6 + q_ * 2.6; panel(s.shapes, x, 2.15, 2.4, 2.1); text(s.shapes, x, 2.3, 2.4, .35, [[(f"{q_ + 1}. ", dict(color=MUT)), (h_, dict(bold=True, color=col))]], 18, align=AL.CENTER)
        eq(s, nm, None, 3.03, [(tx_, col, None)], 22, h_, cx=x + 1.2); text(s.shapes, x + .1, 3.48, 2.2, .6, lines, 15, align=AL.CENTER)
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, In(3.2), In(4.38), In(8.2), In(4.38)); ln.line.color.theme_color = GRAY; ln.line.width = Pt(1.5)
    text(s.shapes, 3.2, 4.45, 5.0, .3, "repeat 3 times with these angles, then measure", 14, MUT, align=AL.CENTER)
    for q_, (lab, method, col) in enumerate(rows):
        y = 4.9 + q_ * .34; th = med_angles(method); print("angles", method, th.round(3)); text(s.shapes, .6, y, 2.5, .3, lab, 15, MUT)
        for x, sym, v, c_ in ((3.2, "γ", th[:3], ICE), (5.8, "β", th[3:], col)): text(s.shapes, x, y, 2.4, .3, [[(sym + ":  ", dict(bold=True)), (angles(v), {})]], 15, c_, align=AL.CENTER)

# --- 4: penalty, the idea
s = slide("Penalty QAOA: break the rule, pay a fine")
what(s, "score every portfolio, and add a fine if it doesn’t pick exactly k stocks. Lowest total wins.")
eq(s, "p1", None, 2.72, [(r"\min_x", INK, None), (r"\frac{252}{T}\,\sum_t\left(\frac{1}{k}\,\sum_i\,r_{ti}\,x_i-I_t\right)^2", ICE, "gap from the index", .12), (r"+", INK, None, .2), (r"\kappa\,\frac{\mathrm{stocks\ replaced}}{k}", MUT, "trading cost", .2), (r"+", INK, None, .2), (r"\lambda\left(\sum_i\,x_i-k\right)^2", CORAL, "the fine", .2)], 28, "minimize 252/T times the sum over days of (portfolio return minus index return) squared, plus kappa times stocks replaced over k, plus lambda times (stocks picked minus k) squared", cx=6.67)
text(s.shapes, .6, 4.05, 12.1, .35, [[("Example: the rule is 3 stocks", dict(bold=True)), ("    ● means we pick that stock (xᵢ = 1)", dict(color=MUT, size=15))]], 18)
for q_, (pat, head, fine, col) in enumerate((("10010000", "Picks 2", "fine = λ", CORAL), ("10010100", "Picks 3", "no fine", GREEN), ("11010110", "Picks 5", "fine = 4λ", CORAL))):
    x = .6 + q_ * 4.13; panel(s.shapes, x, 4.55, 3.84, 1.5); dots(s, x + 1.92, 4.8, pat, col); text(s.shapes, x, 5.38, 3.84, .4, [[(head + ":  ", {}), (fine, dict(bold=True, color=col))]], 20, align=AL.CENTER)
text(s.shapes, .6, 6.28, 12.1, .3, "λ sets how big the fine is. Too small: the rule gets broken. Too big: the fine drowns out the score.", 15, MUT)
transition(s)

# --- 5: penalty, the circuit
s = slide("Penalty QAOA: how it runs")
what(s, "start with every portfolio at once, then make the low-score ones more likely.")
circuit(s, (("Start", INK, r"|+\rangle^{\otimes n}", ["every possible", "portfolio"]), ("Mark", ICE, r"e^{-i\gamma H_C}", ["tag each one", "by its score"]), ("Mix", CORAL, r"e^{-i\beta\,\Sigma_i X_i}", ["flip stocks", "in and out"])), ("p_start", "p_mark", "p_mix"), (("Typical angles found", "pen_tuned", CORAL),))
text(s.shapes, 5.6, 5.75, 2.6, .55, ["the score and fine,", "written for qubits"], 15, MUT, anchor=AN.MIDDLE)
eq(s, "p_ising", .6, 6.08, [(r"x_i=\frac{1-Z_i}{2}", INK, None), (r"\Rightarrow", MUT, None, .2), (r"H_C=\sum_i h_iZ_i+\sum_{i<j}J_{ij}Z_iZ_j", ICE, None, .2)], 21, "x_i = (1 - Z_i)/2 gives the Ising cost Hamiltonian H_C = sum h_i Z_i + sum J_ij Z_i Z_j")
text(s.shapes, 8.7, 2.2, 4.0, .35, "How many stocks does it pick?", 18, INK, True); text(s.shapes, 8.7, 2.55, 4.0, .3, "Rule: pick 3 of 12 (simulated)", 14, MUT)
gf, c = picks_chart(s, 8.5, 2.85, 4.4, 2.75, [round(float(v), 1) for v in HP[:6]], CORAL, [str(q_) for q_ in range(6)]); axtitle(c.category_axis, "Number of stocks picked")
text(s.shapes, 8.7, 5.85, 4.0, .4, [[(f"Only {HP[3]:.0f}% of tries follow the rule", dict(bold=True, color=CORAL))]], 19)
transition(s)

# --- 6: XY, the idea
s = slide("XY QAOA: the rule can’t be broken")
what(s, "swap stocks instead of flipping them, so the number picked never changes.")
eq(s, "x1", None, 2.55, [(r"\min_x\;\;f(x)", ICE, "gap + trading cost, no fine"), (r"\mathrm{with}", MUT, None, .7), (r"\sum_i\,x_i=k", GOLD, "kept by the circuit", .5)], 28, "minimize f(x) with the number of stocks picked equal to k", cx=6.67)
for x, head, col, tx_, nm, aft, ring, cnt, verdict in ((.6, "Penalty QAOA flips", CORAL, r"|0\rangle\leftrightarrow|1\rangle", "x_flip", "10110100", (2,), "4 picked", "Rule broken"), (6.82, "XY QAOA swaps", GOLD, r"|10\rangle\leftrightarrow|01\rangle", "x_swap", "10100100", (2, 3), "3 picked", "Rule kept")):
    panel(s.shapes, x, 3.65, 5.9, 2.75); text(s.shapes, x + .3, 3.85, 3.4, .4, head, 19, col, True); eq(s, nm, None, 4.04, [(tx_, col, None)], 21, head, cx=x + 4.75)
    dots(s, x + 2.25, 4.5, "10010100", col); text(s.shapes, x + 4.2, 4.5, 1.5, .3, "3 picked", 16, anchor=AN.MIDDLE)
    a_ = s.shapes.add_shape(S.DOWN_ARROW, In(x + 2.12), In(4.93), In(.26), In(.28)); fill(a_, GRAY)
    dots(s, x + 2.25, 5.34, aft, col, ring=ring); text(s.shapes, x + 4.2, 5.34, 1.5, .3, cnt, 16, anchor=AN.MIDDLE)
    text(s.shapes, x + .3, 5.88, 5.3, .35, verdict, 18, col, True)
transition(s)

# --- 7: XY, the circuit
s = slide("XY QAOA: how it runs")
what(s, "start with only the portfolios that follow the rule, and swap between them.")
circuit(s, (("Start", INK, r"|D^n_k\rangle", ["only portfolios", "with k stocks"]), ("Mark", ICE, r"e^{-i\gamma H_C}", ["tag each one by", "its score (no fine)"]), ("Mix", GOLD, r"e^{-i\beta(X_iX_j+Y_iY_j)/2}", ["swap stocks", "i and j"])), ("x_start", "x_mark", "x_mix"), (("Ring angles", "xy_ring", GOLD), ("Complete angles", "xy_complete", GOLD)))
text(s.shapes, 3.2, 5.82, 5.0, .55, ["Dicke state: an equal mix of", "all portfolios with k stocks"], 15, MUT, anchor=AN.MIDDLE)
eq(s, "x_dicke", .6, 6.15, [(r"|D^n_k\rangle\,=\,\frac{1}{\sqrt{\binom{n}{k}}}\sum_{|x|=k}|x\rangle", INK, None)], 21, "Dicke state: equal superposition of all bitstrings with exactly k ones")
text(s.shapes, 8.7, 2.2, 4.0, .35, "Which stocks can swap?", 18, INK, True); text(s.shapes, 8.7, 2.55, 4.0, .3, "I tested both versions", 14, MUT)
def wheel(cx, cy, R, pairs):
    P_ = [(cx + R * np.sin(2 * np.pi * q_ / 8), cy - R * np.cos(2 * np.pi * q_ / 8)) for q_ in range(8)]; g = s.shapes.add_group_shape(); descr(g, f"8 stocks in a circle with {len(pairs)} possible swaps")
    for a_, b_ in pairs: ln = g.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, In(P_[a_][0]), In(P_[a_][1]), In(P_[b_][0]), In(P_[b_][1])); ln.line.color.theme_color = GOLD; ln.line.color.brightness = -.35; ln.line.width = Pt(1.5)
    for q_, (px_, py_) in enumerate(P_): o = g.shapes.add_shape(S.OVAL, In(px_ - .13), In(py_ - .13), In(.26), In(.26)); fill(o, GOLD if q_ in (0, 3, 5) else PANEL, GOLD if q_ in (0, 3, 5) else GRAY)
wheel(9.6, 3.95, .8, [(q_, (q_ + 1) % 8) for q_ in range(8)]); wheel(11.8, 3.95, .8, [(a_, b_) for a_ in range(8) for b_ in range(a_ + 1, 8)])
for cx, h_, b_ in ((9.6, "Ring", "neighbors only"), (11.8, "Complete", "any two stocks")): text(s.shapes, cx - 1.1, 4.98, 2.2, .6, [[(h_, dict(bold=True, color=GOLD, size=17))], [(b_, dict(size=14))]], align=AL.CENTER)
text(s.shapes, 8.7, 5.85, 4.0, .4, [[("100% of tries follow the rule", dict(bold=True, color=GOLD))]], 19)
transition(s)

# ---------- 8 setup ----------
s = slide("Setup: the data and the test problems")
text(s.shapes, .6, 1.42, 12, .35, "Real daily S&P 100 prices: which year is used for what", 18, INK, True)
for x, wd, yr, lines, main in ((.6, 3.9, "2022", ("Sets the stocks I already own,", "since replacing them costs a little"), False), (4.6, 4.2, "2023–24", ("Main problem: pick the stocks that", "best follow the index"), True), (8.9, 3.8, "2025", ("Final check: do the picks", "still work on new data?"), False)):
    o = s.shapes.add_shape(S.PENTAGON, In(x), In(1.88), In(wd), In(1.12)); o.adjustments[0] = .16; fill(o, GOLD if main else PANEL)
    text(s.shapes, x + .22, 2.02, wd - .45, 1.0, [[(yr, dict(size=20, bold=True, color=BG if main else GOLD))]] + [[(l_, dict(size=14.5, color=BG if main else INK))] for l_ in lines], 14.5)
text(s.shapes, .6, 3.32, 12, .35, "How I built 300 test problems", 18, INK, True)
for x, num, head, sub, why in ((.6, "5", "group sizes", "8, 10, 12, 14 or 16 stocks", "Why: to test bigger problems"), (4.02, "3", "amounts to pick", "a quarter, a third or half", "Why: to test different rules"), (7.44, "20", "random groups", "for each of the 15 sizes", "Why: it’s not one lucky case")):
    panel(s.shapes, x, 3.8, 3.0, 1.55); text(s.shapes, x + .2, 3.9, 2.7, .55, [[(num + " ", dict(size=30, bold=True, color=GOLD)), (head, dict(size=17, bold=True))]]); text(s.shapes, x + .2, 4.5, 2.7, .3, sub, 15); text(s.shapes, x + .2, 4.88, 2.75, .3, why, 15, GOLD)
for x, o_ in ((3.6, "×"), (7.02, "×"), (10.44, "=")): text(s.shapes, x, 4.3, .42, .5, o_, 26, MUT, align=AL.CENTER, anchor=AN.MIDDLE)
panel(s.shapes, 10.86, 3.8, 1.84, 1.55, GOLD); text(s.shapes, 10.86, 4.0, 1.84, 1.1, [[("300", dict(size=34, bold=True, color=BG))], [("test problems", dict(size=16, color=BG))]], align=AL.CENTER)
ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, In(.6), In(5.5), In(7.02), In(5.5)); ln.line.color.theme_color = GRAY; ln.line.width = Pt(1.5)
text(s.shapes, .6, 5.57, 6.42, .3, "5 × 3 = 15 sizes, such as “pick 3 out of 10”", 14, MUT, align=AL.CENTER)
text(s.shapes, .6, 6.2, 12.1, .35, [[("One test problem:  ", dict(bold=True, color=GOLD)), ("take 10 random S&P 100 stocks, and find the 3 that best follow the index.", {})]], 17)
transition(s)

# ---------- 9 results ----------
s = slide("Results: XY beats the penalty at every size")
text(s.shapes, .6, 1.38, 12.1, .4, [[("Chance of finding the best portfolio within 100 tries, in %", dict(bold=True)), ("   (2023–24 data, average of 20 problems per box)", dict(color=MUT, size=15))]], 18)
rows = [("random", "Random guess", MUT), ("pen_tuned", "Penalty QAOA", CORAL), ("xy_ring", "XY QAOA, ring", GOLD), ("xy_complete", "XY QAOA, complete", GOLD), ("greedy", "Greedy", ICE), ("sa", "Simulated annealing", ICE), ("ls", "Local search", ICE), ("cplex", "CPLEX (answer key)", ICE)]
layout = []                                   # one entry per table column: ("label",) | ("gap",) | (n, k) | ("avg",)
for n in KS: layout += [("gap",)] + [(n, k) for k in KS[n]]
layout = [("label",)] + layout + [("gap",), ("avg",)]; wid = {"label": 2.3, "gap": .09, "avg": .85}; w = [wid.get(c[0], .559) for c in layout]; RH = .41
tb = s.shapes.add_table(len(rows) + 2, len(layout), In(.6), In(1.88), In(sum(w)), In(RH * (len(rows) + 2))); t = tb.table; descr(tb, "Heat table: chance of finding the best portfolio within 100 tries for 8 methods across 15 problem sizes. XY QAOA beats penalty QAOA in every column.")
tp = tb._element.find(".//" + qn("a:tblPr")); [tp.attrib.pop(k, None) for k in ("firstRow", "bandRow")]; tp.find(qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
for j, x in enumerate(w): t.columns[j].width = In(x)
for r_ in t.rows: r_.height = In(RH)
for r_ in range(len(rows) + 2):
    for j in range(len(layout)):
        ce = t.cell(r_, j); ce.margin_left = ce.margin_right = ce.margin_top = ce.margin_bottom = 0; ce.vertical_anchor = AN.MIDDLE; ce.fill.background(); ce.text_frame.paragraphs[0].font.size = Pt(8)
def put(i, j, tx_, col, sz=16, b=False, al=AL.CENTER):
    p = t.cell(i, j).text_frame.paragraphs[0]; p.alignment = al; q = p.add_run(); q.text = tx_; q.font.size = Pt(sz); q.font.color.theme_color = col; q.font.bold = False
    if b: q.font.name = HEAVY
def heat(i, j, v, b=False):
    ce = t.cell(i, j); ce.fill.solid(); ce.fill.fore_color.theme_color = GOLD; ce.fill.fore_color.brightness = -.85 * (1 - v / 100); put(i, j, f"{v:.0f}", BG if v > 52 else INK, 16, b)
for n in KS: j0 = layout.index((n, KS[n][0])); t.cell(0, j0).merge(t.cell(0, j0 + len(KS[n]) - 1)); put(0, j0, f"{n} stocks", INK, 15, True)
put(1, 0, "Number picked:", MUT, 14, al=AL.LEFT); ja = layout.index(("avg",)); put(0, ja, "All 300", INK, 15, True)
for j, c_ in enumerate(layout):
    if isinstance(c_[0], int): put(1, j, str(c_[1]), MUT, 15)
for i, (key, nm_, col) in enumerate(rows):
    put(i + 2, 0, nm_, col, 16, True, AL.LEFT); heat(i + 2, ja, avg100[key], True)
    for j, c_ in enumerate(layout):
        if isinstance(c_[0], int): heat(i + 2, j, at100.loc[key, c_])
h = text(s.shapes, .6, 6.18, 12.1, .4, [[("XY beats the penalty in all 15 sizes. ", dict(bold=True, color=GOLD)), (f"On any single try, it is {tot:.1f}× more likely to find the best.", {})]], 16)
animate(s, [([s.shapes[-1]], "fade", False)]); transition(s)

# ---------- 10 limits ----------
s = slide("But quantum isn’t ahead yet")
text(s.shapes, .6, 1.5, 5.8, .4, "With more tries, local search catches XY", 18, INK, True); text(s.shapes, .6, 1.9, 5.8, .35, "Chance of finding the best, tested from 25 to 400 tries", 14, MUT)
BS = [25, 50, 100, 200, 400]; gf1, c = chart(s, CT.LINE_MARKERS, .45, 2.3, 6.0, 3.75, [str(b) for b in BS], [(n_, [round(curve.loc[b, k_], 1) for b in BS]) for n_, k_ in (("XY QAOA", "xy_complete"), ("Local search", "ls"), ("Penalty QAOA", "pen_tuned"), ("Random guess", "random"))], "Line chart: chance of finding the best portfolio against number of tries, for XY, local search, penalty and random guessing")
axis(c.value_axis, 13, True, fmt='0"%"'); c.value_axis.format.line.fill.background(); axis(c.category_axis, 13); axtitle(c.category_axis, "Number of tries"); c.value_axis.maximum_scale = 100; c.value_axis.minimum_scale = 0; c.value_axis.major_unit = 25
for i, (col, mk) in enumerate(((GOLD, MS.CIRCLE), (ICE, MS.SQUARE), (CORAL, MS.TRIANGLE), (GRAY, MS.DIAMOND))): style_line(c.plots[0].series[i], col, marker=mk)
endlabel(c.plots[0].series[0], 0, "XY", GOLD, LP.ABOVE); endlabel(c.plots[0].series[1], 2, "Local search", ICE, LP.LEFT); endlabel(c.plots[0].series[2], 4, "Penalty", CORAL, LP.BELOW); endlabel(c.plots[0].series[3], 4, "Random", GRAY, LP.BELOW); plot_area(c, .1, .04, .85, .74)
h2 = s.shapes.add_group_shape(); text(h2.shapes, 6.95, 1.5, 5.8, .4, "Hardware errors erase XY’s lead (simulated)", 18, INK, True); text(h2.shapes, 6.95, 1.9, 5.8, .35, "Chance of finding the best in one try (8 stocks)", 14, MUT)
gf2, c = chart(s, CT.LINE_MARKERS, 6.8, 2.3, 6.0, 3.75, ["none", "0.03%", "0.1%", "0.18%", "0.5%", "1%"], [("XY QAOA", [round(z.xy_complete[e], 2) for e in eps]), ("Penalty QAOA", [round(z.pen_tuned[e], 2) for e in eps])], "Line chart of chance of the optimum in one try against two-qubit error rate, XY versus penalty QAOA")
axis(c.value_axis, 13, True, fmt='0"%"'); c.value_axis.format.line.fill.background(); axis(c.category_axis, 13); axtitle(c.category_axis, "Error per two-qubit gate (0.18% = IBM Kingston chip)"); style_line(c.plots[0].series[0], GOLD); style_line(c.plots[0].series[1], CORAL, marker=MS.TRIANGLE); c.value_axis.maximum_scale = 20; c.value_axis.minimum_scale = 0; c.value_axis.major_unit = 5
endlabel(c.plots[0].series[0], 1, "XY", GOLD, LP.RIGHT); endlabel(c.plots[0].series[1], 1, "Penalty", CORAL, LP.ABOVE); plot_area(c, .1, .04, .85, .74)
text(s.shapes, .6, 6.2, 12.1, .4, [[("CPLEX solved all 300 problems", dict(bold=True)), (" in under a second each. XY’s training is not counted in the tries above.", dict(color=MUT))]], 16)
animate(s, [([h2, gf2], "fade", False)]); transition(s)

# ---------- 11 takeaway ----------
s = slide("Takeaway and future work")
text(s.shapes, .6, 1.45, 5.9, .45, "What I found", 22, INK, True)
panel(s.shapes, .6, 2.0, 6.0, 4.6); a1 = {k_: f"{v:.0f}%" for k_, v in avg100.items()}
for i, (a, b) in enumerate((("XY beat the penalty", [f"XY found the best portfolio {a1['xy_complete']} of the time (complete)", f"or {a1['xy_ring']} (ring), against {a1['pen_tuned']} for the penalty."]), ("Why: XY never breaks the rule", ["It swaps stocks, so every try picks exactly k.", "Most penalty tries break the rule and are wasted."]), ("XY also did well against simple classical", [f"Local search: {a1['ls']}. Greedy: {a1['greedy']}. Annealing: {a1['sa']}.", "But XY needs training first, which isn’t counted."]), ("Overall, classical still wins", ["CPLEX solved every problem in under a second,", "and local search passes XY with more tries."]))):
    text(s.shapes, .9, 2.2 + i * 1.1, 5.5, 1.0, [[(a, dict(size=18, bold=True, color=GOLD))]] + [[(l_, dict(size=15))] for l_ in b], after=1)
text(s.shapes, 2.55, 1.53, 4.0, .3, "(within 100 tries, all 300 problems)", 14, MUT)
g = s.shapes.add_group_shape(); text(g.shapes, 7.1, 1.45, 5.6, .45, "Future work", 22, INK, True)
def icon(sh, kind, x, y):
    o = sh.add_shape(S.OVAL, In(x), In(y), In(.72), In(.72)); fill(o, PANEL)
    def r(shape, dx, dy, w, h, col=GOLD, rot=0): q = sh.add_shape(shape, In(x + dx), In(y + dy), In(w), In(h)); fill(q, col); q.rotation = rot; return q
    if kind == "chip":
        for d_ in (.27, .345, .42): r(S.RECTANGLE, d_, .17, .03, .38); r(S.RECTANGLE, .17, d_, .38, .03)
        r(S.ROUNDED_RECTANGLE, .23, .23, .26, .26); r(S.RECTANGLE, .31, .31, .1, .1, PANEL)
    elif kind == "shrink": r(S.RIGHT_ARROW, .13, .29, .2, .14); r(S.LEFT_ARROW, .39, .29, .2, .14)
    elif kind == "plus": r(S.MATH_PLUS, .14, .14, .44, .44)
    else: [r(S.RECTANGLE, .2 + i * .12, .5 - hh, .08, hh) for i, hh in enumerate((.12, .22, .34))]
for i, (kd, a, b) in enumerate((("chip", "Run on real quantum hardware", "Everything so far is simulated."), ("shrink", "Shrink XY’s circuits", "They need 3.4× more two-qubit gates, so noise hits harder."), ("plus", "Combine what worked", "Deeper circuits, best-shot training, reused angles."), ("bars", "Try harder, more realistic problems", "Sector limits, unequal weights, more stocks."))):
    y = 2.1 + i * 1.15; icon(g.shapes, kd, 7.1, y); text(g.shapes, 8.05, y - .04, 4.75, 1.0, [[(a, dict(size=19, bold=True, color=GOLD))], [(b, dict(size=15))]], after=2)
animate(s, [([g], "fade", False)]); transition(s)
prs.core_properties.title = "Constraint-preserving QAOA for sparse index tracking"; prs.core_properties.author = "Allen Andrew"; OUT = ROOT / "ppt/index_tracking_qaoa.pptx"; prs.save(OUT); print(OUT)
