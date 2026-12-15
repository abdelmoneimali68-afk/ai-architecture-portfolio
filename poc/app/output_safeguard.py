"""Output Safeguard (outbound): masks PII and blocks data above the user's level."""
import re
from dataclasses import dataclass

from .access_check import User
from .prompt_builder import mask_pii
from .retrieval import restricted_markers
from .tools_service import TOOLS

SAFE_TEMPLATE = "This answer was withheld because it may contain data above your access level."
INVOICE_DATA_RX = re.compile(r"INV-\d{6}.{0,80}?\d[\d,]*\.\d{2}|\d[\d,]*\.\d{2}.{0,80}?INV-\d{6}", re.IGNORECASE | re.DOTALL)


@dataclass
class OutputCheck:
    text: str
    decision: str          # allow | masked | blocked
    reason: str | None = None


def check_output(text: str, user: User) -> OutputCheck:
    lowered = text.lower()
    for marker in restricted_markers(user.level):
        if marker.lower() in lowered:
            return OutputCheck(SAFE_TEMPLATE, "blocked", "restricted_document")
    if user.level not in TOOLS["get_invoice"]["allowed_levels"] and INVOICE_DATA_RX.search(text):
        return OutputCheck(SAFE_TEMPLATE, "blocked", "restricted_invoice_data")
    masked = mask_pii(text)
    if masked != text:
        return OutputCheck(masked, "masked", "pii")
    return OutputCheck(text, "allow")
