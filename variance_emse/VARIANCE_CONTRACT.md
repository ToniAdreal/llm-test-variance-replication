# Variance study v2 — frozen experiment contract (2026-12-17)

Question: how much of the run-to-run variation in LLM-generated Java test
suites is attributable to the target class, the generator model, the
temperature, and pure run-to-run randomness within an identical cell?

Data (all frozen, no new generation):
- Manifest: 1,052 records (999 extractable), model/condition/run labels.
- Admission outcomes: dev review run 3 (165) + holdout review (834).
- Mutation outcomes: dev PIT (66 suites) + holdout PIT (323 suites),
  per-suite kill sets from mutations.xml files.

Outcomes:
1. Compile success (binary, n=999).
2. Admission (binary, n=999).
3. Mutation score = killed / class mutant total (admitted suites, n=389).
4. Suite size = test-method count (n=999 extractable).

Factors: class (34), model (3: Gemini 3.5 Flash-Lite, GPT-OSS-20B,
Qwen3.8-27B), temperature (Gemini t0.7 vs t0; other models t0.7 only,
temperature nested within Gemini), run (replicate within class x model x
temperature cell).

Predeclared analyses:
A. Variance decomposition: eta-squared of class, model, temperature
   (within Gemini), and residual (run) for outcomes 1-4, via one-way and
   nested ANOVA sums of squares. Binary outcomes use the same SS
   decomposition on 0/1 values (linear probability decomposition),
   reported as shares, no significance claims beyond descriptive shares.
B. Within-cell dispersion: per-cell SD and coefficient of variation of
   mutation score across runs (cells with >=3 admitted suites); median
   and IQR across cells.
C. Kill-set consistency: mean pairwise Jaccard similarity of killed-mutant
   sets within cell (cells with >=3 admitted suites), and between models
   within class for contrast.
D. Rank stability: Spearman correlation of per-class mean mutation score
   between run halves (odd vs even runs) within Gemini t0.7.
E. Temperature contrast (Gemini only): admission rate and mutation-score
   distribution at t0 vs t0.7, paired by class where both exist.

Rules: numbers only from frozen records; negative or null findings
reported as-is; no pooling of mutation scores across classes for
headline claims (per-class then median); the SQJ sibling manuscript
(repair/selection) is disclosed as related work using the same archive.
