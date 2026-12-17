#!/usr/bin/env python3
"""Recompute the headline variance shares from variance_rows.csv alone.

Standalone check for the EMSE variance paper supplement. Kill-set Jaccard
needs the PIT mutations.xml files in the companion eval archive and is
therefore not recomputed here; every sums-of-squares share, the temperature
contrast, and the per-model summaries are.
"""
import csv
import json
import os
import statistics
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "variance_rows.csv"))))
for r in rows:
    r["admitted"] = int(r["admitted"])
    r["compile"] = int(r["compile"])
    r["size"] = int(r["size"])
    r["score"] = float(r["score"]) if r["score"] not in ("", None) else None
    r["cell"] = f"{r['class']}|{r['model']}|{r['temp']}"


def ss_share(data, ykey, factor):
    ys = [r[ykey] for r in data if r[ykey] is not None]
    gm = statistics.mean(ys)
    sst = sum((y - gm) ** 2 for y in ys)
    groups = defaultdict(list)
    for r in data:
        if r[ykey] is not None:
            groups[r[factor]].append(r[ykey])
    ssb = sum(len(v) * (statistics.mean(v) - gm) ** 2 for v in groups.values())
    return ssb / sst


scored = [r for r in rows if r["score"] is not None]
out = {
    "n_rows": len(rows),
    "n_scored": len(scored),
    "score_class_share": ss_share(scored, "score", "class"),
    "score_model_share": ss_share(scored, "score", "model"),
    "score_cell_share": ss_share(scored, "score", "cell"),
    "admission_class_share": ss_share(rows, "admitted", "class"),
    "size_model_share": ss_share(rows, "size", "model"),
}
gem = [r for r in rows if r["model"] == "Gemini"]
for t in ("t0", "t0.7"):
    sub = [r for r in gem if r["temp"] == t]
    out[f"gemini_{t}_admission"] = sum(r["admitted"] for r in sub) / len(sub)
    out[f"gemini_{t}_n"] = len(sub)
print(json.dumps(out, indent=2))

frozen = json.load(open(os.path.join(HERE, "VARIANCE_RESULTS.json")))
checks = [
    ("score_class_share", frozen["A_score_shares"]["class"]),
    ("score_model_share", frozen["A_score_shares"]["model"]),
    ("score_cell_share", frozen["A_cell_share_score"]),
    ("admission_class_share", frozen["A_admission_shares"]["class"]),
    ("size_model_share", frozen["A_size_shares"]["model"]),
    ("gemini_t0_admission", frozen["E_temperature"]["t0"]["admission_rate"]),
    ("gemini_t0.7_admission", frozen["E_temperature"]["t0.7"]["admission_rate"]),
]
for name, expected in checks:
    got = out[name]
    status = "MATCH" if abs(got - expected) < 1e-9 else "DIFF"
    print(f"{status} {name}: recomputed={got:.6f} frozen={expected:.6f}")
