"""Paths and settings shared by the components. Secrets come only from .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

POC_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = POC_DIR / "data"
load_dotenv(POC_DIR / ".env")

USERS_FILE = DATA_DIR / "users.json"
POLICIES_DIR = DATA_DIR / "policies"
OPS_DB = DATA_DIR / "ops.db"            # Order/Invoice/CRM DB (synthetic, read-only for us)
AUDIT_DB = DATA_DIR / "audit.db"        # Audit Log store (PostgreSQL in the design)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "qwen/qwen3.8-27b")  # pinned open-weight model (ADR-4 stand-in)
LLM_SECONDARY_MODEL = os.getenv("LLM_SECONDARY_MODEL", "allam-2-7b")  # ADR-3 step 2; PoC: hosted, production: local CPU ~3B
LLM_TIMEOUT_S = 3.0
