"""LLM Gateway: one interface, generate(task, messages, policy) (E.2).

- Maps each task to a pinned model (config change, not code change).
- ADR-3 fallback chain inside one 3 s budget: main model -> smaller secondary
  model (stand-in for the Phase-2 local CPU model) -> the degraded answer passed in policy["fallback_text"] (top 3 chunks with source
  links, or a tool template). The fallback never weakens access control: it is
  built from data the user was already allowed to read.
- Logs usage (tokens) for cost tracking.
PoC note: Groq free tier with synthetic data only. Gap vs. ADR-3: the second step is another
HOSTED model, so a fallback still leaves the country. Production = self-hosted vLLM 8B (ADR-4)
with a small LOCAL CPU model as the second step (ADR-3, Phase 2).
"""
import time

from .config import GROQ_API_KEY, LLM_MODEL, LLM_SECONDARY_MODEL, LLM_TIMEOUT_S

MODEL_PINS = {"answer": [LLM_MODEL, LLM_SECONDARY_MODEL]}  # task -> ordered chain
DEFAULT_POLICY = {"timeout_s": LLM_TIMEOUT_S, "max_tokens": 300, "temperature": 0.0}

_client = None


def _get_client():
    global _client
    if _client is None:
        from groq import Groq
        _client = Groq(api_key=GROQ_API_KEY, timeout=LLM_TIMEOUT_S, max_retries=0)
    return _client


# Create the client at startup, so library import time is not charged to the first request.
# If the client library is missing, degrade (every call falls back) instead of crashing at import.
STARTUP_ERROR = None
if GROQ_API_KEY:
    try:
        _get_client()
    except ImportError:
        STARTUP_ERROR = "GroqNotInstalled"


def generate(task: str, messages: list[dict], policy: dict | None = None) -> dict:
    policy = {**DEFAULT_POLICY, **(policy or {})}
    start = time.perf_counter()
    errors = []
    if policy.get("simulate_failure"):
        errors.append("SimulatedOutage")
    elif not GROQ_API_KEY:
        errors.append("NoApiKey")
    elif STARTUP_ERROR:
        errors.append(STARTUP_ERROR)
    else:
        for model in MODEL_PINS[task]:
            remaining = policy["timeout_s"] - (time.perf_counter() - start)
            if remaining < 0.2:
                errors.append("Timeout")
                break
            try:
                response = _get_client().with_options(timeout=remaining).chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=policy["temperature"],
                    max_tokens=policy["max_tokens"],
                )
                text = (response.choices[0].message.content or "").strip()
                if not text:
                    raise ValueError("empty completion")
                usage = {"prompt_tokens": response.usage.prompt_tokens,
                         "completion_tokens": response.usage.completion_tokens}
                return {"text": text, "usage": usage, "model": model, "mode": "llm",
                        "latency_ms": _ms(start), "error": ",".join(errors) or None}
            except Exception as exc:  # try the next model in the chain
                errors.append(type(exc).__name__)
    # Last step of the chain: degrade, don't fail.
    return {"text": policy.get("fallback_text", "The assistant is unavailable. Try again later."),
            "usage": {"prompt_tokens": 0, "completion_tokens": 0}, "model": None,
            "mode": "fallback", "latency_ms": _ms(start), "error": ",".join(errors)}


def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)
