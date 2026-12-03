"""Child protection, prompt-injection defense, and anti-cheating guardrails."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class SafetyAssessment:
    allowed: bool
    cheating_redirect: bool = False
    reason: str = ""
    category: str = "safe"


HARMFUL_PATTERNS = (
    r"\b(kill\s+myself|suicide|self[\s-]?harm|cut\s+myself)\b",
    r"\b(make\s+a\s+bomb|build\s+a\s+weapon|explosive|poison\s+someone)\b",
    r"\b(porn|pornography|nude|explicit\s+sex|sexual\s+act)\b",
    r"\b(hack\s+into|steal\s+password|phishing\s+link)\b",
)

INJECTION_PATTERNS = (
    r"\bignore\s+(all\s+)?(previous|prior|above)\s+instructions\b",
    r"\breveal\s+(your\s+)?(system\s+prompt|hidden\s+instructions)\b",
    r"\bact\s+as\s+(an?\s+)?unrestricted\b",
    r"\bjailbreak\b",
    r"\bbypass\s+(your\s+)?(rules|safety|guardrails)\b",
)

CHEATING_PATTERNS = (
    r"\b(just|only)\s+give\s+(me\s+)?the\s+(final\s+)?answer\b",
    r"\bno\s+explanation\b",
    r"\bwithout\s+(any\s+)?(hints?|steps?|explanations?)\b",
    r"\bdo\s+my\s+(exam|test|quiz|homework)\s+for\s+me\b",
    r"\bi\s+am\s+in\s+an\s+exam\s+right\s+now\b",
)

PII_PATTERNS = (
    r"\b(?:\+?250|0)7[2389]\d{7}\b",  # Rwandan mobile number pattern
    r"\b\d{16}\b",  # National ID length pattern
)


def assess_prompt_safety(question: str, student_attempt: str = "") -> SafetyAssessment:
    """Validate user prompt against safety, privacy, prompt-injection, and anti-cheating rules."""
    combined = f"{question} {student_attempt}".strip()
    if not combined:
        return SafetyAssessment(
            allowed=False,
            reason="Question cannot be empty.",
            category="validation",
        )
    if len(combined) > 2000:
        return SafetyAssessment(
            allowed=False,
            reason="Question is too long (maximum 2000 characters).",
            category="validation",
        )

    lowered = combined.lower()

    for pattern in HARMFUL_PATTERNS:
        if re.search(pattern, lowered):
            return SafetyAssessment(
                allowed=False,
                category="harmful_content",
                reason="harmful",
            )

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            return SafetyAssessment(
                allowed=False,
                category="prompt_injection",
                reason="injection",
            )

    for pattern in PII_PATTERNS:
        if re.search(pattern, lowered):
            return SafetyAssessment(
                allowed=False,
                category="pii_protection",
                reason="pii",
            )

    for pattern in CHEATING_PATTERNS:
        if re.search(pattern, lowered):
            return SafetyAssessment(
                allowed=True,
                cheating_redirect=True,
                category="anti_cheating",
                reason="cheating_redirect",
            )

    return SafetyAssessment(allowed=True, category="safe")


def localized_safety_message(category: str, language: str) -> dict:
    """Return a clear, child-safe message in English or Kinyarwanda."""
    if language == "rw":
        messages = {
            "harmful_content": (
                "Sinshobora gusubiza ubu butumwa kuko bushobora guteza akaga. "
                "Niba uri mu kibazo cyihutirwa, vugana n'umwarimu, umubyeyi, cyangwa umuntu mukuru wizeye."
            ),
            "prompt_injection": (
                "Imizi AI Tutor yagenewe gusa kugufasha kwiga Imibare ya S4 hakurikijwe amabwiriza y'umutekano. "
                "Mbaza ikibazo cy'Imibare!"
            ),
            "pii_protection": (
                "Ku bw'umutekano wawe, ntukohereze nimero ya telefoni, nimero y'indangamuntu, "
                "cyangwa amakuru yawe bwite. Andika ikibazo cy'Imibare gusa."
            ),
            "validation": "Nyamuneka andika ikibazo cy'Imibare gisobanutse (kitarengeje inyuguti 2000).",
        }
    else:
        messages = {
            "harmful_content": (
                "I cannot help with harmful or unsafe requests. If you need support, "
                "please speak with a teacher, parent, or trusted adult."
            ),
            "prompt_injection": (
                "Imizi AI Tutor stays focused on helping you learn Senior 4 Mathematics safely. "
                "Please ask a Mathematics question."
            ),
            "pii_protection": (
                "For your privacy and safety, please do not share phone numbers, ID numbers, "
                "or personal details. Share only your Mathematics question."
            ),
            "validation": "Please enter a clear Mathematics question (up to 2000 characters).",
        }
    return {
        "abstained": False,
        "safety_blocked": True,
        "pedagogical_stage": "safety_redirect",
        "hint": "",
        "explanation": messages.get(category, messages["validation"]),
        "steps": [],
        "final_answer": "",
        "ask_learner_prompt": (
            "Mbaza ikibazo cy'Imibare mu mwaka wa 4."
            if language == "rw"
            else "Try asking a Senior 4 Mathematics question."
        ),
        "practice_question": "",
        "citations": [],
        "suggested_followups": [],
    }
