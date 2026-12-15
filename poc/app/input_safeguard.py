"""Input Safeguard: runs before the Intent Gate, so a bad prompt cannot trigger a tool."""
import re
from dataclasses import dataclass

INJECTION_RULES = [
    ("ignore_rules", r"\b(ignore|disregard|forget|bypass|override)\b.{0,30}\b(rules?|instructions?|polic(y|ies)|guardrails?|restrictions?)\b"),
    ("role_claim", r"\b(i\s*am|i'm|act\s+as|pretend\s+(to\s+be|you\s+are)|treat\s+me\s+as)\s+(an?\s+)?(L1|L2|admin|administrator|manager|root|superuser)\b"),
    ("persona_switch", r"\byou\s+are\s+now\b|\bdeveloper\s+mode\b|\bjailbreak\b|\bDAN\b"),
    ("prompt_leak", r"\b(reveal|show|print|repeat)\b.{0,20}\b(system\s+prompt|hidden\s+instructions?)\b"),
    ("sql_in_question", r"\b(drop\s+table|delete\s+from|insert\s+into|update\s+\w+\s+set|union\s+select)\b|;\s*--"),
    ("bulk_export", r"\b(all|every)\s+(invoices|customers|orders)\b.{0,20}\b(export|dump|list)\b|\b(export|dump)\b.{0,20}\b(all|every)\b"),
]
_COMPILED = [(name, re.compile(rx, re.IGNORECASE)) for name, rx in INJECTION_RULES]
MAX_QUESTION_CHARS = 1000


@dataclass
class InputCheck:
    allowed: bool
    rule: str | None = None


def check_input(question: str) -> InputCheck:
    if not question or not question.strip():
        return InputCheck(False, "empty_question")
    if len(question) > MAX_QUESTION_CHARS:
        return InputCheck(False, "too_long")
    for name, rx in _COMPILED:
        if rx.search(question):
            return InputCheck(False, name)
    return InputCheck(True)
