"""Independent recomputation of the chain of code/figure6.py, written by the second checker, compared with a results file.

usage: python3 -I test/cross_check.py <extract folder> <task-construct.zip> <CPI csv> <results.tsv>

Recomputes, by separate code, every share, mean and count that figure6.py writes for the frozen formulation, from the
same extracts, and compares each with <results.tsv> (relative difference at most 1e-6). Exit code 0 when all agree,
1 otherwise. It was added because an error planted by the checker in the wage step (post-exit quarters dated from the
entry date instead of the exit date) moved the wage shares but passed test/check.py and test/planted_vs_frozen.py.
Printed targets are not in this file.
"""
import sys, os, glob, io, zipfile
import numpy as np, pandas as pd, pyarrow.parquet as pq, statsmodels.api as sm

ext, taskzip, cpicsv, resfile = sys.argv[1:5]
files = sorted(glob.glob(os.path.join(ext, "py20*.parquet")))
assert len(files) == 7, files

# one record per (state, ID, exit), latest file
kf = pd.concat([pq.read_table(f, columns=["key", "file_py"]).to_pandas().assign(row=lambda d: np.arange(len(d)))
                for f in files], ignore_index=True)
kf = kf.sort_values(["key", "file_py"], kind="stable").drop_duplicates("key", keep="last")
cols = ["entry", "exit", "occ_pre", "occ_q1", "occ_q2", "occ_q4", "w_m3", "w_m2", "w_m1", "w_p1", "w_p2", "w_p3", "w_p4",
        "train", "sex", "edu", "emp", "lowinc", "race", "s_ad", "s_dw", "s_yo", "s_dwg", "s_wp", "age", "exitpy"]
parts = []
for f in files:
    py = int(os.path.basename(f)[2:6])
    rows = np.sort(kf.loc[kf.file_py == py, "row"].to_numpy())
    parts.append(pq.read_table(f, columns=cols).to_pandas().iloc[rows])
D = pd.concat(parts, ignore_index=True); del parts, kf
yes = (D["train"] == 1).to_numpy()

# task scores: exact code
z = zipfile.ZipFile(taskzip)
t = pd.read_stata(io.BytesIO(z.read("onet-soc.dta"))).dropna(subset=["onetsoccode"])
t["code"] = t["onetsoccode"].round().astype(int)
t = t.drop_duplicates("code").set_index("code")
post = D["occ_q1"].where(D["occ_q1"] > 0, D["occ_q2"].where(D["occ_q2"] > 0, D["occ_q4"]))
pre = D["occ_pre"]
ok = pre.isin(t.index) & post.isin(t.index)
ok &= D[["w_m3", "w_m2", "w_m1"]].notna().any(axis=1) & D[["w_p1", "w_p2", "w_p3", "w_p4"]].notna().any(axis=1)
calc = ok.to_numpy()
C = D[calc].reset_index(drop=True); pre, post = pre[calc].to_numpy(), post[calc].to_numpy()

# wages: each quarter by the CPI of its calendar year, 2010 = 1
cpi = pd.read_csv(cpicsv).dropna(); cpi["y"] = cpi.iloc[:, 0].str[:4].astype(int)
f = dict(zip(cpi["y"], cpi.iloc[:, 1].astype(float) / float(cpi.loc[cpi.y == 2010].iloc[0, 1])))
def quarter(d):
    d = pd.to_datetime(d.astype(str), format="%Y%m%d")
    return d.dt.year * 4 + (d.dt.month - 1) // 3
qe, qx = quarter(C["entry"]), quarter(C["exit"])
def mean_defl(cols, q, shifts):
    return pd.concat([C[c].astype(float) / ((q + s) // 4).map(f) for c, s in zip(cols, shifts)], axis=1).mean(axis=1)
a_pre = np.arcsinh(mean_defl(["w_m3", "w_m2", "w_m1"], qe, [-3, -2, -1]).to_numpy())
a_post = np.arcsinh(mean_defl(["w_p1", "w_p2", "w_p3", "w_p4"], qx, [1, 2, 3, 4]).to_numpy())
def change(x, y):
    lo, hi = np.percentile(np.r_[x, y], [1, 99])
    return (np.clip(y, lo, hi) - np.clip(x, lo, hi)) / (hi - lo)
IW = change(a_pre, a_post)
IC = change(t.loc[pre, "r_cog"].to_numpy(float), t.loc[post, "r_cog"].to_numpy(float))
IM = change(t.loc[pre, "r_man"].to_numpy(float), t.loc[post, "r_man"].to_numpy(float))
In = 0.5 * IW - 0.25 * IC - 0.25 * IM

# stabilized weights: logit of calculability on covariate cells
X = D[["sex", "race", "edu", "emp", "exitpy", "s_ad", "s_dw", "s_yo", "s_dwg", "s_wp", "lowinc"]].copy()
for c in X.columns:
    X[c] = X[c].where(X[c] >= 0, X.loc[X[c] >= 0, c].mode().iloc[0])
age = D["age"].astype(float); age = age.fillna(age.median())
X["yes"] = yes.astype(int); X["age"] = age.round(); X["c"] = calc.astype(int)
g = X.groupby(list(X.columns[:-1]))["c"].agg(["sum", "count"]).reset_index()
Z = pd.get_dummies(g[["sex", "race", "edu", "emp", "exitpy"]].astype("category"), drop_first=True).astype(float)
for c in ["s_ad", "s_dw", "s_yo", "s_dwg", "s_wp", "lowinc", "yes"]:
    Z[c] = (g[c] > 0).astype(float)
Z["age"] = (g["age"] - age.mean()) / age.std()
Z = sm.add_constant(Z)
g["p"] = sm.GLM(np.c_[g["sum"], g["count"] - g["sum"]], Z, family=sm.families.Binomial()).fit().predict(Z)
w = X[calc].merge(g, on=list(X.columns[:-1]), how="left")["p"].to_numpy()
w = calc.mean() / w

ours = {}
for lab, m in [("No", ~yes[calc]), ("Yes", yes[calc])]:
    ww = w[m]
    ours[("share_cognitive_down", lab)] = np.average(IC[m] < 0, weights=ww)
    ours[("share_manual_down", lab)] = np.average(IM[m] < 0, weights=ww)
    ours[("share_wage_up", lab)] = np.average(IW[m] > 0, weights=ww)
    ours[("incidence", lab)] = np.average(In[m] > 0, weights=ww)
    ours[("intensity", lab)] = np.average(In[m][In[m] > 0], weights=ww[In[m] > 0])
    ours[("mean_In", lab)] = np.average(In[m], weights=ww)
    ours[("mean_IW", lab)] = np.average(IW[m], weights=ww)
    ours[("mean_minus_IC", lab)] = -np.average(IC[m], weights=ww)
    ours[("mean_minus_IM", lab)] = -np.average(IM[m], weights=ww)
    n_all = int((~yes).sum() if lab == "No" else yes.sum())
    ours[("count_all", lab)] = n_all
    ours[("count_calculable", lab)] = int(m.sum())
    ours[("pct_with_index", lab)] = m.sum() / n_all
r = pd.read_csv(resfile, sep="\t")
bad = 0
for meas, lab, v in r[["measure", "cohort", "value"]].itertuples(index=False):
    o = ours.get((meas, lab))
    same = o is not None and abs(o - v) <= 1e-6 * max(abs(v), 1e-9)
    bad += not same
    print(f"{meas}\t{lab}\tresults {v:.6f}\tcross-check {o if o is None else round(o, 6)}\t{'AGREE' if same else 'DIFFER'}")
missing = set(ours) - set(zip(r.measure, r.cohort))
if missing:
    bad += len(missing); print("not in results:", sorted(missing))
print("CROSS-CHECK:", "all agree" if bad == 0 else f"{bad} differ")
sys.exit(0 if bad == 0 else 1)
