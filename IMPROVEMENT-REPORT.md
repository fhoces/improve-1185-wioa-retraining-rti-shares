# Improvement report: WIOA retraining and automation exposure, Figure 6 rebuilt from the Labor Department's public records

| | |
|---|---|
| Study | Did US Worker Retraining Reduce Participant Automation Exposure? |
| Authors | Julian Jacobs and Jordan Canedy, 2026 |
| Version used | arXiv 2605.03767, version 1 (May 2026), https://arxiv.org/abs/2605.03767 |
| Census score before | 2 of 6: the method is described in detail, but no code or data by the authors can be opened |
| Census score after | 5 of 6 since 31 December 2026: all four shares match under the 10 percent rule; the task scores come finished from another study and enter as an input, which counts as processed data; level 6 needs raw data. Before that date: 6 of 6 since 29 December 2026 (matches, from raw data), under the match rule of that date: within 10 percent of the printed number (note of 29 December 2026 below). Before: 4 of 6: the chain runs from public files and the main number misses; mark "our code, from the agency's public records; 1 of 4 shares matches" |
| Date | 29 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 10.33 dollars at API list prices: 6.53 for the searches, the code and its checks and 3.80 for the second check and this repository |

## 1. Summary
The authors published no code or data, so nothing could be run. This improvement downloads the Labor Department's public participant records (seven annual files, about 50 million records), builds the authors' sample, task scores and weights from the paper's text, and computes Figure 6. All four main shares land within 0.02 of the printed values, but by the census project's rule (each must round to the printed two digits and lie within 4 percent) only one matches, so the score was 4. It is 5 of 6 now: see the notes of 29 and 31 December 2026.

## 2. What the authors published
The paper (arXiv, version 1) and a publication page. No code, no data, no supplement. Places searched on 29 December 2026: the GitHub repository named in a search index, github.com/jcanedy/retrainability-index (still "not found"; the account lists two other repositories); a GitHub search for "retrainability" (no related repository). The census project's earlier searches (23 December 2026) of arXiv, the publisher's page, the authors' pages, Zenodo, Hugging Face and the web found nothing either.

## 3. What was improved
Code of ours, written from the paper's Section 3, Appendix A.1 and A.2 and the record layouts of the files, runs the whole chain from the agency's public records to Figure 6 (folder `code/`).
- `extract.py` reads each public use file in streamed blocks, without unpacking it, and keeps only the needed columns of participants who are not "reportable individuals" and have an exit date.
- `figure6.py` keeps one record per participation period (state, encrypted ID and exit date; the latest file wins), attaches routine cognitive and routine manual task scores to the occupation before and after the program, builds the wage change (deflated, inverse hyperbolic sine, winsorized, min-max normalized), the index of equation 12, stabilized inverse probability weights from a logistic model of which periods have an index (equation 13), and the shares of Figure 6.
- `run_all.py` runs everything, including two diagnostics and four planted errors. `test/check.py` applies the match rule to the printed values, which live only in `test/targets.tsv`.

Result (frozen formulation, weighted):

| Share of periods with a fall in routine task intensity | Printed | Ours | Match |
|---|---|---|---|
| No formal training, routine cognitive | 0.22 | 0.240 | no |
| No formal training, routine manual | 0.22 | 0.239 | no |
| Formal training, routine cognitive | 0.39 | 0.386 | yes |
| Formal training, routine manual | 0.29 | 0.297 | no (rounds to 0.30) |

Side numbers: the incidence of a positive index is 0.558 and 0.600 (printed 0.58 and 0.61); the share with a wage gain is 0.569 and 0.722 (printed 0.60 and 0.76); periods 25,775,652 and 1,154,243 (printed 22,681,874 and 1,080,810); periods with an index 287,780 (printed 229,966); effective sample size 101,925 (printed about 100,200). The qualitative finding holds in our numbers: training goes with more moves to less routine work, but most trainees do not move.

## 4. How it was checked
- The match rule and the choices were written down before any value was computed (frozen note, 29 December 2026, 07:55).
- The frozen run: 1 of 4 main shares matches. Miss.
- A rerun from a clean copy in a temporary folder gives an identical results file.
- Four planted errors: a wrong sample (shares over all periods, not those with an index), a wrong occupation key (Census codes instead of SOC codes), pre and post occupations swapped, and a wrong weight (the propensity instead of its inverse). Each fails the match rule and each moves at least one share off the frozen run (the wrong key stops the run). The wrong weight moves the trained manual share to 0.29, the printed value, while two other shares move away.
- Diagnostics after the result, not counted: without weights, 2 of 4 shares match (0.241, 0.240, 0.392, 0.290); with group means for occupation codes the task file lacks, 0 of 4.
- The seven files' column layouts were checked against the record layouts; no row of the seven files was rejected by the reader.
- Second check by a new agent (29 December 2026). It wrote its own program from the paper and the frozen note, read the seven raw files itself (not our extracts), and got the same four shares, the same counts (26,929,895 periods, 287,780 with an index) and the same effective sample size, to every digit. It found no error in the chain. It planted an error of its own (post-exit wage quarters dated from the entry date): the wage shares moved, but the match-rule check and the planted-error test did not catch it, so it added an independent recomputation of every measure (`test/cross_check.py`, run by `run_all.py`), which catches it (10 measures differ) and agrees with the frozen run. The frozen note names the calculated items of the program year 2021 file as PIRL30xx; that file names them PIRL40xx, and the extractor reads the right ones.

## 5. What it does not do
It does not reproduce the authors' sample: our count of periods is about 13 percent larger than theirs, and our count of periods with an index is about 25 percent larger. The cause is not fully known. Two findings of the second check, after the result: the key (state, ID, exit date) leaves about 608,000 pairs of overlapping periods of the same person in two files (an exit date that changed between files), almost none of them with an index; and keeping only exits in program years 2017 to 2023 gives 21.6 million periods and 224,629 with an index (2 percent under the paper's 229,966), with the same verdict on the shares (0.238, 0.236, 0.391, 0.297: 1 of 4). The wage shares stay near 0.57 and 0.72 when the winsorizing is left out or zero wages are treated as missing. The paper names a window that ends at program year 2024, quarter 3; that quarterly file is no longer published, and the seven annual files reach back to exits in July 2016. It does not rebuild the industry-subsector version of the index, the XGBoost model, the matching estimates or any table other than the side numbers above. The wages in the public files are randomly altered by the agency for confidentiality; this does not touch the occupation shares except through which periods have an index.

## 6. Choices the paper does not state
Each is in `out/choices.tsv` and the frozen note. The ones that matter:
- How the occupation codes meet the task file: exact 6-digit match. The agency's layouts say the published codes were cross walked to O*NET 10.0, which shares its SOC 2000 base with the task file. Codes shown only at a group level (trailing zeros) have no score and the period has no index.
- Which post-program occupation: the one closest to the exit (first quarter, then second, then fourth).
- Which record when a period appears in several annual files: the latest.
- The weighting of Figure 6: the paper does not name it. Its incidence bars equal the weighted Table 5, so the weights were used.
- Funding stream in the weight model: five yes/no indicators, since people served by several streams have no stated rule.
- Deflation: each wage quarter by the annual consumer price index of its own calendar year, 2010 = 1.

## 7. How to get the data
- WIOA Performance Records Public Use Files, fourth quarter of program years 2017 to 2023, from the Labor Department's Employment and Training Administration, page "WIOA Performance Results Archive" (dol.gov/agencies/eta/performance/results-archive). Public, no sign-in. Six are gzip CSV files of 0.6 to 1.0 GB, the last a plain CSV of 5.4 GB. Names, sizes and SHA-256 hashes are in `inputs/SOURCES.tsv`.
- Task scores: `onet-soc.dta` of Acemoglu and Autor (2011), inside "Task measure construction" on the data archive page of Daron Acemoglu at MIT. Public.
- Consumer price index: FRED series CPIAUCNS, annual average. Public.
The repository holds no data.

## 8. How to run it
Python 3.11 with pandas 2.2, pyarrow 16, statsmodels 0.14, numpy. Put the seven files and `tasks/task-construct.zip` in one folder, then `python3 code/run_all.py <that folder>`. The run reads about 50 million records; with two threads it takes about 10 minutes for the extracts and about one minute for each run of the chain, with under 6 GB of memory.

## 9. Files
- `original/`: none (the authors published nothing).
- `code/`: download script, extractor, chain, sources writer, one-command runner.
- `test/`: printed targets, the match-rule checker, the planted-error test, the independent cross-check added at the second check, a generator of made-up extracts used once as a smoke test.
- `out/`: results of the frozen run, the diagnostics and the planted errors; `checks.txt`, `choices.tsv`.
- `log/frozen.txt`: the note frozen before the run.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. This report was written under the earlier rule (within 4 percent, and in some cases rounding to the printed digits). Nothing in the code or the outputs changed. All four shares are within 10 percent of the printed ones: 0.240 against 0.22 (9.1 percent), 0.386 against 0.39, 0.239 against 0.22 (8.6 percent) and 0.297 against 0.29. A match, close to the limit of the rule, and at the level fixed before the run for a match from the agency's raw public records: 6 of 6.

29 December 2026: level 4 to 6, match rule changed to within 10 percent of the printed number (was 4 percent and rounding).

## Note of 31 December 2026: the level of the study

Some levels of the census changed on this date, after a second assessment of its studies. Nothing in the code or the results of this repository changed. The level with this improvement went from 6 to 5: the task scores come finished from another study and enter only as an input, which counts as processed data, and level 6 needs raw data. The code still starts from the Labor Department's public participant records. The task scores of the occupations come finished from another study (Acemoglu and Autor) and enter only as an input. The working notes (`improved/log/` and `improved/wiki-section.md`) keep the levels of their date, on the scale of 1 to 7 used until 29 December 2026.

31 December 2026: as published 2 of 6, unchanged; with this improvement 6 to 5 of 6.
