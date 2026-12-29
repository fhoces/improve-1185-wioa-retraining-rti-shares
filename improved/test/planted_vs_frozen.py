"""A planted error is caught when it stops the run or moves at least one of the four main shares off the frozen run's
value rounded to two digits. usage: python3 -I test/planted_vs_frozen.py <out folder>"""
import sys, os, pandas as pd
out = sys.argv[1]
M = ["share_cognitive_down", "share_manual_down"]
def four(d):
    p = os.path.join(out, d, "results.tsv")
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        return None
    r = pd.read_csv(p, sep="\t"); r = r[r.measure.isin(M)]
    return None if r.empty else {(a, b): round(v, 2) for a, b, v in r[["measure", "cohort", "value"]].itertuples(index=False)}
ref = four("frozen"); lines = []; ok = True
for d in ["plant_P1", "plant_P2", "plant_P2b", "plant_P3"]:
    x = four(d)
    if x is None:
        lines.append(f"{d}\tCAUGHT\trun stopped, no shares"); continue
    moved = [f"{k[0]}/{k[1]} {ref[k]:.2f}->{x[k]:.2f}" for k in ref if x[k] != ref[k]]
    lines.append(f"{d}\t{'CAUGHT' if moved else 'NOT CAUGHT'}\t" + "; ".join(moved))
    ok &= bool(moved)
print("\n".join(lines)); sys.exit(0 if ok else 1)
