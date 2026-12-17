#!/usr/bin/env python3
"""Variance study v2 analyses A-E per VARIANCE_CONTRACT.md. Frozen inputs only."""
import csv, json, os, statistics, xml.etree.ElementTree as ET
from collections import defaultdict

PKG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sqj_packages_2026-12-16")
OUT = os.path.dirname(os.path.abspath(__file__))

man = {r["candidate_id"]: r for r in csv.DictReader(open(os.path.join(PKG, "candidates/manifest.csv")))}
def short(c): return c.rsplit(".", 1)[-1]
def model_of(cid):
    m = man[cid]["model"]
    return {"gemini__gemini-3.5-flash-lite": "Gemini", "groq__openai_gpt-oss-20b": "GPT-OSS",
            "groq__qwen_qwen3.8-27b": "Qwen"}[m]
def temp_of(cid): return man[cid]["condition"]

rows = []
for src, split in [("review_run3/review_results.csv", "dev"),
                   ("holdout_run/out_holdout/review_results.csv", "holdout")]:
    for r in csv.DictReader(open(os.path.join(PKG, src))):
        cid = r["candidate_id"]
        if cid not in man: continue
        compiled = (r["compile_raw"] == "pass") or (r.get("compile_repaired") == "pass")
        rows.append({"cid": cid, "class": short(r["class"]), "split": split,
                     "model": model_of(cid), "temp": temp_of(cid), "run": int(man[cid]["run"]),
                     "compile": int(compiled), "admitted": int(r["admitted"] == "yes"),
                     "size": int(r["test_methods"] or 0)})

# mutation scores + kill sets
scores = {}   # cid -> (killed,total)
killsets = {} # cid -> set of mutant keys
for r in csv.DictReader(open(os.path.join(PKG, "pit_run/pit_results.csv"))):
    scores[r["candidate_id"]] = (int(r["killed"]), int(r["mutants_total"]))
def load_killsets(root):
    for d in sorted(os.listdir(root)):
        p = os.path.join(root, d, "mutations.xml")
        if not os.path.isfile(p): continue
        ks = set()
        for m in ET.parse(p).getroot().iter("mutation"):
            if m.get("status") == "KILLED":
                ks.add(tuple((m.findtext(t) or "") for t in
                       ["mutatedClass", "mutatedMethod", "methodDescription", "lineNumber", "mutator", "description"]))
        killsets[d] = ks
load_killsets(os.path.join(PKG, "pit_run"))
load_killsets(os.path.join(PKG, "holdout_run/pit_out_holdout"))
H = json.load(open(os.path.join(PKG, "holdout_run/HOLDOUT_RESULTS.json")))
for c, v in H.items():
    tot = v["mutants_total"]
    for cid, ks in killsets.items():
        if cid.startswith(short(c) + "__") and cid not in scores:
            scores[cid] = (len(ks), tot)
for r in rows:
    if r["cid"] in scores:
        k, t = scores[r["cid"]]; r["score"] = k / t; r["killed"] = k; r["total"] = t
    else:
        r["score"] = None

res = {"n_rows": len(rows), "n_scored": sum(1 for r in rows if r["score"] is not None)}

# ---- A: variance decomposition (SS shares) ----
def ss_shares(data, ykey, factors):
    ys = [r[ykey] for r in data if r[ykey] is not None]
    gm = statistics.mean(ys); sst = sum((y - gm) ** 2 for y in ys)
    out = {}
    for f in factors:
        groups = defaultdict(list)
        for r in data:
            if r[ykey] is not None: groups[r[f]].append(r[ykey])
        ssb = sum(len(v) * (statistics.mean(v) - gm) ** 2 for v in groups.values())
        out[f] = ssb / sst if sst else 0
    return out

scored = [r for r in rows if r["score"] is not None]
res["A_score_shares"] = ss_shares(scored, "score", ["class", "model"])
res["A_admission_shares"] = ss_shares(rows, "admitted", ["class", "model"])
res["A_compile_shares"] = ss_shares(rows, "compile", ["class", "model"])
res["A_size_shares"] = ss_shares(rows, "size", ["class", "model"])
gem = [r for r in scored if r["model"] == "Gemini"]
res["A_temp_within_gemini_score"] = ss_shares(gem, "score", ["temp"])
res["A_temp_within_gemini_admission"] = ss_shares([r for r in rows if r["model"] == "Gemini"], "admitted", ["temp"])

# nested: cell (class x model x temp) share and within-cell residual for score
cells = defaultdict(list)
for r in scored: cells[(r["class"], r["model"], r["temp"])].append(r)
ys = [r["score"] for r in scored]; gm = statistics.mean(ys)
sst = sum((y - gm) ** 2 for y in ys)
ss_cell = sum(len(v) * (statistics.mean([x["score"] for x in v]) - gm) ** 2 for v in cells.values())
res["A_cell_share_score"] = ss_cell / sst
res["A_within_cell_share_score"] = 1 - ss_cell / sst
res["n_cells_scored"] = len(cells)

# ---- B: within-cell dispersion ----
sds, cvs = [], []
for k, v in cells.items():
    if len(v) >= 3:
        s = [x["score"] for x in v]; m = statistics.mean(s)
        sd = statistics.pstdev(s); sds.append(sd)
        if m > 0: cvs.append(sd / m)
def med_iqr(v):
    if not v: return None
    q = statistics.quantiles(v, n=4)
    return {"median": statistics.median(v), "q1": q[0], "q3": q[2], "n": len(v)}
res["B_within_cell_sd"] = med_iqr(sds)
res["B_within_cell_cv"] = med_iqr(cvs)

# ---- C: kill-set Jaccard ----
def jac(a, b):
    return len(a & b) / len(a | b) if (a | b) else 1.0
within = []
for k, v in cells.items():
    ids = [x["cid"] for x in v if x["cid"] in killsets]
    if len(ids) >= 3:
        ps = [jac(killsets[a], killsets[b]) for i, a in enumerate(ids) for b in ids[i+1:]]
        within.append(statistics.mean(ps))
res["C_within_cell_jaccard"] = med_iqr(within)
between = []
by_class_model = defaultdict(list)
for r in scored:
    if r["cid"] in killsets: by_class_model[(r["class"], r["model"])].append(r["cid"])
classes = sorted(set(c for c, _ in by_class_model))
for c in classes:
    ms = [m for (cc, m) in by_class_model if cc == c]
    if len(ms) >= 2:
        ps = []
        for i, m1 in enumerate(ms):
            for m2 in ms[i+1:]:
                for a in by_class_model[(c, m1)]:
                    for b in by_class_model[(c, m2)]:
                        ps.append(jac(killsets[a], killsets[b]))
        if ps: between.append(statistics.mean(ps))
res["C_between_model_jaccard"] = med_iqr(between)

# ---- D: rank stability (Gemini t0.7, odd vs even runs) ----
def spearman(x, y):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i]); rk = [0]*len(v)
        for pos, i in enumerate(order): rk[i] = pos
        return rk
    rx, ry = ranks(x), ranks(y); n = len(x)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a-mx)*(b-my) for a, b in zip(rx, ry))
    den = (sum((a-mx)**2 for a in rx) * sum((b-my)**2 for b in ry)) ** 0.5
    return num/den if den else None
odd, even = {}, {}
for c in classes:
    o = [r["score"] for r in scored if r["class"] == c and r["model"] == "Gemini" and r["temp"] == "t0.7" and r["run"] % 2 == 1]
    e = [r["score"] for r in scored if r["class"] == c and r["model"] == "Gemini" and r["temp"] == "t0.7" and r["run"] % 2 == 0]
    if o and e: odd[c] = statistics.mean(o); even[c] = statistics.mean(e)
common = sorted(set(odd) & set(even))
res["D_rank_stability"] = {"spearman": spearman([odd[c] for c in common], [even[c] for c in common]), "n_classes": len(common)}

# ---- E: temperature contrast (Gemini) ----
e_res = {}
for t in ["t0", "t0.7"]:
    sub = [r for r in rows if r["model"] == "Gemini" and r["temp"] == t]
    sc = [r["score"] for r in sub if r["score"] is not None]
    e_res[t] = {"n": len(sub), "admission_rate": statistics.mean([r["admitted"] for r in sub]),
                "compile_rate": statistics.mean([r["compile"] for r in sub]),
                "score_median": statistics.median(sc) if sc else None, "n_scored": len(sc)}
res["E_temperature"] = e_res

# per-model headline stats
res["per_model"] = {}
for m in ["Gemini", "GPT-OSS", "Qwen"]:
    sub = [r for r in rows if r["model"] == m]
    sc = [r["score"] for r in sub if r["score"] is not None]
    res["per_model"][m] = {"n": len(sub), "admission_rate": statistics.mean([r["admitted"] for r in sub]),
                           "compile_rate": statistics.mean([r["compile"] for r in sub]),
                           "score_median": statistics.median(sc) if sc else None, "n_scored": len(sc),
                           "size_median": statistics.median([r["size"] for r in sub])}

json.dump(res, open(os.path.join(OUT, "VARIANCE_RESULTS.json"), "w"), indent=1)
with open(os.path.join(OUT, "variance_rows.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["cid", "class", "split", "model", "temp", "run", "compile", "admitted", "size", "score", "killed", "total"])
    w.writeheader()
    for r in rows: w.writerow({k: r.get(k, "") for k in w.fieldnames})
print(json.dumps(res, indent=1))
