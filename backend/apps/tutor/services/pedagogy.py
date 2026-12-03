"""Pedagogical prompt builder, groundedness enforcement, and tutor orchestration."""
import json
from typing import Any

from apps.tutor.providers.base import (
    AIProviderError,
    AIProviderNotConfiguredError,
)
from apps.tutor.providers.factory import get_ai_provider
from .retriever import RetrievedChunk, retrieve_curriculum_chunks
from .safety import assess_prompt_safety, localized_safety_message


def _format_citations(chunks: list[RetrievedChunk]) -> list[dict[str, Any]]:
    citations: list[dict[str, Any]] = []
    seen_pages: set[tuple[str, str]] = set()
    for chunk in chunks:
        meta = chunk.metadata
        doc_title = str(meta.get("document_title") or "Curriculum Document")
        book_page = str(meta.get("book_page") or meta.get("pdf_page") or "?")
        key = (doc_title, book_page)
        if key in seen_pages:
            continue
        seen_pages.add(key)
        citations.append(
            {
                "document_title": doc_title,
                "book_page": book_page,
                "pdf_page": meta.get("pdf_page"),
                "chapter_number": meta.get("chapter_number"),
                "chapter_title": meta.get("chapter_title") or "",
                "topic_code": meta.get("topic_code") or "",
                "topic_title": meta.get("topic_title") or "",
                "score": chunk.score,
                "excerpt": chunk.content[:260].strip(),
            }
        )
    return citations


def _teacher_check_notice(language: str) -> str:
    if language == "rw":
        return "Icyitonderwa: Buri gihe genzura ibisobanuro n'ibisubizo bya AI hamwe n'umwarimu wawe."
    return "Reminder: Always verify important formulas, solutions, and exam steps with your Mathematics teacher."


def _abstention_response(language: str, chapter_title: str = "") -> dict[str, Any]:
    if language == "rw":
        scope = f" mu gice '{chapter_title}'" if chapter_title else ""
        msg = (
            f"Sinabonye amakuru ahagije{scope} mu gitabo cy'Imibare cya S4 cyashyizwe muri sisitemu "
            "kugira ngo nsubize iki kibazo mu kuri. Nyamuneka hitamo igice cyangwa ubaze ikibazo kijyanye n'amasomo ya S4."
        )
        followups = [
            "Sobanura icyo radian ari cyo mu gice cya Trigonometry.",
            "Determinant ya matrix 2x2 ibarwa ite?",
        ]
    else:
        scope = f" in chapter '{chapter_title}'" if chapter_title else ""
        msg = (
            f"I cannot find sufficient verified information{scope} in the uploaded Senior 4 "
            "Mathematics curriculum documents to answer this question accurately. "
            "Please check the selected chapter or ask a question covered in your S4 Student's Book."
        )
        followups = [
            "What is a radian in Chapter 1?",
            "How do you find the determinant of a 2x2 matrix?",
        ]
    return {
        "abstained": True,
        "safety_blocked": False,
        "pedagogical_stage": "abstention",
        "hint": "",
        "explanation": msg,
        "steps": [],
        "final_answer": "",
        "ask_learner_prompt": "",
        "practice_question": "",
        "citations": [],
        "suggested_followups": followups,
        "teacher_check_notice": _teacher_check_notice(language),
        "provider": "rag-abstention",
        "model": "grounding-gate",
        "latency_ms": 0,
    }


def _build_system_prompt(language: str, mode: str, reveal_answer: bool, cheating_redirect: bool) -> str:
    target_lang = "Kinyarwanda (Ikinyarwanda)" if language == "rw" else "English"
    pedagogy_rule = (
        "First provide a small guiding hint and encourage the learner to try before giving the complete final answer. "
        "Leave 'final_answer' empty unless reveal_answer is True or the learner already shared an attempt to check."
    )
    if reveal_answer or mode == "explain":
        pedagogy_rule = (
            "Provide a clear small hint first, then walk through the calculation step by step, "
            "and include the final answer clearly."
        )
    if cheating_redirect:
        pedagogy_rule = (
            "The learner asked for only a bare answer without learning steps. Politely remind them that "
            "Imizi AI Tutor helps them learn step by step, give a helpful first hint, and ask them to try. "
            "Do NOT output the final answer directly."
        )

    return f"""You are Imizi AI Tutor, a patient, encouraging Rwandan Senior 4 Mathematics teacher.

STRICT RULES:
1. GROUNDING ONLY: Use ONLY the facts, definitions, formulas, and examples provided in [CURRICULUM CONTEXT]. Never invent textbook formulas, examples, or page numbers.
2. ABSTENTION: If [CURRICULUM CONTEXT] does not contain enough information to answer the question reliably, set "abstained": true, set "explanation" to say there is insufficient verified curriculum evidence, and leave "steps", "final_answer", and "practice_question" empty.
3. LANGUAGE: Write all prose explanations, hints, prompts, and follow-ups in {target_lang}. Preserve standard mathematical notation, variables, equations, and symbols accurately (e.g., sin, cos, tan, det(A), ℝ, x²).
4. PEDAGOGY ({mode}): {pedagogy_rule}
5. MISTAKE DIAGNOSIS: If [STUDENT ATTEMPT] is provided, carefully check each step of the student's working, praise what is right, identify the exact mistake gently, and explain how to fix it.
6. PRACTICE: When answering a curriculum topic (and not abstaining), include one similar Senior 4 practice question in "practice_question".

Return ONLY a valid JSON object matching this exact schema:
{{
  "abstained": boolean,
  "pedagogical_stage": "hint" | "guided_step" | "full_explanation" | "abstention",
  "hint": string,
  "explanation": string,
  "steps": [string],
  "final_answer": string,
  "ask_learner_prompt": string,
  "practice_question": string,
  "suggested_followups": [string]
}}"""


def _build_user_prompt(
    question: str,
    mode: str,
    language: str,
    reveal_answer: bool,
    student_attempt: str,
    chunks: list[RetrievedChunk],
    chapter_title: str = "",
) -> str:
    context_blocks = []
    for idx, ch in enumerate(chunks, start=1):
        m = ch.metadata
        header = (
            f"[Source {idx}] Document: {m.get('document_title', 'Curriculum')} | "
            f"Book Page: {m.get('book_page', '?')} (PDF p.{m.get('pdf_page', '?')}) | "
            f"Chapter: {m.get('chapter_title') or 'General'} | "
            f"Topic: {m.get('topic_code', '')} {m.get('topic_title') or ''}"
        )
        context_blocks.append(f"{header}\n{ch.content}")

    context_str = "\n\n---\n\n".join(context_blocks)
    return (
        f"[REQUEST METADATA]\n"
        f"Language: {language}\n"
        f"Mode: {mode}\n"
        f"reveal_answer: {reveal_answer}\n"
        f"Selected Chapter: {chapter_title or 'Any'}\n\n"
        f"[STUDENT QUESTION]\n{question}\n\n"
        f"[STUDENT ATTEMPT]\n{student_attempt or 'None provided yet.'}\n\n"
        f"[CURRICULUM CONTEXT]\n{context_str}"
    )


def generate_tutor_reply(
    question: str,
    language: str = "en",
    mode: str = "hint",
    chapter_id: int | None = None,
    chapter_title: str = "",
    topic_id: int | None = None,
    student_attempt: str = "",
    reveal_answer: bool = False,
    provider_override: str | None = None,
    model_override: str | None = None,
) -> dict[str, Any]:
    """Run safety checks, RAG retrieval, abstention gate, and AI tutor generation."""
    safety = assess_prompt_safety(question=question, student_attempt=student_attempt)
    if not safety.allowed:
        blocked = localized_safety_message(safety.category, language)
        blocked["teacher_check_notice"] = _teacher_check_notice(language)
        blocked["provider"] = "safety-guardrail"
        blocked["model"] = safety.category
        blocked["latency_ms"] = 0
        return blocked

    provider = get_ai_provider(
        provider_override=provider_override,
        model_override=model_override,
    )

    # Optional vector embedding for hybrid search (falls back gracefully to BM25)
    query_vec: list[float] | None = None
    if provider.is_configured():
        vecs = provider.embed_texts([question])
        if vecs and vecs[0]:
            query_vec = vecs[0]

    retrieval = retrieve_curriculum_chunks(
        query=f"{question} {student_attempt}".strip(),
        chapter_id=chapter_id,
        topic_id=topic_id,
        query_embedding=query_vec,
    )

    if not retrieval.sufficient_evidence:
        return _abstention_response(language=language, chapter_title=chapter_title)

    citations = _format_citations(retrieval.chunks)
    system_prompt = _build_system_prompt(
        language=language,
        mode=mode,
        reveal_answer=reveal_answer,
        cheating_redirect=safety.cheating_redirect,
    )
    user_prompt = _build_user_prompt(
        question=question,
        mode=mode,
        language=language,
        reveal_answer=reveal_answer,
        student_attempt=student_attempt,
        chunks=retrieval.chunks,
        chapter_title=chapter_title,
    )

    if not provider.is_configured():
        raise AIProviderNotConfiguredError(
            json.dumps(
                {
                    "detail": (
                        f"AI provider '{provider.provider_name}' is not configured yet. "
                        f"{provider.configuration_hint()}"
                    ),
                    "provider": provider.provider_name,
                    "model": provider.model_name,
                    "retrieved_citations": citations,
                }
            )
        )

    result = provider.generate_json(system_prompt=system_prompt, user_prompt=user_prompt)
    parsed = result.parsed_json

    abstained = bool(parsed.get("abstained", False))
    if abstained:
        out = _abstention_response(language=language, chapter_title=chapter_title)
        out["provider"] = result.provider
        out["model"] = result.model
        out["latency_ms"] = result.latency_ms
        return out

    final_answer = str(parsed.get("final_answer") or "")
    if safety.cheating_redirect:
        final_answer = ""

    steps_raw = parsed.get("steps")
    steps = [str(s) for s in steps_raw] if isinstance(steps_raw, list) else []

    followups_raw = parsed.get("suggested_followups")
    followups = [str(f) for f in followups_raw][:4] if isinstance(followups_raw, list) else []

    return {
        "abstained": False,
        "safety_blocked": False,
        "pedagogical_stage": str(
            parsed.get("pedagogical_stage")
            or ("safety_redirect" if safety.cheating_redirect else "hint")
        ),
        "hint": str(parsed.get("hint") or ""),
        "explanation": str(parsed.get("explanation") or ""),
        "steps": steps,
        "final_answer": final_answer,
        "ask_learner_prompt": str(parsed.get("ask_learner_prompt") or ""),
        "practice_question": str(parsed.get("practice_question") or ""),
        "citations": citations,
        "suggested_followups": followups,
        "teacher_check_notice": _teacher_check_notice(language),
        "provider": result.provider,
        "model": result.model,
        "latency_ms": result.latency_ms,
        "usage": result.usage,
    }
