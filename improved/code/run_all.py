"""One command for the whole chain of study 1185 (Figure 6).

usage: python3 code/run_all.py <PIRL folder> [--cpi <CPIAUCNS_annual.csv>] [--extracts <folder>] [--out <folder>]

<PIRL folder> holds the seven WIOAPerformanceRecords_PY20xxQ4 files and tasks/task-construct.zip (see inputs/SOURCES.tsv).
Steps: extracts (skipped when present), the frozen chain, the diagnostics, the planted errors, the check against the
printed values (test/check.py). Every process runs with two threads at most.
"""
import sys, os, subprocess, argparse, glob

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
ap = argparse.ArgumentParser()
ap.add_argument("pirl"); ap.add_argument("--cpi", default=os.path.join(ROOT, "inputs", "CPIAUCNS_annual.csv"))
ap.add_argument("--extracts", default=None); ap.add_argument("--out", default=os.path.join(ROOT, "out"))
ap.add_argument("--skip-extra", action="store_true", help="only the frozen run and its check")
A = ap.parse_args()
env = dict(os.environ, OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", MKL_NUM_THREADS="2", NUMEXPR_MAX_THREADS="2",
           POLARS_MAX_THREADS="2")
ext = A.extracts or os.path.join(A.pirl, "extract")
task = os.path.join(A.pirl, "tasks", "task-construct.zip")
for p in [A.cpi, task]:
    if not os.path.exists(p):
        sys.exit(f"STOP: input missing: {p}")
for y in range(2017, 2024):
    if not glob.glob(os.path.join(A.pirl, f"WIOAPerformanceRecords_PY{y}Q4_*")) and not os.path.exists(os.path.join(ext, f"py{y}.parquet")):
        sys.exit(f"STOP: PIRL file of PY{y} Q4 missing in {A.pirl}")

def run(cmd):
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, env=env).returncode

if len(glob.glob(os.path.join(ext, "py20*.parquet"))) < 7:
    if run(["bash", os.path.join(HERE, "extract_all.sh"), A.pirl, ext]) != 0:
        sys.exit("STOP: extraction failed")
fig = [sys.executable, "-I", os.path.join(HERE, "figure6.py"), ext, task, A.cpi]
chk = [sys.executable, "-I", os.path.join(ROOT, "test", "check.py")]
tgt = os.path.join(ROOT, "test", "targets.tsv")
main = os.path.join(A.out, "frozen")
if run(fig + [main]) != 0:
    sys.exit("STOP: frozen run failed")
rc = run(chk + [os.path.join(main, "results.tsv"), tgt, os.path.join(A.out, "checks.txt")])
# independent recomputation of every measure (added at the second check)
if run([sys.executable, "-I", os.path.join(ROOT, "test", "cross_check.py"), ext, task, A.cpi,
        os.path.join(main, "results.tsv")]) != 0:
    sys.exit("STOP: the independent cross-check disagrees with the frozen run")
if A.skip_extra:
    sys.exit(rc)
for name, opts in [("diag_occ_b", ["--occ", "b"]), ("diag_unweighted", ["--weights", "none"]),
                   ("plant_P1", ["--plant", "P1"]), ("plant_P2", ["--plant", "P2"]), ("plant_P2b", ["--plant", "P2b"]),
                   ("plant_P3", ["--plant", "P3"])]:
    d = os.path.join(A.out, name)
    run(fig + [d] + opts)
    r = run(chk + [os.path.join(d, "results.tsv"), tgt, os.path.join(d, "checks.txt")])
    print(f"{name}: check {'passed (all four match)' if r == 0 else 'FAILED'}", flush=True)
sys.exit(rc)
