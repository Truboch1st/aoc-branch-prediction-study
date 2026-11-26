"""Compare two measurement runs and write a pooled summary.

Usage: python analyze_runs.py <data_dir>
Reads results_gcc_O*_run1.csv and results_gcc_O*_run2.csv from <data_dir>.
Writes summary_pooled.csv and summary_by_run.csv into <data_dir>.
"""
import sys, glob, os, re
import numpy as np
import pandas as pd

data_dir = sys.argv[1]
frames = []
for f in sorted(glob.glob(os.path.join(data_dir, "results_gcc_O*_run*.csv"))):
    run = int(re.search(r"_run(\d+)\.csv$", f).group(1))
    frames.append(pd.read_csv(f).assign(run=run, file=os.path.basename(f)))
df = pd.concat(frames, ignore_index=True)
runs = sorted(df.run.unique())

# ---------- validation ----------
print("rows per file:\n", df.groupby("file").size().to_string())
g = df.groupby(["label", "run", "order", "prob_pct", "n_elements"]).size()
print("\nrepeats per configuration and run: min", g.min(), "max", g.max(), "| configurations x runs:", len(g))
print("distinct checksums per (n, prob) over everything (must be 1):",
      sorted(df.groupby(["n_elements", "prob_pct"])["checksum"].nunique().unique().tolist()))
print("missing values:", int(df.isna().sum().sum()))

rng = np.random.default_rng(1)

def boot_ratio(a, b, k=2000):
    ra = rng.choice(a, (k, len(a)))
    rb = rng.choice(b, (k, len(b)))
    return np.percentile(np.median(ra, axis=1) / np.median(rb, axis=1), [2.5, 97.5])

def summarise(sub):
    u = sub[sub.order == "unsorted"]["ns_per_element"].to_numpy()
    s = sub[sub.order == "sorted"]["ns_per_element"].to_numpy()
    lo, hi = boot_ratio(u, s)
    return dict(med_unsorted=np.median(u), med_sorted=np.median(s),
                iqr_u=np.subtract(*np.percentile(u, [75, 25])),
                iqr_s=np.subtract(*np.percentile(s, [75, 25])),
                ratio=np.median(u) / np.median(s), ci_lo=lo, ci_hi=hi, n_samples=len(u))

# ---------- per run ----------
rows = []
for (lab, run, p, n), sub in df.groupby(["label", "run", "prob_pct", "n_elements"]):
    rows.append(dict(label=lab, run=run, prob=p, n=n, **summarise(sub)))
by_run = pd.DataFrame(rows)
by_run.to_csv(os.path.join(data_dir, "summary_by_run.csv"), index=False)

# ---------- pooled ----------
rows = []
for (lab, p, n), sub in df.groupby(["label", "prob_pct", "n_elements"]):
    rows.append(dict(label=lab, prob=p, n=n, **summarise(sub)))
pooled = pd.DataFrame(rows)
pooled.to_csv(os.path.join(data_dir, "summary_pooled.csv"), index=False)

pd.set_option("display.width", 220)
if len(runs) >= 2:
    a, b = runs[0], runs[1]
    m = by_run[by_run.run == a].merge(by_run[by_run.run == b], on=["label", "prob", "n"], suffixes=("_a", "_b"))
    m["ratio_diff"] = m.ratio_b - m.ratio_a
    m["rel_time_shift_unsorted"] = m.med_unsorted_b / m.med_unsorted_a - 1
    m["rel_time_shift_sorted"] = m.med_sorted_b / m.med_sorted_a - 1
    print(f"\n=== run {a} vs run {b}: reproducibility ===")
    for lab, t in m.groupby("label"):
        print(f"{lab}: ratio differs by at most {t.ratio_diff.abs().max():.3f} "
              f"(median |diff| {t.ratio_diff.abs().median():.3f}); "
              f"absolute time shift: unsorted {t.rel_time_shift_unsorted.abs().max()*100:.1f}% max, "
              f"sorted {t.rel_time_shift_sorted.abs().max()*100:.1f}% max")
    worst = m.reindex(m.ratio_diff.abs().sort_values(ascending=False).index).head(5)
    print("\nlargest run-to-run differences in the ratio:")
    print(worst[["label", "prob", "n", "ratio_a", "ratio_b", "ratio_diff"]].round(3).to_string(index=False))
    # does each run agree on whether the effect exists? (CI excludes 1 by more than 5 %)
    def big(r): return (r.ratio > 1.05) | (r.ratio < 0.95)
    m["effect_a"] = big(m.rename(columns={"ratio_a": "ratio"}))
    m["effect_b"] = big(m.rename(columns={"ratio_b": "ratio"}))
    print("\nconfigurations where the two runs disagree on 'effect present (>5 % difference)':",
          int((m.effect_a != m.effect_b).sum()), "of", len(m))

for lab in sorted(pooled.label.unique()):
    t = pooled[pooled.label == lab]
    print(f"\n=== {lab}: POOLED ratio of medians unsorted/sorted (rows = % passing, cols = array elements)")
    print(t.pivot(index="prob", columns="n", values="ratio").round(3).to_string())
    print(f"range of ratio: {t.ratio.min():.3f} .. {t.ratio.max():.3f}")

o = pooled[pooled.label != "gcc_O0"]
print("\n-O1..-O3 pooled: min/max ratio", round(o.ratio.min(), 3), round(o.ratio.max(), 3),
      "| max CI half-width", round(((o.ci_hi - o.ci_lo) / 2).max(), 3))