# Run-to-run variance in LLM-generated unit tests: replication package

Replication package for the manuscript "Run-to-Run Variance in LLM-Generated Unit Tests: A Mutation-Analysis Study on Apache Commons Lang" (Jiaxi Zhao, independent researcher).

The study generated 1,040 JUnit 5 test suites for 34 classes of Apache Commons Lang with three LLMs in four arms, scored them with PIT mutation testing, and measured how much the mutation score changes between runs with the same prompt.

## Contents

| Path | What it holds |
| --- | --- |
| `RESEARCH_PROTOCOL.md`, `PROTOCOL_AMENDMENT_v1.1.md` | Protocol frozen before data collection and one amendment (arm D model change) |
| `gen.py` | Calls the model APIs to generate test suites (needs `GEMINI_API_KEY` and `GROQ_API_KEY`) |
| `eval.py` | Compiles, runs and mutation-tests each suite, writes one JSON result per run |
| `analyze.py` | Variance and ICC analysis over the results |
| `select_classes.py`, `genfigs.py`, `refs2bib.py` | Class selection, early figure script, reference helper |
| `pom.xml` | Maven file listing the PIT, JUnit and plugin versions used |
| `raw_llm_responses.zip` | Raw API responses (`raw/`) and pilot calls (`pilot_raw/`, not used in analysis) |
| `eval_results.zip` | Per-run evaluation results (`eval/`) |
| `analysis_config_logs.zip` | `analysis/` (scores.csv, variance_final.json, summary.json, var_classes_A.json), `config/` (prompt and class list), `logs/` |
| `paper_source.zip` | Manuscript LaTeX source, bibliography, and the scripts and TeX that draw every figure from the data |

Unzip the archives in the repository root to restore the directory layout the scripts expect (`raw/`, `eval/`, `analysis/`, `config/`, `paper/`).

## Notes

- Subject code: Apache Commons Lang (Apache-2.0), commit `6586fbf3b469afe2092605cb154371dbf795b5e7`. It is not copied here. Build it separately and point the scripts at it.
- Tool versions: JDK 17, JUnit 5.13.4, PIT 1.30.2, pitest-junit5-plugin 1.2.3.
- The final variance numbers are in `analysis/variance_final.json`.
- The figures are drawn by TikZ/pgfplots code from the data files. The package contains no image files.
- No API keys are included. The scripts read keys from environment variables.
- Funnel: 1,040 generated, 719 compiled and scored.

## AI use

Large language models are the object of the study (models, dates and settings are in the manuscript). An AI system was also used to help draft the manuscript text and to write the analysis and figure-drawing code.

## Licence

Code: MIT (see `LICENSE`). Raw model outputs are provided for replication.
