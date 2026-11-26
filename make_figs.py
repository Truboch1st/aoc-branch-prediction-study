import sys, os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Usage: python make_figs.py <summary_by_run.csv> <output_dir> [run_number]
# If the table has a "run" column, only the given run (default 1 = primary run) is plotted.
summary_csv, out_dir = sys.argv[1], sys.argv[2]
run_number = int(sys.argv[3]) if len(sys.argv) > 3 else 1
os.makedirs(out_dir, exist_ok=True)
sm = pd.read_csv(summary_csv)
if "run" in sm.columns:
    sm = sm[sm.run == run_number]

# Light-mode tokens (reference palette): surface, ink, categorical slots 1-2, blue ordinal ramp.
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e3e2de"
BLUE, ORANGE = "#2a78d6", "#eb6834"
RAMP = ["#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]   # steps 250, 400, 550, 700 (ordinal, light surface)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": GRID, "axes.facecolor": SURFACE, "figure.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
})

SIZES = [(8192, "8,192 (32 KB, fits L1)"), (131072, "131,072 (512 KB, fits L2)"),
         (2097152, "2,097,152 (8 MB, fits L3)"), (16777216, "16,777,216 (64 MB, RAM)")]

def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)

# ---- Figure 1: ratio vs share of elements passing, -O0, one line per array size ----
t = sm[sm.label == "gcc_O0"]
fig, ax = plt.subplots(figsize=(6.4, 3.8))
clean(ax)
ax.axhline(1.0, color=INK2, linewidth=1, linestyle=(0, (4, 3)))
ax.text(57, 1.05, "ratio = 1 (no difference)", va="bottom", ha="left", color=INK2, fontsize=8)
for (n, name), col in zip(SIZES, RAMP):
    d = t[t.n == n].sort_values("prob")
    ax.fill_between(d.prob, d.ci_lo, d.ci_hi, color=col, alpha=0.18, linewidth=0)
    ax.plot(d.prob, d.ratio, color=col, linewidth=2, marker="o", markersize=5,
            markeredgecolor=SURFACE, markeredgewidth=1.5, label=name)
ax.set_xlabel("Elements that satisfy the condition (%)")
ax.set_ylabel("Time ratio, unsorted / sorted")
ax.set_xticks([0, 10, 50, 90, 100])
ax.set_xlim(-3, 118)
ax.set_ylim(0.8, 4.5)
ax.set_title("GCC -O0: slowdown on unsorted data", loc="left", fontsize=10.5, color=INK, pad=10)
leg = ax.legend(title="Array size (elements)", frameon=False, fontsize=8, title_fontsize=8, loc="upper left")
leg.get_title().set_color(INK2)
for tx in leg.get_texts():
    tx.set_color(INK2)
fig.tight_layout()
fig.savefig(os.path.join(out_dir, "fig1_ratio_O0.png"), dpi=200)
plt.close(fig)

# ---- Figure 2: ns per element at 50 %, sorted vs unsorted, per optimisation level ----
t = sm[sm.prob == 50]
levels = ["gcc_O0", "gcc_O1", "gcc_O2", "gcc_O3"]
names = ["-O0", "-O1", "-O2", "-O3"]
fig, axes = plt.subplots(1, 4, figsize=(10, 3.4), sharey=True)
w = 0.38
for ax, (n, title) in zip(axes, SIZES):
    clean(ax)
    d = t[t.n == n].set_index("label").loc[levels]
    xs = range(len(levels))
    ax.bar([x - w / 2 - 0.02 for x in xs], d.med_unsorted, w, color=BLUE, edgecolor=SURFACE, linewidth=1.5, label="Unsorted")
    ax.bar([x + w / 2 + 0.02 for x in xs], d.med_sorted, w, color=ORANGE, edgecolor=SURFACE, linewidth=1.5, label="Sorted")
    ax.set_xticks(list(xs))
    ax.set_xticklabels(names)
    ax.set_title(title, fontsize=8.5, color=INK2, loc="left")
axes[0].set_ylabel("Median time per element (ns)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=2, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 1.02))
fig.suptitle("")
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(os.path.join(out_dir, "fig2_ns_per_element_50pct.png"), dpi=200)
plt.close(fig)
print("ok")