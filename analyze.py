#!/usr/bin/env python3
"""Variance decomposition analysis for the SQJ experiment.

Arms:
  A: gemini-3.5-flash-lite, 34 classes x 20 runs, T0.7 (cond t0.7, provider gemini)
  B: gemini-3.5-flash-lite, 12 classes x 10 runs, T0   (cond t0, provider gemini) determinism control
  C: groq openai/gpt-oss-20b, 12 classes x 10 runs, T0.7
  D: groq qwen/qwen3.8-27b,  12 classes x 10 runs, T0.7

Metrics per arm:
  - status counts (ok / compile_fail / no_code / pit_timeout / pit_fail)
  - per-class mutation-score stats over successful runs: n, mean, sd, cv
  - one-way random-effects ANOVA variance decomposition:
      between-class variance (sigma_a^2), within-class variance (sigma_w^2),
      ICC(1) = sigma_a^2 / (sigma_a^2 + sigma_w^2)
  - repair statistics: failing tests removed pre-PIT (tests_removed_junit),
    tests removed at PIT stage (tests_removed_pit)
All numbers are computed from eval/*.json; nothing is synthesized.
"""
import json, glob, math, statistics, csv, os, sys

EVAL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "analysis")

ARMS = {
    "A": {"provider": "gemini", "condition": "t0.7"},
    "B": {"provider": "gemini", "condition": "t0"},
    "C": {"provider": "groq", "condition": "t0.7", "model": "openai/gpt-oss-20b"},
    "D": {"provider": "groq", "condition": "t0.7", "model": "qwen/qwen3.8-27b"},
}


def load():
    rows = []
    for f in sorted(glob.glob(os.path.join(EVAL_DIR, "*.json"))):
        if os.path.basename(f).startswith("pilot_"):
            continue
        d = json.load(open(f))
        rows.append(d)
    return rows


def arm_of(d):
    for name, sel in ARMS.items():
        if d.get("provider") != sel["provider"]:
            continue
        if d.get("condition") != sel["condition"]:
            continue
        if "model" in sel and d.get("model") != sel["model"]:
            continue
        return name
    return None


def anova_decomp(groups):
    """One-way random-effects ANOVA variance decomposition.

    groups: list of lists of scores (only classes with >= 2 ok runs).
    Returns (sigma_between, sigma_within, icc, ms_between, ms_within).
    Unequal group sizes handled via the standard n0 correction.
    """
    k = len(groups)
    n = sum(len(g) for g in groups)
    if k < 2 or n <= k:
        return None
    n0 = (n - sum(len(g) ** 2 for g in groups) / n) / (k - 1)
    grand = sum(x for g in groups for x in g) / n
    ss_b = sum(len(g) * (statistics.mean(g) - grand) ** 2 for g in groups)
    ss_w = sum(sum((x - statistics.mean(g)) ** 2 for x in g) for g in groups)
    ms_b = ss_b / (k - 1)
    ms_w = ss_w / (n - k)
    sigma_w = ms_w
    sigma_a = max(0.0, (ms_b - ms_w) / n0)
    icc = sigma_a / (sigma_a + sigma_w) if (sigma_a + sigma_w) > 0 else None
    return sigma_a, sigma_w, icc, ms_b, ms_w


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = load()
    arms = {}
    for d in rows:
        a = arm_of(d)
        if a:
            arms.setdefault(a, []).append(d)

    summary = {"n_eval_records": len(rows), "arms": {}}
    lines = []

    for a in sorted(arms):
        recs = arms[a]
        statuses = {}
        for d in recs:
            statuses[d["status"]] = statuses.get(d["status"], 0) + 1
        ok = [d for d in recs if d["status"] == "ok"]
        by_class = {}
        for d in ok:
            by_class.setdefault(d["class"], []).append(d)

        per_class = {}
        for cls, ds in sorted(by_class.items()):
            scores = [d["mutation_score"] for d in ds]
            per_class[cls] = {
                "n_ok": len(ds),
                "mean": statistics.mean(scores),
                "sd": statistics.stdev(scores) if len(scores) > 1 else 0.0,
                "min": min(scores),
                "max": max(scores),
                "tests_removed_junit_mean": statistics.mean(d["tests_removed_junit"] for d in ds),
                "tests_removed_pit_mean": statistics.mean(d["tests_removed_pit"] for d in ds),
            }
        groups = [[d["mutation_score"] for d in ds] for ds in by_class.values() if len(ds) >= 2]
        decomp = anova_decomp(groups)
        rep = {
            "n_records": len(recs),
            "status_counts": statuses,
            "n_ok": len(ok),
            "n_classes_with_ok": len(by_class),
            "per_class": per_class,
            "anova": None,
            "repair": {
                "total_tests_removed_junit": sum(d["tests_removed_junit"] for d in ok),
                "total_tests_removed_pit": sum(d["tests_removed_pit"] for d in ok),
                "total_tests_found_initial": sum(d["tests_found_initial"] for d in ok),
                "total_tests_final": sum(d["tests_final"] for d in ok),
            },
        }
        if decomp:
            sa, sw, icc, msb, msw = decomp
            rep["anova"] = {
                "k_classes": len(groups),
                "sigma_between_var": sa,
                "sigma_within_var": sw,
                "icc1": icc,
                "ms_between": msb,
                "ms_within": msw,
            }
            lines.append(
                f"arm {a}: n_ok={len(ok)} classes={len(groups)} "
                f"var_within={sw:.5f} var_between={sa:.5f} ICC={icc:.3f} "
                f"sd_within={math.sqrt(sw):.4f} sd_between={math.sqrt(sa):.4f}"
            )
        else:
            lines.append(f"arm {a}: n_ok={len(ok)} (insufficient data for ANOVA)")
        summary["arms"][a] = rep

    with open(os.path.join(OUT_DIR, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    with open(os.path.join(OUT_DIR, "summary.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")

    # Per-run CSV for pgfplots figures: arm, class, run, mutation_score
    with open(os.path.join(OUT_DIR, "scores.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["arm", "class", "run", "mutation_score"])
        for a in sorted(arms):
            for d in arms[a]:
                if d["status"] == "ok":
                    w.writerow([a, d["class"].split(".")[-1], d["run"], f"{d['mutation_score']:.4f}"])

    print("\n".join(lines))
    print(f"records={len(rows)} written to {OUT_DIR}/")


if __name__ == "__main__":
    main()
