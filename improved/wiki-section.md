## Improvement log (2026-12-29)

- Search: github.com/jcanedy/retrainability-index still answers "not found"; no package of the authors anywhere. Route 2 (public data).
- Downloaded from dol.gov (results archive), allowed by the project lead: the seven WIOA PIRL public use files, Q4 of PY2017 to PY2023 (six csv.gz of 0.61 to 1.04 GB, PY2023 a plain CSV of 5.40 GB; 10.5 GB in all, more than the 4 GB estimated), their record layouts, and the Acemoglu-Autor task file (task-construct.zip, onet-soc.dta). Hashes in inputs/SOURCES.tsv and the disk folder's README.
- Frozen before any value (07:55): exact 6-digit match of the published codes (O*NET 10.0, SOC 2000 base) to onetsoccode; post occupation closest to exit; latest file per period; stabilized IPW as in Table 5; all four shares must match.
- Result, weighted: 0.240, 0.239 (no training) and 0.386, 0.297 (training) against printed 0.22, 0.22, 0.39, 0.29. 1 of 4 matches: miss, level 5.
- Side numbers: incidence 0.558/0.600 (0.58/0.61); wage share 0.569/0.722 (0.60/0.76); periods 26.93 million (23.76); calculable 287,780 (229,966); ESS 101,925 (about 100,200).
- Diagnostics after the result: unweighted 2 of 4 (0.241, 0.240, 0.392, 0.290); group-mean fallback for unmatched codes 0 of 4.
- Planted errors (wrong denominator, Census key, swapped codes, wrong weight): all fail and all move the shares; the wrong weight puts one share on the printed 0.29.
- Clean-copy rerun identical.
- Open: why our sample is 13 percent larger (window of the paper ends at PY2024 Q3, a file no longer published).

## Second check (2026-12-29)

- A new agent wrote its own program from the paper and the frozen note before opening ours, and read the seven raw public files itself rather than our extracts.
- Its numbers equal ours to every digit: 0.240, 0.239 (no training) and 0.386, 0.297 (training) against printed 0.22, 0.22, 0.39, 0.29; 26,929,895 periods; 287,780 with an index; effective sample size 101,925. The match rule was applied right: 1 of 4, miss, level 5.
- No error found in the chain. The frozen note names the calculated items of the program year 2021 file wrongly (PIRL30xx; the file has PIRL40xx), but the extractor reads the right items.
- Its own planted error (post-exit wage quarters dated from the entry date) moved the wage shares and passed the existing checks, so an independent recomputation of every measure was added to the run; it catches that error and agrees with the frozen run.
- After the result, as diagnostics only: about 608,000 overlapping periods of the same person in two files are kept apart by the key; exits in program years 2017 to 2023 alone give 224,629 periods with an index (paper 229,966) and the same verdict (1 of 4). The wage shares stay near 0.57 and 0.72 under other wage readings.
