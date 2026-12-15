"""Fail fast with a clear message when run outside the PoC virtual environment."""
import importlib.util
import sys

REQUIRED = ["fastapi", "rank_bm25", "groq", "dotenv", "yaml"]


def require_deps() -> None:
    missing = [m for m in REQUIRED if importlib.util.find_spec(m) is None]
    if missing:
        sys.exit(
            f"Missing packages: {', '.join(missing)}\n"
            f"You are using {sys.executable}\n"
            "Run from the poc/ folder with the virtual environment:\n"
            "  source .venv/bin/activate        (or call .venv/bin/python directly)\n"
            "  pip install -r requirements.txt  (first time only)"
        )
