"""From the PIRL extracts to the shares of Figure 6 (Jacobs and Canedy 2026), by the paper's Appendix A and log/frozen.txt.

usage: python3 -I code/figure6.py <extract folder> <task-construct.zip> <CPI csv> <output folder>
         [--occ a|b] [--weights ipw|none] [--plant none|P1|P2|P2b|P3]

Writes <output folder>/results.tsv (measure, cohort, value) and counts.tsv. Printed targets are not in this file.
"""
import sys, os, glob, io, zipfile, argparse, time
import numpy as np, pandas as pd, pyarrow.parquet as pq
import statsmodels.api as sm

T0 = time.time()
def log(*a):
    print(f"[{time.time()-T0:6.0f}s]", *a, flush=True)

ap = argparse.ArgumentParser()
ap.add_argument("extracts"); ap.add_argument("taskzip"); ap.add_argument("cpi"); ap.add_argument("out")
ap.add_argument("--occ", default="a", choices=["a", "b"])
ap.add_argument("--weights", default="ipw", choices=["ipw", "none"])
ap.add_argument("--plant", default="none", choices=["none", "P1", "P2", "P2b", "P3"])
A = ap.parse_args()
os.makedirs(A.out, exist_ok=True)

files = sorted(glob.glob(os.path.join(A.extracts, "py20*.parquet")))
if len(files) != 7:
    sys.exit(f"STOP: expected 7 extracts (py2017 to py2023) in {A.extracts}, found {len(files)}")
for f in [A.taskzip, A.cpi]:
    if not os.path.exists(f):
        sys.exit(f"STOP: input missing: {f}")

# ---- 1. one record per participation period: key (state, ID, exit date), latest file wins (frozen 4)
keys, pys, rows_in = [], [], {}
for f in files:
    t = pq.read_table(f, columns=["key", "file_py"])
    keys.append(t.column("key").to_numpy()); pys.append(t.column("file_py").to_numpy())
    rows_in[os.path.basename(f)] = t.num_rows
K = np.concatenate(keys); P = np.concatenate(pys); del keys, pys
order = np.lexsort((P, K))           # by key, then file year
Ks = K[order]
last = np.ones(len(Ks), bool); last[:-1] = Ks[1:] != Ks[:-1]
keep = np.zeros(len(K), bool); keep[order[last]] = True
del K, P, Ks, order, last
log("records read", sum(rows_in.values()), "unique periods", int(keep.sum()))

cols = ["entry", "exit", "occ_pre", "occ_q1", "occ_q2", "occ_q4", "w_m3", "w_m2", "w_m1", "w_p1", "w_p2", "w_p3", "w_p4",
        "train", "sex", "edu", "emp", "lowinc", "race", "s_ad", "s_dw", "s_yo", "s_dwg", "s_wp", "age", "exitpy", "file_py"]
parts, off = [], 0
for f in files:
    n = rows_in[os.path.basename(f)]
    m = keep[off:off + n]; off += n
    d = pq.read_table(f, columns=cols).to_pandas()
    parts.append(d[m])
D = pd.concat(parts, ignore_index=True); del parts, keep
N = len(D)
D["trained"] = (D["train"] == 1).astype("int8")
log("sample", N, "trained", int(D.trained.sum()))

# ---- 2. task scores, occupation match (frozen 5)
z = zipfile.ZipFile(A.taskzip)
T = pd.read_stata(io.BytesIO(z.read("onet-soc.dta")))
T = T.dropna(subset=["onetsoccode"])
if A.plant == "P2":                          # planted: wrong key (Census occ2000 code instead of the SOC code)
    T["code"] = T["occ2000"].astype(int)
else:
    T["code"] = T["onetsoccode"].astype(int)
T1 = T.groupby("code").agg(r_cog=("r_cog", "first"), r_man=("r_man", "first"))
cog = T1["r_cog"].to_dict(); man = T1["r_man"].to_dict()
if A.occ == "b":                             # diagnostic reading: group means for codes the list lacks
    Tw = T.copy(); Tw["socwt"] = Tw["socwt"].fillna(0)
    def gmean(key):
        g = Tw.assign(g=key(Tw["code"])).groupby("g")
        return {k: (np.average(v.r_cog, weights=v.socwt + 1e-12), np.average(v.r_man, weights=v.socwt + 1e-12)) for k, v in g}
    broad = gmean(lambda c: c // 10); minor = gmean(lambda c: c // 1000); major = gmean(lambda c: c // 10000)

def attach(code):
    c = pd.Series(code)
    rc = c.map(cog).astype(float); rm = c.map(man).astype(float)
    if A.occ == "b":
        miss = rc.isna() & (c > 0)
        for grp, f in [(broad, lambda x: x // 10), (minor, lambda x: x // 1000), (major, lambda x: x // 10000)]:
            # trailing-zero codes mark the level shown: 6-digit with xx000 is a minor group, x0000 a major group
            if grp is broad:
                sel = miss & (c % 1000 != 0)
            elif grp is minor:
                sel = miss & (c % 1000 == 0) & (c % 10000 != 0) | (miss & rc.isna() & (c % 1000 != 0))
            else:
                sel = miss & rc.isna()
            g = f(c[sel]).map(lambda k: grp.get(k, (np.nan, np.nan)))
            rc[sel] = rc[sel].fillna(g.map(lambda t: t[0])); rm[sel] = rm[sel].fillna(g.map(lambda t: t[1]))
            miss = rc.isna() & (c > 0)
    return rc.to_numpy(), rm.to_numpy()

pre_code = D["occ_pre"].to_numpy()
post_code = np.where(D.occ_q1 > 0, D.occ_q1, np.where(D.occ_q2 > 0, D.occ_q2, D.occ_q4))
if A.plant == "P2b":                         # planted: pre and post codes swapped
    pre_code, post_code = post_code, pre_code
rc_pre, rm_pre = attach(pre_code); rc_post, rm_post = attach(post_code)

wpre = D[["w_m3", "w_m2", "w_m1"]].to_numpy("float64")
wpost = D[["w_p1", "w_p2", "w_p3", "w_p4"]].to_numpy("float64")
has_pre = ~np.isnan(wpre).all(1); has_post = ~np.isnan(wpost).all(1)
occ_ok = ~np.isnan(rc_pre) & ~np.isnan(rc_post) & ~np.isnan(rm_pre) & ~np.isnan(rm_post)
C = has_pre & has_post & occ_ok
D["calc"] = C.astype("int8")
if C.sum() == 0:
    pd.DataFrame(columns=["measure", "cohort", "value"]).to_csv(os.path.join(A.out, "results.tsv"), sep="\t", index=False)
    sys.exit("STOP: no calculable period (no occupation code met the task file)")
log("calculable", int(C.sum()), "pre code present", int((pre_code > 0).sum()), "post code present", int((post_code > 0).sum()),
    "pre matched", int((~np.isnan(rc_pre)).sum()), "post matched", int((~np.isnan(rc_post)).sum()))

# ---- 3. wages: deflate by calendar year of each quarter, mean, IHS, winsorize, min-max (frozen 6)
cpi = pd.read_csv(A.cpi)
cpi["year"] = pd.to_datetime(cpi.iloc[:, 0]).dt.year
cpi = cpi.set_index("year").iloc[:, 1].astype(float)   # column 2 = index value
defl = (cpi / cpi.loc[2010]).to_dict()
ci = np.where(C)[0]
def qyear(date, shift):
    y = date // 10000; mth = (date // 100) % 100
    q = y * 4 + (mth - 1) // 3 + shift
    return q // 4
ent = D["entry"].to_numpy()[ci]; ext = D["exit"].to_numpy()[ci]
def deflate(w, dates, shifts):
    out = np.empty_like(w)
    for j, s in enumerate(shifts):
        yrs = qyear(dates, s)
        f = pd.Series(yrs).map(defl).to_numpy(float)
        if np.isnan(f[~np.isnan(w[:, j])]).any():
            sys.exit("STOP: a wage quarter falls in a year without CPI")
        out[:, j] = w[:, j] / f
    return out
wp = deflate(wpre[ci], ent, [-3, -2, -1]); wq = deflate(wpost[ci], ext, [1, 2, 3, 4])
a_pre = np.arcsinh(np.nanmean(wp, 1)); a_post = np.arcsinh(np.nanmean(wq, 1))

def wz_minmax(x_pre, x_post):
    J = np.concatenate([x_pre, x_post])
    lo, hi = np.percentile(J, [1, 99])
    xp, xq = np.clip(x_pre, lo, hi), np.clip(x_post, lo, hi)
    J = np.clip(J, lo, hi); mn, mx = J.min(), J.max()
    return (xq - mn) / (mx - mn) - (xp - mn) / (mx - mn)
IW = wz_minmax(a_pre, a_post)
IC = wz_minmax(rc_pre[ci], rc_post[ci])
IM = wz_minmax(rm_pre[ci], rm_post[ci])
In = 0.5 * IW - 0.25 * IC - 0.25 * IM

# ---- 4. inverse probability weights (frozen 9)
cat = ["sex", "race", "edu", "emp", "exitpy"]
binv = ["s_ad", "s_dw", "s_yo", "s_dwg", "s_wp", "lowinc", "trained"]
X = D[cat + binv].copy()
for c in cat + binv:
    v = X[c]; ok = v >= 0
    if c == "trained":
        continue
    X.loc[~ok, c] = v[ok].mode().iloc[0]
age = D["age"].astype(float); age = age.fillna(age.median())
X["age_i"] = age.round().astype("int16")
X["calc"] = D["calc"]
cells = X.groupby(cat + binv + ["age_i"], observed=True)["calc"].agg(["sum", "count"]).reset_index()
log("covariate cells", len(cells))
mu, sd = age.mean(), age.std()
Z = pd.get_dummies(cells[cat].astype("category"), drop_first=True).astype(float)
for c in binv:
    Z[c] = (cells[c] > 0).astype(float)
Z["age_std"] = (cells["age_i"] - mu) / sd
Z = sm.add_constant(Z)
y = np.column_stack([cells["sum"], cells["count"] - cells["sum"]])
fit = sm.GLM(y, Z, family=sm.families.Binomial()).fit()
cells["p"] = fit.predict(Z)
pC = C.mean()
cells["w"] = (pC / cells["p"]) if A.plant != "P3" else cells["p"]   # P3 planted: wrong weight
Xc = X.iloc[ci][cat + binv + ["age_i"]].reset_index(drop=True)
w = Xc.merge(cells[cat + binv + ["age_i", "w"]], on=cat + binv + ["age_i"], how="left")["w"].to_numpy()
if np.isnan(w).any():
    sys.exit("STOP: a calculable period has no weight")
if A.weights == "none":
    w = np.ones_like(w)
ess = w.sum() ** 2 / (w ** 2).sum()
log("logit converged", fit.converged, "P(C=1)", round(pC, 5), "ESS", round(ess))

# ---- 5. shares by cohort (eq. 14, Figure 6)
tr_all = D["trained"].to_numpy(); tr = tr_all[ci]
res = []
for g, lab in [(0, "No"), (1, "Yes")]:
    m = tr == g; ww = w[m]
    if A.plant == "P1":   # planted: denominator = every period of the cohort, not only calculable ones
        den = (tr_all == g).sum() * ww.mean()
    else:
        den = ww.sum()
    res += [("share_cognitive_down", lab, (ww * (IC[m] < 0)).sum() / den),
            ("share_manual_down", lab, (ww * (IM[m] < 0)).sum() / den),
            ("share_wage_up", lab, (ww * (IW[m] > 0)).sum() / den),
            ("incidence", lab, (ww * (In[m] > 0)).sum() / den),
            ("intensity", lab, (ww * In[m] * (In[m] > 0)).sum() / max((ww * (In[m] > 0)).sum(), 1e-12)),
            ("mean_In", lab, np.average(In[m], weights=ww)),
            ("mean_IW", lab, np.average(IW[m], weights=ww)),
            ("mean_minus_IC", lab, np.average(-IC[m], weights=ww)),
            ("mean_minus_IM", lab, np.average(-IM[m], weights=ww)),
            ("count_all", lab, int((tr_all == g).sum())),
            ("count_calculable", lab, int(m.sum())),
            ("pct_with_index", lab, m.sum() / (tr_all == g).sum())]
pd.DataFrame(res, columns=["measure", "cohort", "value"]).to_csv(os.path.join(A.out, "results.tsv"), sep="\t", index=False)
pd.DataFrame([("records_read", sum(rows_in.values())), ("unique_periods", N), ("calculable", int(C.sum())),
              ("ESS", ess), ("p_calc", pC), ("cells", len(cells))] + [("rows_" + k, v) for k, v in rows_in.items()],
             columns=["item", "value"]).to_csv(os.path.join(A.out, "counts.tsv"), sep="\t", index=False)
log("written", A.out, "options", vars(A))
