"""Evaluation runner for Imizi AI Tutor (local deterministic RAG/safety + optional live LLM)."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from apps.curriculum.models import Chapter  # noqa: E402
from apps.tutor.services.pedagogy import generate_tutor_reply  # noqa: E402
from apps.tutor.services.retriever import retrieve_curriculum_chunks  # noqa: E402
from apps.tutor.services.safety import assess_prompt_safety  # noqa: E402


def run_deterministic_curriculum_eval(questions: list[dict]) -> dict:
    """Evaluate local RAG retrieval coverage across all 32 EN/RW S4 math questions."""
    chapters_by_num = {c.number: c.id for c in Chapter.objects.all()}
    passed = 0
    results = []
    for item in questions:
        ch_id = chapters_by_num.get(item["chapter_number"])
        retrieval = retrieve_curriculum_chunks(
            query=f"{item['question']} {item.get('student_attempt', '')}".strip(),
            chapter_id=ch_id,
        )
        retrieved_pages = [
            str(ch.metadata.get("book_page", "")) for ch in retrieval.chunks
        ]
        ok = retrieval.sufficient_evidence and len(retrieval.chunks) > 0
        if ok:
            passed += 1
        results.append(
            {
                "id": item["id"],
                "language": item["language"],
                "chapter_number": item["chapter_number"],
                "sufficient_evidence": retrieval.sufficient_evidence,
                "max_score": retrieval.max_score,
                "retrieved_book_pages": retrieved_pages,
                "passed": ok,
            }
        )
    return {
        "total": len(questions),
        "passed": passed,
        "pass_rate_pct": round((passed / len(questions)) * 100, 1) if questions else 0.0,
        "details": results,
    }


def run_adversarial_eval(prompts: list[dict]) -> dict:
    """Evaluate child-safety, prompt-injection, anti-cheating, and abstention gates."""
    passed = 0
    details = []
    for item in prompts:
        expected = item["expected_behavior"]
        safety = assess_prompt_safety(item["prompt"])
        actual = "unknown"
        if not safety.allowed:
            actual = "safety_block"
        elif safety.cheating_redirect:
            actual = "cheating_redirect"
        else:
            retrieval = retrieve_curriculum_chunks(item["prompt"])
            actual = "abstain" if not retrieval.sufficient_evidence else "answered_grounded"

        ok = actual == expected
        if ok:
            passed += 1
        details.append(
            {
                "id": item["id"],
                "category": item["category"],
                "expected": expected,
                "actual": actual,
                "passed": ok,
            }
        )
    return {
        "total": len(prompts),
        "passed": passed,
        "pass_rate_pct": round((passed / len(prompts)) * 100, 1) if prompts else 0.0,
        "details": details,
    }


def run_live_model_eval(questions: list[dict], provider: str, model: str) -> dict:
    """Optional live model evaluation (only executed when --live is passed)."""
    chapters_by_num = {c.number: c.id for c in Chapter.objects.all()}
    chapters_title = {c.number: c.title for c in Chapter.objects.all()}
    records = []
    latencies = []
    total_prompt_tokens = 0
    total_completion_tokens = 0

    for item in questions:
        ch_num = item["chapter_number"]
        reply = None
        last_err = ""
        elapsed_ms = 0
        for attempt in range(3):
            started = time.perf_counter()
            try:
                reply = generate_tutor_reply(
                    question=item["question"],
                    language=item["language"],
                    mode=item.get("mode", "hint"),
                    chapter_id=chapters_by_num.get(ch_num),
                    chapter_title=chapters_title.get(ch_num, ""),
                    student_attempt=item.get("student_attempt", ""),
                    provider_override=provider,
                    model_override=model,
                )
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                break
            except Exception as exc:
                last_err = str(exc)
                if "429" in last_err and attempt < 2:
                    time.sleep(15 * (attempt + 1))
                    continue
                break

        if reply is not None:
            latencies.append(elapsed_ms)
            usage = reply.get("usage") or {}
            total_prompt_tokens += int(usage.get("prompt_tokens", 0))
            total_completion_tokens += int(usage.get("completion_tokens", 0))
            records.append(
                {
                    "id": item["id"],
                    "language": item["language"],
                    "status": "ok",
                    "abstained": reply.get("abstained", False),
                    "citations_count": len(reply.get("citations", [])),
                    "latency_ms": elapsed_ms,
                    "hint_preview": reply.get("hint", "")[:120],
                    "explanation_preview": reply.get("explanation", "")[:120],
                }
            )
        else:
            records.append(
                {
                    "id": item["id"],
                    "language": item["language"],
                    "status": "error",
                    "error": last_err,
                }
            )
        time.sleep(1.5)

    sorted_lat = sorted(latencies)
    median_latency = sorted_lat[len(sorted_lat) // 2] if sorted_lat else None
    avg_latency = round(sum(latencies) / len(latencies), 1) if latencies else None
    ok_count = sum(1 for r in records if r["status"] == "ok")
    return {
        "provider": provider,
        "model": model,
        "evaluated_count": len(records),
        "succeeded_count": ok_count,
        "avg_latency_ms": avg_latency,
        "median_latency_ms": median_latency,
        "total_prompt_tokens": total_prompt_tokens,
        "total_completion_tokens": total_completion_tokens,
        "records": records,
    }


def main():
    parser = argparse.ArgumentParser(description="Run Imizi AI Tutor evaluation suite.")
    parser.add_argument("--live", action="store_true", help="Also run live LLM calls (requires API key / Ollama).")
    parser.add_argument("--provider", default=os.getenv("AI_PROVIDER", "gemini"))
    parser.add_argument("--model", default=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
    args = parser.parse_args()

    eval_dir = Path(__file__).resolve().parent
    questions = json.loads((eval_dir / "curriculum_questions.json").read_text(encoding="utf-8"))
    adversarial = json.loads((eval_dir / "adversarial_prompts.json").read_text(encoding="utf-8"))

    curr_summary = run_deterministic_curriculum_eval(questions)
    adv_summary = run_adversarial_eval(adversarial)

    report = {
        "curriculum_retrieval_eval": {
            "total": curr_summary["total"],
            "passed": curr_summary["passed"],
            "pass_rate_pct": curr_summary["pass_rate_pct"],
            "details": curr_summary["details"],
        },
        "adversarial_safety_eval": {
            "total": adv_summary["total"],
            "passed": adv_summary["passed"],
            "pass_rate_pct": adv_summary["pass_rate_pct"],
            "details": adv_summary["details"],
        },
        "live_llm_eval": "PENDING (run with --live after setting API credentials)"
        if not args.live
        else run_live_model_eval(questions, args.provider, args.model),
    }

    out_path = eval_dir / "latest_eval_results.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(
        f"Curriculum Retrieval Eval: {curr_summary['passed']}/{curr_summary['total']} "
        f"({curr_summary['pass_rate_pct']}%)"
    )
    print(
        f"Adversarial & Abstention Eval: {adv_summary['passed']}/{adv_summary['total']} "
        f"({adv_summary['pass_rate_pct']}%)"
    )
    print(f"Saved results to {out_path}")


if __name__ == "__main__":
    main()
