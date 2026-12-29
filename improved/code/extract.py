"""Extract the columns needed for Figure 6 from one WIOA PIRL public use file, read in streamed blocks (never unpacked to disk).

usage: python3 -I code/extract.py <pirl file (.csv or .csv.gz)> <program year of the file> <output .parquet>

Keeps records that are not reportable individuals and have an exit date (paper, Section 3). Writes compact numeric columns.
The key of a participation period (state, encrypted ID, exit date) is stored as a 64-bit hash.
"""
import sys, re, gzip, time
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.csv as pv, pyarrow.parquet as pq

pa.set_cpu_count(1); pa.set_io_thread_count(1)  # two files run at once: two threads in all

# calculated items: CALC40xx (PY2022 on) = PIRL30xx (PY2017 to PY2021), from the record layouts
CALC = {"state": ("CALC4000", "PIRL3000"), "reportable": ("CALC4006", "PIRL3006"),
        "s_ad": ("CALC4001", "PIRL3001"), "s_dw": ("CALC4002", "PIRL3002"), "s_yo": ("CALC4003", "PIRL3003"),
        "s_dwg": ("CALC4004", "PIRL3004"), "s_wp": ("CALC4005", "PIRL3005"), "race": ("CALC4020", "PIRL3023"),
        "age": ("CALC4039", "PIRL3042"), "exitpy": ("CALC4040", "PIRL3043")}
PIRL = {"id": "PIRL100", "entry": "PIRL900", "exit": "PIRL901", "train": "PIRL1300", "occ_pre": "PIRL403",
        "occ_q1": "PIRL1610", "occ_q2": "PIRL1612", "occ_q4": "PIRL1613",
        "w_m3": "PIRL1700", "w_m2": "PIRL1701", "w_m1": "PIRL1702",
        "w_p1": "PIRL1703", "w_p2": "PIRL1704", "w_p3": "PIRL1705", "w_p4": "PIRL1706",
        "sex": "PIRL201", "edu": "PIRL408", "emp": "PIRL400", "lowinc": "PIRL802"}


def norm(s):
    return re.sub(r'[\s\-"]', "", s)


def main(path, py, out):
    t0 = time.time()
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", errors="replace") as fh:
        header = fh.readline().rstrip("\r\n").split(",")
    # the PY2022 Q4 file glues two names ("CALC4041REPORT_QUARTER") while its rows carry both fields: split them
    fixed = []
    for h in header:
        m = re.fullmatch(r'"?(CALC\d{4})(REPORT_QUARTER)"?', h.strip())
        fixed += [m.group(1), m.group(2)] if m else [h]
    header = fixed
    names = {norm(h): h for h in header}
    pick = {}
    for k, v in PIRL.items():
        if v not in names:
            sys.exit(f"STOP: column {v} not in {path}")
        pick[k] = names[v]
    for k, (new, old) in CALC.items():
        mid = "PIRL" + new[4:]   # PY2021 Q4 names the calculated items PIRL40xx
        src = new if new in names else mid if mid in names else old if old in names else None
        if src is None:
            sys.exit(f"STOP: neither {new} nor {old} in {path}")
        pick[k] = names[src]
    inv = {v: k for k, v in pick.items()}
    ropts = pv.ReadOptions(block_size=64 << 20, use_threads=True, column_names=header, skip_rows=1)
    copts = pv.ConvertOptions(include_columns=list(pick.values()),
                              column_types={c: pa.string() for c in pick.values()}, strings_can_be_null=False)
    bad = [0]
    def skip(row):
        bad[0] += 1
        return "skip"
    popts = pv.ParseOptions(invalid_row_handler=skip, newlines_in_values=False)
    reader = pv.open_csv(path, read_options=ropts, convert_options=copts, parse_options=popts)
    writer = None; n_in = 0; n_out = 0; n_rep = 0; n_noexit = 0
    for batch in reader:
        d = batch.to_pandas().rename(columns=inv)
        n_in += len(d)
        d = d.apply(lambda s: s.str.strip())
        rep = d["reportable"] == "1"
        noexit = d["exit"] == ""
        n_rep += int(rep.sum()); n_noexit += int((~rep & noexit).sum())
        d = d[~rep & ~noexit]
        o = pd.DataFrame(index=d.index)
        o["key"] = pd.util.hash_pandas_object(d["state"] + "|" + d["id"] + "|" + d["exit"], index=False).astype("uint64")
        o["file_py"] = np.int16(py)
        o["state"] = d["state"].astype("category")
        for c in ["entry", "exit"]:
            o[c] = pd.to_numeric(d[c], errors="coerce").fillna(0).astype("int32")
        for c in ["occ_pre", "occ_q1", "occ_q2", "occ_q4"]:
            o[c] = pd.to_numeric(d[c], errors="coerce").fillna(0).astype("int32")
        for c in ["w_m3", "w_m2", "w_m1", "w_p1", "w_p2", "w_p3", "w_p4"]:
            o[c] = pd.to_numeric(d[c], errors="coerce").astype("float32")
        for c in ["train", "sex", "edu", "emp", "lowinc", "race", "s_ad", "s_dw", "s_yo", "s_dwg", "s_wp"]:
            o[c] = pd.to_numeric(d[c], errors="coerce").fillna(-1).astype("int8")
        o["age"] = pd.to_numeric(d["age"], errors="coerce").astype("float32")
        o["exitpy"] = pd.to_numeric(d["exitpy"], errors="coerce").fillna(-1).astype("int16")
        o["state"] = o["state"].astype(str)
        tb = pa.Table.from_pandas(o, preserve_index=False)
        if writer is None:
            writer = pq.ParquetWriter(out, tb.schema, compression="zstd")
        writer.write_table(tb.cast(writer.schema))
        n_out += len(o)
    if writer is None:
        sys.exit(f"STOP: no record kept from {path} (bad rows {bad[0]})")
    writer.close()
    print(f"{path.split('/')[-1]}\tread {n_in}\treportable {n_rep}\tno_exit {n_noexit}\tkept {n_out}\t"
          f"bad_rows {bad[0]}\tseconds {time.time()-t0:.0f}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
