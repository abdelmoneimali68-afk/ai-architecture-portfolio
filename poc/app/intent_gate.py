"""Query Parsing & Intent Gate: rules first.

Invoice/order/customer number pattern => live data (Tools Service).
Otherwise => documents (Retrieval). Unclear intent => documents (C.3).
"""
import re
from dataclasses import dataclass, field

ID_PATTERNS = {
    "get_invoice": re.compile(r"\bINV-\d{6}\b", re.IGNORECASE),
    "get_order": re.compile(r"\bORD-\d{6}\b", re.IGNORECASE),
    "get_customer": re.compile(r"\bCUST-\d{6}\b", re.IGNORECASE),
}
ARG_NAME = {"get_invoice": "invoice_id", "get_order": "order_id", "get_customer": "customer_id"}
POLICY_HINT = re.compile(r"\b(policy|policies|allowed|rule|eligible|refund window)\b", re.IGNORECASE)
MAX_TOOL_CALLS = 3


@dataclass
class Intent:
    path: str                       # "documents" | "live_data" | "both"
    tool_calls: list[dict] = field(default_factory=list)


def classify(question: str) -> Intent:
    calls = []
    for tool, rx in ID_PATTERNS.items():
        for match in rx.findall(question):
            calls.append({"tool": tool, "args": {ARG_NAME[tool]: match.upper()}})
    calls = calls[:MAX_TOOL_CALLS]
    if not calls:
        return Intent("documents")
    if POLICY_HINT.search(question):
        return Intent("both", calls)
    return Intent("live_data", calls)
