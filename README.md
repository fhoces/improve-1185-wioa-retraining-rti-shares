# Improvement of "Did US Worker Retraining Reduce Participant Automation Exposure?" (Jacobs and Canedy)

arXiv 2605.03767, version 1, May 2026, https://arxiv.org/abs/2605.03767

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

**Level since 31 December 2026.** The study as published: 2 of 6. With this improvement: 5 of 6. The level with this improvement went from 6 to 5: the task scores come finished from another study and enter only as an input, which counts as processed data, and level 6 needs raw data. See the note of that date at the end of the report.

**29 December 2026.** The level with this improvement went from 4 to 6 of 6. The census project's match rule changed that day to within 10 percent of the printed number, with no rounding condition; see the note of that date at the end of the report. 29 December 2026: level 4 to 6, match rule changed to within 10 percent of the printed number (was 4 percent and rounding).

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written by the
census project, that rebuilds the paper's Figure 6 (the share of participants whose routine cognitive and routine manual task intensity
fell, with and without formal training) from the Labor Department's public WIOA participant records and the Acemoglu and Autor task
scores. Ours are 0.240 and 0.239 without training and 0.386 and 0.297 with training, against the printed 0.22, 0.22, 0.39 and 0.29:
all four are within 10 percent, a match under the census project's rule since 29 December 2026 (one of four matched under the
earlier rule, so the first verdict was a miss). Everything is in `improved/`. It holds no file of the authors
and no data file of the Labor Department.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2605.03767.
- **The participant records**: WIOA Performance Records Public Use Files (PIRL), fourth-quarter files of program years 2017 to 2023, and
  their record layouts, from https://www.dol.gov/agencies/eta/performance/results-archive. About 10.5 GB in all. Names, sizes and
  sha256 hashes are in `improved/inputs/SOURCES.tsv`; `improved/code/download_pirl.sh` fetches them.
- **The task scores**: `task-construct.zip` (it holds `onet-soc.dta`), the "Task measure construction" file of the data archive of
  Daron Acemoglu, https://economics.mit.edu/people/faculty/daron-acemoglu/data-archive.
- **The price index**: FRED series CPIAUCNS, annual average, a copy in `improved/inputs/`.

## Running

Python 3 with numpy, pandas, pyarrow and statsmodels. Put the seven PIRL files in one folder and `task-construct.zip` in its `tasks/`
subfolder. From `improved/`:

    python3 code/run_all.py <PIRL folder>

The first run writes parquet extracts of the needed columns (about 1.3 GB, in `<PIRL folder>/extract/` unless `--extracts` is given);
later runs reuse them. `--skip-extra` runs only the frozen chain, its check against the printed values and an independent
recomputation; without it the diagnostics and the planted errors run too. The run ends with exit code 1 because the main result is a
miss under the rule in force when the code was written; that is by design. Every step uses at most two threads.
