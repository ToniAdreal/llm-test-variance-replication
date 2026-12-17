# Variance decomposition replication supplement

Companion data for: "Where the Variance Lives: Decomposing Run-to-Run Variation
in LLM-Generated Java Test Suites" (submitted to Empirical Software
Engineering, manuscript EMSE-D-26-02003, 2026-12-17).

The candidate archive (generated suites, PIT runs) lives in this repository
(raw_llm_responses.zip, eval_results.zip). This supplement adds the
variance-study layer that was frozen before the decomposition was computed.

## Files

- `VARIANCE_CONTRACT.md` — analysis plan frozen before the decomposition ran.
- `variance_rows.csv` — one row per extractable candidate (999 rows):
  class, model, temperature, run, compile, admitted, suite size, and PIT
  mutation score / killed / total for the 389 admitted suites.
- `variance_analysis.py` — the frozen analysis that produced the paper's
  statistics from the companion SQJ frozen packages (candidate manifest,
  review results, PIT results and mutations.xml kill sets). A full rerun
  needs those package inputs, which ship in this repository's eval archive.
- `verify_from_rows.py` — standalone check that recomputes every
  sums-of-squares share and the temperature contrast from
  `variance_rows.csv` alone and compares them with the frozen JSON
  (7/7 MATCH). Kill-set Jaccard needs the PIT mutations.xml files and is
  the one statistic not recomputed from the CSV.
- `VARIANCE_RESULTS.json` — frozen output of `variance_analysis.py`.
- `make_figures.py` — renders all 16 manuscript figures from the frozen
  results and rows.

## Headline numbers and where they come from

| Manuscript claim | Source field |
|---|---|
| Class = 75.2% of mutation-score variance | `A_score_shares.class` = 0.7521 |
| Model = 3.4% of score variance, 10.3% of size variance | `A_score_shares.model`, `A_size_shares.model` |
| Cell (class x model x temperature) = 82.0%, run-to-run residual = 18.0% | `A_cell_share_score`, `A_within_cell_share_score` |
| Class = 48.0% of admission variance | `A_admission_shares.class` |
| Within-cell SD median 0.017 (36 cells with >=3 suites) | `B_within_cell_sd` |
| Kill-set Jaccard 0.982 within cell vs 0.944 between models | `C_within_cell_jaccard`, `C_between_model_jaccard` |
| Rank stability Spearman 0.958 (19 classes) | `D_rank_stability` |
| Gemini admission 59.2% at t0 (n=120) vs 39.2% at t0.7 (n=664) | `E_temperature` |
| Per-model admission / compile / score / size | `per_model` |

Independent recomputation from `variance_rows.csv` via `verify_from_rows.py`
reproduces the frozen values exactly (7/7 MATCH): score class 0.752069,
model 0.033988, cell 0.819945, admission class 0.479868, size model 0.103497,
Gemini admission 0.591667 (t0) vs 0.391566 (t0.7).

## SHA-256

- VARIANCE_CONTRACT.md 357f5d8339c2f053e586511a47b8ccc53a2a28a802a4f1e01cc21ec8011e2afc
- variance_analysis.py d0bcc659b6055803e41e409945b42295c5a502b7794090ac31be5816629715eb
- VARIANCE_RESULTS.json 187d6b305de51509f4546ad42135c55084ea94b6d973261378f4b63fdb907269
- variance_rows.csv bdc324062ad633c02fd4df136e15f9de2f9ace042f074ade7675f108b012132a
- make_figures.py b376d4710a564c6ef32984ef5ee4ae3f663ff7f391ca1c5602b3a5181f948648
- verify_from_rows.py dea729c1cd80edbb7f64b1de5a616a330ddceed19d9ea29cd131e418ee878238

Submitted manuscript PDF sha256 991736bcf53f6e20d9fae780c57000f9751c566ace4e08b32c6b7d7f38863b;
source package sha256 df69abd25996f1d007a65f0462708d4d230489a358178458fdad7e83d4cefddf.
