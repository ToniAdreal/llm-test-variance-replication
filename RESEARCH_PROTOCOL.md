# SQJ-001 Research Protocol v1 (frozen before formal data collection)
Frozen: 2026-12-06 (PST), before any non-pilot LLM call. Pilot files in pilot_raw/ are NOT used in analysis.

Working topic: Run-to-run variability of the mutation score of LLM-generated unit-test suites.
RQ1 How large is the within-prompt (run-to-run) variance of mutation score, relative to between-class variance, for fixed model and prompt?
RQ2 How much can repeated generation reduce uncertainty of an estimated mean mutation score (variance ceiling) and does model ranking stay stable?
RQ3 Does temperature 0 remove the variability? (Gemini small subset only)
RQ4 How often are generated suites invalid (compile failure, failing tests), and does validity vary between runs?
Hypotheses (exploratory, stated before data): H1 within-class run variance is non-negligible vs between-class variance; H2 T=0 reduces but does not remove variance. No confirmatory claim beyond these.

Subjects: 34 classes of Apache Commons Lang (Apache-2.0), commit 6586fbf3b469afe2092605cb154371dbf795b5e7 (config/classes.json; selection script select_classes.py, seed 20261206; rule: public class, 60-900 non-comment LOC, names excluding thread/time/random/reflection etc.). "small" subset = 12 smallest.
Prompt: config/prompt.txt, source with block comments removed. Fixed seed = run index.
Arms: A) gemini-3.5-flash-lite, 34 classes, temp 0.7, up to 20 runs (run-major order). B) gemini-3.5-flash-lite, small subset, temp 0, 10 runs. C) groq openai/gpt-oss-20b, small subset, temp 0.7, up to 10 runs. D) local Ollama qwen3:8b (run by author on own laptop), small subset, temp 0.7, 10 runs.
Metric: PIT 1.30.2 DEFAULTS mutators, mutation score = (killed+timed out)/total mutants of the target class. Tool chain: JDK 17, JUnit 5.13.4, pitest-junit5-plugin 1.2.3.
Validity: compile failure = invalid (no repair). Failing test methods are deleted (up to 4 rounds JUnit, 3 rounds PIT green check); counts recorded. Suites with no tests left = invalid.
Analysis: variance decomposition (class, run within class), bootstrap CIs, Friedman/Wilcoxon for model comparison with Holm correction, effect sizes. Negative results reported.
Limits: free-tier quotas; possible training-data contamination for Commons Lang; single library; results model-version dependent (logged per call).
