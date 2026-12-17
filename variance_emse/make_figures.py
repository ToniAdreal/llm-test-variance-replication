#!/usr/bin/env python3
"""Variance v2 figures. Data only from VARIANCE_RESULTS.json + variance_rows.csv + frozen kill sets."""
import csv, json, os, statistics
from collections import defaultdict
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "figures"); os.makedirs(OUT, exist_ok=True)
R = json.load(open(os.path.join(BASE, "VARIANCE_RESULTS.json")))
rows = list(csv.DictReader(open(os.path.join(BASE, "variance_rows.csv"))))
for r in rows:
    r["compile"] = int(r["compile"]); r["admitted"] = int(r["admitted"]); r["size"] = int(r["size"])
    r["score"] = float(r["score"]) if r["score"] else None
scored = [r for r in rows if r["score"] is not None]

TEAL = "#1f7a8c"; BLUE = "#2e5e8c"; LIGHT = "#9fc5d8"; GREY = "#8a8f98"; AMBER = "#d9a441"; DARK = "#1d3557"; MINT = "#cfe8e2"
plt.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral", "DejaVu Serif"],
                     "mathtext.fontset": "stix", "font.size": 8, "axes.edgecolor": "#444444",
                     "axes.linewidth": 0.8, "axes.titlesize": 9, "axes.labelsize": 8,
                     "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5, "figure.dpi": 200})
def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".pdf"), bbox_inches="tight"); plt.close(fig); print("wrote", name)
def med_iqr(v):
    q = statistics.quantiles(v, n=4); return statistics.median(v), q[0], q[2]

# fig01 framework
fig, ax = plt.subplots(figsize=(7.2, 2.7)); ax.set_xlim(0, 100); ax.set_ylim(0, 38); ax.axis("off")
ax.add_patch(FancyBboxPatch((1, 33), 98, 4.2, boxstyle="round,pad=0.3,rounding_size=1.4", fc="#cfe0ee", ec="none"))
ax.text(50, 35.1, "Same archive, new question: where does the variance live?", ha="center", va="center", fontsize=9, color=DARK, weight="bold")
steps = [("</>", "Fixed archive\n999 suites\n34 classes", "#e8f1f5"), ("▽", "Admission\noutcomes\ncompile / pass", "#e8f1f5"),
         ("▥", "Mutation scores\n389 admitted\nsuites", MINT), ("≡", "Variance\ndecomposition\nclass/model/run", "#e8f1f5"),
         ("✓", "Consistency\nkill-set overlap\nrank stability", "#e8f1f5")]
w = 18.4; gap = 1.4; y = 12; h = 17
for i, (icon, label, fc) in enumerate(steps):
    x = 1 + i * (w + gap)
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.4", fc=fc, ec=TEAL, lw=0.8))
    ax.text(x + w/2, y + h - 3.4, icon, ha="center", va="center", fontsize=12, color=DARK)
    ax.text(x + w/2, y + 5.4, label, ha="center", va="center", fontsize=6.8, color=DARK, weight="bold")
    if i < 4:
        ax.annotate("", xy=(x + w + gap - 0.2, y + h/2), xytext=(x + w + 0.2, y + h/2), arrowprops=dict(arrowstyle="->", color=DARK, lw=1.2))
ax.text(50, 6, "3 models  ·  2 temperatures (Gemini)  ·  repeated runs per cell  ·  no new generation", ha="center", fontsize=7.4, color=DARK)
save(fig, "fig01_framework")

# fig02 logic map
fig, ax = plt.subplots(figsize=(7.2, 3.6)); ax.set_xlim(0, 100); ax.set_ylim(0, 50); ax.axis("off")
ax.add_patch(FancyBboxPatch((1, 19), 26, 12, boxstyle="round,pad=0.4,rounding_size=1.6", fc=DARK, ec="none"))
ax.text(14, 25, "How much run-to-run\nvariance is real?", ha="center", va="center", color="white", fontsize=8.4, weight="bold")
branches = [
    (41, "RQ1  Sources", BLUE, ["class vs model", "temperature vs run"], "Class dominates:\n75% of score variance"),
    (25, "RQ2  Consistency", TEAL, ["kill-set overlap", "rank stability"], "Runs agree:\nJaccard 0.98"),
    (9, "RQ3  Meaning", TEAL, ["how many runs", "to trust a score"], "One run is\nnearly enough"),
]
for cy, title, col, items, finding in branches:
    ax.add_patch(FancyBboxPatch((33, cy - 3), 17, 6, boxstyle="round,pad=0.3,rounding_size=1.2", fc=col, ec="none"))
    ax.text(41.5, cy, title, ha="center", va="center", color="white", fontsize=7.6, weight="bold")
    ax.annotate("", xy=(32.8, cy), xytext=(27.2, 25), arrowprops=dict(arrowstyle="-", color=col, lw=1.4, connectionstyle="arc3,rad=0.18"))
    for j, it in enumerate(items):
        iy = cy + 3.4 - j * 6.8
        ax.add_patch(FancyBboxPatch((55, iy - 2.4), 21, 4.8, boxstyle="round,pad=0.2,rounding_size=1", fc="#e8f1f5", ec=col, lw=0.7))
        ax.text(65.5, iy, it, ha="center", va="center", fontsize=6.8, color=DARK)
        ax.annotate("", xy=(54.8, iy), xytext=(50.2, cy), arrowprops=dict(arrowstyle="-", color=col, lw=1, connectionstyle="arc3,rad=0.25"))
        ax.annotate("", xy=(80.8, cy), xytext=(76.2, iy), arrowprops=dict(arrowstyle="-", color=col, lw=1, connectionstyle="arc3,rad=-0.25"))
    ax.add_patch(FancyBboxPatch((81, cy - 3.4), 18, 6.8, boxstyle="round,pad=0.3,rounding_size=1.2", fc=MINT, ec=TEAL, lw=0.9))
    ax.text(90, cy, finding, ha="center", va="center", fontsize=6.8, color=DARK, weight="bold")
save(fig, "fig02_logicmap")

# fig03 design grid
fig, ax = plt.subplots(figsize=(7.2, 3.2))
cells = [("Gemini", "t0.7"), ("Gemini", "t0"), ("GPT-OSS", "t0.7"), ("Qwen", "t0.7")]
classes = sorted(set(r["class"] for r in rows))
grid = np.zeros((len(classes), 4))
for r in rows:
    j = cells.index((r["model"], r["temp"])); grid[classes.index(r["class"]), j] += 1
ax.imshow(np.where(grid > 0, 1, 0), cmap=matplotlib.colors.ListedColormap(["#eef2f5", TEAL]), aspect="auto")
for i in range(len(classes)):
    for j in range(4):
        if grid[i, j]: ax.text(j, i, str(int(grid[i, j])), ha="center", va="center", fontsize=5.5, color="white")
ax.set_xticks(range(4)); ax.set_xticklabels([f"{m}\n{t}" for m, t in cells])
ax.set_yticks(range(len(classes))); ax.set_yticklabels(classes, fontsize=5.5)
ax.set_title("Factorial design: candidate suites per class x model x temperature cell")
save(fig, "fig03_design")

# fig04 admission by model
fig, ax = plt.subplots(figsize=(7.2, 2.9))
models = ["Gemini", "GPT-OSS", "Qwen"]
comp = [R["per_model"][m]["compile_rate"] * 100 for m in models]
adm = [R["per_model"][m]["admission_rate"] * 100 for m in models]
x = np.arange(3); w = 0.34
ax.bar(x - w/2, comp, width=w, color=BLUE, label="compile rate")
ax.bar(x + w/2, adm, width=w, color=TEAL, label="admission rate")
for xi, v in zip(x - w/2, comp): ax.text(xi, v + 1.5, f"{v:.0f}%", ha="center", fontsize=8)
for xi, v in zip(x + w/2, adm): ax.text(xi, v + 1.5, f"{v:.0f}%", ha="center", fontsize=8)
ax.set_xticks(x); ax.set_xticklabels([f"{m}\n(n={R['per_model'][m]['n']})" for m in models])
ax.set_ylabel("share of candidates (%)"); ax.set_ylim(0, 100)
ax.set_title("Compile and admission rates by generator model"); ax.legend(frameon=False)
save(fig, "fig04_admission_model")

# fig05 temperature
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9))
ax = axes[0]
vals = [R["E_temperature"]["t0"]["admission_rate"] * 100, R["E_temperature"]["t0.7"]["admission_rate"] * 100]
ax.bar(["t = 0", "t = 0.7"], vals, color=[TEAL, AMBER], width=0.5)
for i, v in enumerate(vals): ax.text(i, v + 1.5, f"{v:.0f}%", ha="center", fontsize=9, weight="bold")
ax.set_ylabel("admission rate (%)"); ax.set_ylim(0, 75); ax.set_title("Gemini admission by temperature")
ax = axes[1]
data = [[r["score"] for r in scored if r["model"] == "Gemini" and r["temp"] == t] for t in ["t0", "t0.7"]]
bp = ax.boxplot(data, patch_artist=True, widths=0.45, boxprops=dict(facecolor=LIGHT, color=BLUE), medianprops=dict(color=DARK))
ax.set_xticklabels(["t = 0", "t = 0.7"]); ax.set_ylabel("mutation score (admitted suites)")
ax.set_title("Score barely moves with temperature")
save(fig, "fig05_temp")

# fig06 decomposition score
fig, ax = plt.subplots(figsize=(7.2, 2.4))
shares = [("Class", R["A_score_shares"]["class"] * 100, BLUE),
          ("Model", R["A_score_shares"]["model"] * 100, TEAL),
          ("Temperature*", R["A_temp_within_gemini_score"]["temp"] * 100, AMBER),
          ("Run-to-run residual", R["A_within_cell_share_score"] * 100, GREY)]
left = 0
for name, v, col in shares:
    ax.barh([0], [v], left=left, color=col, height=0.5)
    ax.text(left + v/2, 0, f"{name}\n{v:.0f}%", ha="center", va="center", fontsize=7.5, color="white", weight="bold")
    left += v
ax.set_xlim(0, 100); ax.set_yticks([]); ax.set_xlabel("share of mutation-score variance (%)")
ax.set_title("Where mutation-score variance lives (*temperature within Gemini)")
save(fig, "fig06_decomp_score")

# fig07 decomposition all outcomes
fig, ax = plt.subplots(figsize=(7.2, 3.0))
outs = [("Compile\nsuccess", R["A_compile_shares"]), ("Admission", R["A_admission_shares"]),
        ("Suite size", R["A_size_shares"]), ("Mutation\nscore", R["A_score_shares"])]
y = np.arange(len(outs))
cl = [o[1]["class"] * 100 for o in outs]; mo = [o[1]["model"] * 100 for o in outs]
resid = [100 - a - b for a, b in zip(cl, mo)]
ax.barh(y, cl, color=BLUE, label="class")
ax.barh(y, mo, left=cl, color=TEAL, label="model")
ax.barh(y, resid, left=np.array(cl) + np.array(mo), color="#d7dde3", label="residual (incl. run)")
for i in range(4):
    ax.text(cl[i]/2, i, f"{cl[i]:.0f}%", ha="center", va="center", color="white", fontsize=8, weight="bold")
    ax.text(cl[i] + mo[i]/2, i, f"{mo[i]:.0f}%", ha="center", va="center", fontsize=7.5)
ax.set_yticks(y); ax.set_yticklabels([o[0] for o in outs]); ax.set_xlabel("variance share (%)")
ax.set_title("Variance shares by outcome: the class dominates everywhere"); ax.legend(frameon=False, loc="lower right")
save(fig, "fig07_decomp_all")

# fig08 within-cell SD histogram
cellsd = defaultdict(list)
for r in scored: cellsd[(r["class"], r["model"], r["temp"])].append(r["score"])
sds = [statistics.pstdev(v) for v in cellsd.values() if len(v) >= 3]
fig, ax = plt.subplots(figsize=(7.2, 2.9))
ax.hist(sds, bins=14, color=TEAL, edgecolor="white")
med = statistics.median(sds)
ax.axvline(med, color=DARK, ls="--", lw=1.4)
ax.text(med + 0.004, ax.get_ylim()[1] * 0.85, f"median {med:.3f}", fontsize=8)
ax.set_xlabel("within-cell SD of mutation score across runs"); ax.set_ylabel("cells")
ax.set_title("Run-to-run dispersion within identical cells (36 cells, >=3 suites)")
save(fig, "fig08_cell_sd")

# fig09 score by class strip
fig, ax = plt.subplots(figsize=(7.2, 5.0))
byc = defaultdict(list)
for r in scored: byc[r["class"]].append(r["score"])
order = sorted(byc, key=lambda c: statistics.median(byc[c]))
for i, c in enumerate(order):
    xs = np.random.default_rng(3).normal(i, 0.09, len(byc[c]))
    ax.scatter(xs, byc[c], s=13, color=TEAL, alpha=0.7)
    ax.plot([i - 0.3, i + 0.3], [statistics.median(byc[c])] * 2, color=DARK, lw=1.6)
ax.set_xticks(range(len(order))); ax.set_xticklabels(order, rotation=40, ha="right", fontsize=6.5)
ax.set_ylabel("mutation score"); ax.set_title("Admitted-suite scores cluster by class (bars: class medians)")
save(fig, "fig09_score_by_class")

# fig10 jaccard boxes
import xml.etree.ElementTree as ET
PKG = os.path.join(BASE, "..", "sqj_packages_2026-12-16")
killsets = {}
def load(root):
    for d in sorted(os.listdir(root)):
        p = os.path.join(root, d, "mutations.xml")
        if not os.path.isfile(p): continue
        ks = set()
        for m in ET.parse(p).getroot().iter("mutation"):
            if m.get("status") == "KILLED":
                ks.add(tuple((m.findtext(t) or "") for t in ["mutatedClass", "mutatedMethod", "methodDescription", "lineNumber", "mutator", "description"]))
        killsets[d] = ks
load(os.path.join(PKG, "pit_run")); load(os.path.join(PKG, "holdout_run/pit_out_holdout"))
def jac(a, b): return len(a & b) / len(a | b) if (a | b) else 1.0
cellids = defaultdict(list)
for r in scored:
    if r["cid"] in killsets: cellids[(r["class"], r["model"], r["temp"])].append(r["cid"])
within = []
for k, ids in cellids.items():
    if len(ids) >= 3:
        within.append(statistics.mean([jac(killsets[a], killsets[b]) for i, a in enumerate(ids) for b in ids[i+1:]]))
cm = defaultdict(list)
for r in scored:
    if r["cid"] in killsets: cm[(r["class"], r["model"])].append(r["cid"])
between = []
for c in sorted(set(x for x, _ in cm)):
    ms = [m for (cc, m) in cm if cc == c]
    if len(ms) >= 2:
        ps = [jac(killsets[a], killsets[b]) for i, m1 in enumerate(ms) for m2 in ms[i+1:] for a in cm[(c, m1)] for b in cm[(c, m2)]]
        between.append(statistics.mean(ps))
fig, ax = plt.subplots(figsize=(7.2, 2.9))
bp = ax.boxplot([within, between], patch_artist=True, widths=0.45,
                boxprops=dict(facecolor=LIGHT, color=BLUE), medianprops=dict(color=DARK))
for i, d in enumerate([within, between]):
    xs = np.random.default_rng(5).normal(i + 1, 0.05, len(d))
    ax.scatter(xs, d, s=14, color=TEAL, alpha=0.75, zorder=3)
    ax.text(i + 1.32, statistics.median(d), f"median {statistics.median(d):.2f}", va="center", fontsize=8)
ax.set_xticklabels(["same cell,\ndifferent runs", "same class,\ndifferent models"])
ax.set_ylabel("kill-set Jaccard similarity"); ax.set_title("Runs kill nearly the same mutants; models differ more")
save(fig, "fig10_jaccard")

# fig11 rank stability
odd, even = {}, {}
for c in sorted(set(r["class"] for r in scored)):
    o = [r["score"] for r in scored if r["class"] == c and r["model"] == "Gemini" and r["temp"] == "t0.7" and int(r["run"]) % 2 == 1]
    e = [r["score"] for r in scored if r["class"] == c and r["model"] == "Gemini" and r["temp"] == "t0.7" and int(r["run"]) % 2 == 0]
    if o and e: odd[c] = statistics.mean(o); even[c] = statistics.mean(e)
common = sorted(set(odd) & set(even))
fig, ax = plt.subplots(figsize=(7.2, 3.2))
ax.scatter([odd[c] for c in common], [even[c] for c in common], color=TEAL, s=34)
for c in common: ax.annotate(c, (odd[c], even[c]), fontsize=5.5, xytext=(3, 3), textcoords="offset points")
ax.plot([0.4, 1.02], [0.4, 1.02], color=GREY, ls="--", lw=1)
ax.set_xlabel("class mean score, odd runs"); ax.set_ylabel("class mean score, even runs")
ax.set_title(f"Rank stability across run halves (Spearman {R['D_rank_stability']['spearman']:.2f}, {len(common)} classes)")
save(fig, "fig11_rank")

# fig12 qwen paradox
fig, ax = plt.subplots(figsize=(7.2, 3.0))
x = np.arange(3)
ax.bar(x, [R["per_model"][m]["admission_rate"] * 100 for m in models], color=[BLUE, GREY, AMBER], width=0.5, label="admission rate (%)")
ax2 = ax.twinx()
ax2.plot(x, [R["per_model"][m]["score_median"] for m in models], color=DARK, marker="o", lw=2, label="median score of admitted")
for i, m in enumerate(models):
    ax.text(i, R["per_model"][m]["admission_rate"] * 100 + 1.5, f"{R['per_model'][m]['admission_rate']*100:.0f}%", ha="center", fontsize=8)
    ax2.text(i, R["per_model"][m]["score_median"] + 0.012, f"{R['per_model'][m]['score_median']:.2f}", ha="center", fontsize=8, weight="bold")
ax.set_xticks(x); ax.set_xticklabels(models); ax.set_ylabel("admission rate (%)"); ax.set_ylim(0, 60)
ax2.set_ylabel("median mutation score"); ax2.set_ylim(0.85, 1.05)
ax.set_title("Selection effect: the strictest gate leaves the strongest survivors (Qwen)")
save(fig, "fig12_qwen_paradox")

# fig13 size by model
fig, ax = plt.subplots(figsize=(7.2, 2.9))
data = [[r["size"] for r in rows if r["model"] == m] for m in models]
bp = ax.boxplot(data, patch_artist=True, widths=0.45, boxprops=dict(facecolor=LIGHT, color=BLUE), medianprops=dict(color=DARK), showfliers=False)
for i, d in enumerate(data): ax.text(i + 1.32, statistics.median(d), f"median {statistics.median(d):.0f}", va="center", fontsize=8)
ax.set_xticklabels(models); ax.set_ylabel("test methods per suite")
ax.set_title("Suite size by model: Qwen writes the largest suites")
save(fig, "fig13_size")

# fig14 heatmap mean score
fig, ax = plt.subplots(figsize=(7.2, 5.0))
mat = np.full((len(classes), 4), np.nan)
for i, c in enumerate(classes):
    for j, (m, t) in enumerate(cells):
        v = [r["score"] for r in scored if r["class"] == c and r["model"] == m and r["temp"] == t]
        if v: mat[i, j] = statistics.mean(v)
im = ax.imshow(mat, cmap="YlGnBu", vmin=0.4, vmax=1.0, aspect="auto")
for i in range(len(classes)):
    for j in range(4):
        if not np.isnan(mat[i, j]): ax.text(j, i, f"{mat[i,j]:.2f}", ha="center", va="center", fontsize=5.5)
ax.set_xticks(range(4)); ax.set_xticklabels([f"{m}\n{t}" for m, t in cells])
ax.set_yticks(range(len(classes))); ax.set_yticklabels(classes, fontsize=5.5)
ax.set_title("Mean mutation score by class and cell (blank: no admitted suite)")
fig.colorbar(im, ax=ax, shrink=0.85, label="mean score")
save(fig, "fig14_heat")

# fig15 takeaways
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw={"width_ratios": [1, 1.3]})
ax = axes[0]
vals = [R["A_score_shares"]["class"] * 100, R["A_within_cell_share_score"] * 100, R["A_score_shares"]["model"] * 100]
rest = 100 - sum(vals)
ax.pie(vals + [rest], colors=[BLUE, GREY, TEAL, "#e3e6ea"], startangle=90,
       wedgeprops=dict(width=0.45, edgecolor="white"),
       labels=[f"Class {vals[0]:.0f}%", f"Run {vals[1]:.0f}%", f"Model {vals[2]:.0f}%", f"Other {rest:.0f}%"],
       textprops={"fontsize": 7})
ax.set_title("Mutation-score variance")
ax = axes[1]; ax.axis("off")
ax.add_patch(FancyBboxPatch((0.02, 0.04), 0.96, 0.92, boxstyle="round,pad=0.02,rounding_size=0.04", fc="#e8f1f5", ec=TEAL, transform=ax.transAxes))
ax.text(0.08, 0.88, "Takeaways", fontsize=10, weight="bold", color=DARK, transform=ax.transAxes)
bullets = ["The class, not the run, decides\nthe score: 75% vs 18% of variance.",
           "Temperature moves admission\n(59% vs 39%), not score quality.",
           "Single-run scores are stable:\nrank correlation 0.96 across halves."]
for i, b in enumerate(bullets):
    ax.text(0.08, 0.70 - i * 0.24, "•  " + b, fontsize=7.6, color=DARK, va="top", transform=ax.transAxes)
save(fig, "fig15_takeaways")
print("ALL DONE")
