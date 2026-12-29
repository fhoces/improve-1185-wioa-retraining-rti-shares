"""Made-up extracts with the schema of code/extract.py, for a smoke test of code/figure6.py. No printed target is used."""
import sys, os, io, zipfile, numpy as np, pandas as pd
out, taskzip = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(1)
codes = pd.read_stata(io.BytesIO(zipfile.ZipFile(taskzip).read("onet-soc.dta"))).onetsoccode.dropna().astype(int).to_numpy()
for py in range(2017, 2024):
    n = 20000
    ex = rng.integers(0, 700, n); exit_ = pd.to_datetime("2016-07-01") + pd.to_timedelta(ex, "D") + pd.DateOffset(years=py - 2017)
    entry = exit_ - pd.to_timedelta(rng.integers(0, 300, n), "D")
    def occ(p):
        c = rng.choice(codes, n); c = np.where(rng.random(n) < 0.1, c // 1000 * 1000, c)
        return np.where(rng.random(n) < p, c, 0).astype("int32")
    d = pd.DataFrame({"key": rng.integers(0, 2**63, n, dtype=np.int64).astype("uint64"), "file_py": np.int16(py), "state": "ZZ",
        "entry": entry.strftime("%Y%m%d").astype(int).astype("int32"), "exit": exit_.strftime("%Y%m%d").astype(int).astype("int32"),
        "occ_pre": occ(0.3), "occ_q1": occ(0.3), "occ_q2": occ(0.2), "occ_q4": occ(0.2)})
    for c in ["w_m3", "w_m2", "w_m1", "w_p1", "w_p2", "w_p3", "w_p4"]:
        d[c] = np.where(rng.random(n) < 0.4, np.nan, np.round(rng.lognormal(8.5, 1, n))).astype("float32")
    d["train"] = np.where(rng.random(n) < 0.05, 1, 0).astype("int8")
    for c, k in [("sex", 3), ("edu", 9), ("emp", 4), ("lowinc", 2), ("race", 8), ("s_ad", 2), ("s_dw", 2), ("s_yo", 2), ("s_dwg", 2), ("s_wp", 2)]:
        d[c] = rng.integers(0, k, n).astype("int8")
    d["age"] = rng.integers(16, 80, n).astype("float32"); d["exitpy"] = np.int16(py)
    d.to_parquet(f"{out}/py{py}.parquet", index=False)
