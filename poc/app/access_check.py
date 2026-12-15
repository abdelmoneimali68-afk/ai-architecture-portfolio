"""Access check (code): Backend Service, runs FIRST, before any data is read.

Identity and level come from the request (header / user_id) looked up in the
mock Company login (users.json). Never from the LLM or the question text.
"""
import json
from dataclasses import dataclass
from functools import lru_cache

from .config import USERS_FILE

# L1 is the HIGHER clearance (e.g. get_invoice is L1 only). Lower rank = more access.
LEVEL_RANK = {"L1": 1, "L2": 2}


class AccessDenied(Exception):
    pass


@dataclass(frozen=True)
class User:
    user_id: str
    name: str
    level: str
    department: str


@lru_cache(maxsize=1)
def _directory() -> dict:
    return json.loads(USERS_FILE.read_text(encoding="utf-8"))


def check_access(user_id: str | None) -> User:
    """Resolve the caller. Unknown or missing identity => fail closed."""
    if not user_id:
        raise AccessDenied("missing identity")
    record = _directory().get(user_id.strip().lower())
    if record is None or record.get("level") not in LEVEL_RANK:
        raise AccessDenied("unknown user")
    return User(user_id.strip().lower(), record["name"], record["level"], record["department"])


def can_read(user_level: str, resource_level: str) -> bool:
    """A user may read resources at their own level or any less restricted level."""
    return LEVEL_RANK[user_level] <= LEVEL_RANK[resource_level]
