"""Compare out/results.tsv with the printed targets by the frozen match rule (log/frozen.txt, point 2).
usage: python3 -I test/check.py <results.tsv> <targets.tsv> <checks.txt>
Match: within 4 percent in levels and same sign, AND rounds to the printed digits when digits <= 2 (counts: 4 percent only).
The level needs all four main shares to match. Exit code 0 when all four match, 1 otherwise."""
import sys, pandas as pd
r = pd.read_csv(sys.argv[1], sep="\t"); t = pd.read_csv(sys.argv[2], sep="\t")
m = t.merge(r, on=["measure", "cohort"], how="left")
lines, main_ok = [], 0
for _, x in m.iterrows():
    v, p = x["value"], x["printed"]
    if pd.isna(v):
        ok, why = False, "not computed"
    else:
        band = abs(v - p) <= 0.04 * abs(p) and (v * p > 0)
        rnd = True if x["digits"] in (0, 3) else round(v, int(x["digits"])) == round(p, int(x["digits"]))
        if x["digits"] == 3:   # printed as a one-decimal percentage
            rnd = round(v * 100, 1) == round(p * 100, 1)
        ok = band and rnd; why = f"band {'in' if band else 'out'}, rounding {'same' if rnd else 'differs'}"
    if x["main"] == "yes" and ok:
        main_ok += 1
    lines.append(f"{'MAIN' if x['main']=='yes' else 'side'}\t{x['measure']}\t{x['cohort']}\tours {v:.4f}\tprinted {p}\t"
                 f"{'PASS' if ok else 'FAIL'}\t{why}\t{x['place']}")
lines.append(f"MAIN SHARES MATCHED: {main_ok} of 4 -> {'MATCH' if main_ok == 4 else 'MISS'}")
open(sys.argv[3], "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
sys.exit(0 if main_ok == 4 else 1)
