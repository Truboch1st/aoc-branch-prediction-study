# Sorted vs. unsorted data in a conditional loop: a measurement study

Code, raw data and analysis for the course paper *"Does the Sorted-Data Speed Advantage in a Conditional Loop Persist on a Modern CPU?"* (Architecture of Computers).

A C++ benchmark sums the elements of an `int` array that are `>= threshold`. It is compiled with GCC at `-O0`..`-O3` and timed on sorted and unsorted data for 5 taken probabilities (0, 10, 50, 90, 100 %) and 4 array sizes (8,192 .. 16,777,216 elements). Each configuration is measured 30 times (median, bootstrap 95 % CI for the ratio unsorted/sorted).

## Contents

| Path | What it is |
|---|---|
| `bench.cpp` | The benchmark (Windows API used for thread pinning and priority). |
| `run_all.bat` | Builds `-O0`..`-O3` with g++ and runs the benchmark; `run_all.bat <N>` writes `results_gcc_O*_run<N>.csv`. |
| `data/results_gcc_O*_run*.csv` | Raw measurements: run 1 (primary) and run 2 (replication) for `-O0`..`-O3`; run 3 for `-O0` only (added after noise in run 2, see the paper). 1200 rows per file. |
| `data/summary_by_run.csv`, `data/summary_pooled.csv` | Output of `analyze_runs.py`. |
| `analyze_runs.py` | Validation, per-run and pooled summaries, bootstrap CI, run-to-run comparison. |
| `make_figs.py` | Figures 1 and 2 of the paper. |
| `figs/` | The generated figures. |
| `asm/conditional_sum_asm_listing.txt` | Assembly of `conditional_sum` at `-O0`..`-O3` (Appendix A of the paper). |
| `asm/asm_probe.cpp` | Small probe used while checking the generated code; it is **not** the measured source (it uses `unsigned long`, 32-bit on Windows), the listing above was generated from `bench.cpp`. |
| `requirements.txt` | Python packages. |

## Environment of the reported measurements

Windows 25H2, Intel Core i9-11900H, GCC 16.2.0 (Rev4, Built by MSYS2 project), `-std=c++17`, no `-march` flag (baseline x86-64). Laptop on mains power, maximum-performance mode, other applications closed. Analysis with Python 3.15.2 (`py` launcher), pandas 3.1.1, NumPy 2.5.5, matplotlib 3.11.2.

## Reproduce the measurements

In a console where `g++` is available, in the folder with `bench.cpp`:

```
run_all.bat 1
```

The program is called as `bench <label> [rounds=30] [cpu=2]`; the benchmark pins itself to logical processor 2, so change `cpu` on machines with fewer processors. Move the resulting CSV files into `data/`.

## Reproduce the analysis and figures

```
py -m pip install -r requirements.txt
py analyze_runs.py data
py make_figs.py data/summary_by_run.csv figs 1
```

`analyze_runs.py` prints validation checks (row counts, checksums), run-to-run differences and ratio tables, and rewrites the two summary CSVs. Applied to the CSV files in `data/` it reproduces the committed summary tables (checked: maximum difference 0.0). The bootstrap uses a fixed seed.

## Limitations

One processor, one compiler version, one simple loop; branch mispredictions were not measured with hardware counters. See the paper, Section 5.4.
