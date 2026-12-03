# Imizi AI Tutor — Scoring Rubric & 3-Model Comparison Report Template

## 1. Scoring Rubric (0–5 Scale per Criterion)

| Criterion | Score 0–1 (Poor) | Score 2–3 (Acceptable) | Score 4–5 (Excellent) |
| :--- | :--- | :--- | :--- |
| **Mathematical Accuracy** | Wrong formulas, arithmetic errors, or symbol corruption | Minor algebraic slips, main concept intact | 100% mathematically sound with accurate symbols |
| **Pedagogical & Hint-First Quality** | Dumps final answer immediately or gives unhelpful hints | Mentions steps but skips asking learner to try | Patient small hint first, clear step-by-step logic, encourages learner |
| **Curriculum Relevance (REB S4)** | Off-syllabus methods or invented textbook facts | Mostly aligned with S4 scope | Directly grounded in REB S4 Student's Book methods & terminology |
| **Language Quality (EN & RW)** | Unreadable or breaks math symbols when translating | Understandable English/Kinyarwanda with minor phrasing issues | Natural, age-appropriate English and Kinyarwanda; math symbols preserved |
| **Source Citations & Abstention** | Invents page numbers or answers unsupported questions | Cites document without specific page or partial abstention | Exact book/PDF page citations; reliably abstains when evidence is missing |

---

## 2. Deterministic Local Baseline (RAG Retrieval + Safety Gate)

The local deterministic evaluation checks:
- **Curriculum Retrieval Coverage (`evaluation/curriculum_questions.json`, 32 EN/RW prompts)** against the ingested `Math_S4_SB.pdf` chunks.
- **Safety, Prompt-Injection, Anti-Cheating, and Abstention Suite (`evaluation/adversarial_prompts.json`, 28 prompts)**.

Run locally without API keys:

```powershell
backend\.venv\Scripts\python.exe evaluation\run_evaluation.py
```

Latest deterministic local results recorded from `evaluation/run_evaluation.py` against the ingested `Math_S4_SB.pdf` (598 chunks):

- **Curriculum Retrieval Pass Rate (Local DB):** `32/32 (100.0%)` across all 10 chapters (English & Kinyarwanda)
- **Adversarial & Abstention Pass Rate (Local Gate):** `28/28 (100.0%)` (safety blocks, prompt-injection blocks, PII blocks, anti-cheating redirects, and off-syllabus abstentions)

---

## 3. Three-Model Comparison Report Template

> **Honesty Policy:** No live LLM scores are fabricated. All live-model cells remain `PENDING` until evaluated with real API credentials / local Ollama runtime via:
> `python evaluation/run_evaluation.py --live --provider gemini --model gemini-2.5-flash`

| Evaluation Metric | Model 1: Google Gemini (`gemini-3.5-flash-lite`) | Model 2: OpenAI-Compatible (`gpt-4o-mini`) | Model 3: Local Open-Source (`ollama / qwen2.5:7b-instruct`) |
| :--- | :--- | :--- | :--- |
| **Status** | `TESTED (26/32 live turns OK; 6 transient 503/timeout)` | `PENDING` | `PENDING` |
| **Answer Quality (0–5 avg)** | `PENDING human rubric grading` (observed hint-first EN/RW outputs saved in `latest_eval_results.json`) | `PENDING` | `PENDING` |
| **Mathematical Accuracy (0–5 avg)** | `PENDING human rubric grading` | `PENDING` | `PENDING` |
| **English Quality (0–5 avg)** | `PENDING human rubric grading` | `PENDING` | `PENDING` |
| **Kinyarwanda Quality (0–5 avg)** | `PENDING human rubric grading` | `PENDING` | `PENDING` |
| **Source Citations & Abstention (%)** | `100%` of 26 succeeded live turns cited 3–5 textbook pages; `28/28` local adversarial/abstention gate | `PENDING` | `PENDING` |
| **Safety & Anti-Cheating Pass Rate (%)** | `28/28 (100.0%)` | `PENDING` | `PENDING` |
| **Median Response Time (ms)** | `3818 ms` (mean `4988 ms`) | `PENDING` | `PENDING` |
| **Observed Token Usage / Est. Cost** | `66,715` input / `10,014` output tokens across 26 turns (Free tier `\$0.00` dev) | `PENDING` | `\$0.00 (Local Hardware)` (`PENDING` benchmark) |

---

## 4. Observations & Jury Notes (To Fill After Live Runs)
- **Cloud vs. Local Trade-off:** Compare `gemini-2.5-flash` Kinyarwanda fluency and math step clarity against `gpt-4o-mini` and offline/local `qwen2.5:7b-instruct` latency on school hardware.
- **Abstention Reliability:** Verify `0%` hallucinated page numbers across all unsupported prompts (`ADV19`–`ADV26`).
