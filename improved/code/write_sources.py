"""Write inputs/SOURCES.tsv (work folder) and README.md (disk folder) from the download record and file hashes.
usage: python3 -I code/write_sources.py <disk folder> <work folder>"""
import sys, os, hashlib, glob, datetime

disk, work = sys.argv[1], sys.argv[2]
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()

rows = []
for line in open(os.path.join(disk, "downloads.tsv")):
    name, size, h, url, when = line.rstrip("\n").split("\t")
    rows.append((name, size, h, url, when[:10], "WIOA PIRL public use file (Q4 annual), Labor Department ETA"))
rows.sort()
LAY = "https://www.dol.gov/sites/dolgov/files/"
lay_urls = {
    2017: LAY + "eta/performance/pdfs/PY2017/WIOA%20Performance%20Records%20Public%20Use%20File%20Record%20Layout%20PY2017Q4.pdf",
    2018: LAY + "eta/performance/pdfs/PY2018/WIOA%20Performance%20Records%20Public%20Use%20File%20Record%20Layout%20PY2018Q4.pdf",
    2019: LAY + "eta/performance/pdfs/PY2019/WIOA%20Performance%20Records%20Public%20Use%20File%20Record%20Layout%20PY2019Q4.pdf",
    2020: LAY + "eta/performance/pdfs/PY2020/WIOA_Performance_Records_Public_Use_File_Record_Layout_PY2020Q4.pdf",
    2021: LAY + "ETA/Performance/pdfs/PY2021/WIOA%20Performance%20Records%20Public%20Use%20File%20Record%20Layout%20PY2021Q4.pdf",
    2022: LAY + "ETA/Performance/pdfs/PY2022/WIOA%20Performance%20Records%20Public%20Use%20File%20Record%20Layout%20PY2022Q4.pdf",
    2023: LAY + "ETA/Performance/PY23%20Databooks/PY2023Appendix/WIOA%20Performance%20Records%20Public%20Use%20File%20Record%20Layout%20PY2023Q4.pdf"}
for y, u in lay_urls.items():
    p = os.path.join(disk, "layouts", f"PUF_Record_Layout_PY{y}Q4.pdf")
    rows.append((f"layouts/{os.path.basename(p)}", str(os.path.getsize(p)), sha(p), u, "2026-12-29", "record layout of the file"))
p = os.path.join(disk, "tasks", "task-construct.zip")
rows.append(("tasks/task-construct.zip", str(os.path.getsize(p)), sha(p),
             "https://www.dropbox.com/s/835jzwyo0o0x0xn/task-construct%281%29.zip?dl=1 (link 'Task measure construction' on "
             "https://economics.mit.edu/people/faculty/daron-acemoglu/data-archive)", "2026-12-29",
             "Acemoglu and Autor (2011) task measures; onet-soc.dta inside is used"))
p = os.path.join(work, "inputs", "CPIAUCNS_annual.csv")
rows.append(("inputs/CPIAUCNS_annual.csv (work folder)", str(os.path.getsize(p)), sha(p),
             "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS&fq=Annual&fam=avg", "2026-12-29",
             "CPI-U all items, U.S. city average, NSA, annual average, 1982-84=100"))
hdr = "file\tbytes\tsha256\taddress\tdate\twhat"
open(os.path.join(work, "inputs", "SOURCES.tsv"), "w").write(hdr + "\n" + "\n".join("\t".join(r) for r in rows) + "\n")

md = ["# WIOA PIRL public use files for the improvement of census row 1185", "",
      "This folder serves the improvement of census row 1185, \"Did US Worker Retraining Reduce Participant Automation "
      "Exposure?\" (Jacobs and Canedy, 2026). It holds the files from which the study's Figure 6 is rebuilt.", "",
      f"Downloaded on 29 December 2026 by script (curl) from the Labor Department's Employment and Training Administration, "
      "page https://www.dol.gov/agencies/eta/performance/results-archive (section \"WIOA Individual Performance Records "
      "(Public Use Data)\"). Public files, no sign-in. The project lead allowed the download of the seven files.", "",
      "- `WIOAPerformanceRecords_PY20xxQ4_*`: the WIOA Performance Records Public Use File (PIRL) of the fourth quarter of "
      "program years 2017 to 2023. Six are gzip-compressed CSV; the PY2023 file is published as plain CSV. They are kept as "
      "downloaded. Files ending in `.done` are empty markers of a finished download.",
      "- `layouts/`: the record layout (PDF) of each file.",
      "- `tasks/task-construct.zip`: task measures of Acemoglu and Autor (2011), from the authors' data archive page; "
      "`onet-soc.dta` inside it is the file the study names.",
      "- `extract/`: our compact extracts (only the columns and records the rebuild needs), made by the improvement's code.", "",
      "| file | bytes | sha256 | address |", "|---|---|---|---|"]
md += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |" for r in rows if not r[0].startswith("inputs/")]
open(os.path.join(disk, "README.md"), "w").write("\n".join(md) + "\n")
print(len(rows), "sources written")
