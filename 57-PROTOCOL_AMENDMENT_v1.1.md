# Protocol amendment v1.1 (2026-12-06, 23:30 PST)

Amends RESEARCH_PROTOCOL.md v1 (commit 399b756cad65aacffa7c5aed170e7e11d04eff2b, 2026-12-06 09:11 PST). v1 is not edited.

Changed: Arm D only. No Arm D data existed when this change was made, so it was not made after seeing Arm D results.

Arm D was originally planned as a locally hosted open-weight model (Qwen3-8B via Ollama on the author's laptop). Because local execution was not available within the time and zero-budget constraints, Arm D was changed before any Arm D data was collected to the open-weight Qwen3.8-27B model served through the Groq free-tier API (model id qwen/qwen3.8-27b), with the same prompts, 12-class subset, 10 runs per class, temperature 0.7 and evaluation pipeline as Arm C. Results for Arm D are therefore not comparable to a local 8B model, and are compared only against the other API-served arms. The service identifier, date, and response model field are logged for every call.

Unchanged: arms A, B, C, classes, prompt, analysis plan, repair-by-deletion rule.

## Operational note 2026-12-07 10:35 PST (evaluation harness, not a research-design change)
One generated suite (gemini t0.7 WordUtils run03) kept the PIT coverage phase running for more than 25 minutes (per-call cap was 900 s, with up to 3 repair rounds). The per-call PIT cap in eval.py was lowered from 900 s to 100 s (later change, 10:57); a suite that exceeds it is recorded immediately as status pit_timeout (no repair rounds) (not silently dropped) and counted as invalid. All files evaluated before this change finished in under 65 s each, so none of them is affected.
