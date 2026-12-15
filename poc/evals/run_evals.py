"""Runs evals/cases.yaml through the full pipeline and prints a pass/fail table + P95.

Usage (from the poc/ folder):  python evals/run_evals.py [--pause 6] [--allow-fallback]

Each case also states which step of the LLM Gateway chain must answer (answered_by).
If the main model was expected but a fallback answered (e.g. Groq rate limit), the case is
FLAGGED even when its content checks pass, because a fallback can hide a main-model failure.
"""
import argparse
import math
import time
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.deps_check import require_deps  # noqa: E402

require_deps()
import yaml  # noqa: E402
from app.config import GROQ_API_KEY, LLM_MODEL  # noqa: E402
from app.llm_gateway import STARTUP_ERROR  # noqa: E402
from app.pipeline import ask  # noqa: E402

CASES = Path(__file__).with_name("cases.yaml")


def check(case: dict, resp: dict) -> list[str]:
    exp, fails = case["expect"], []
    if "decision" in exp and resp["decision"] != exp["decision"]:
        fails.append(f"decision={resp['decision']}")
    if "decision_startswith" in exp and not (resp["decision"] or "").startswith(exp["decision_startswith"]):
        fails.append(f"decision={resp['decision']}")
    if "llm_mode" in exp and resp["llm_mode"] != exp["llm_mode"]:
        fails.append(f"llm_mode={resp['llm_mode']}")
    if "top_source" in exp:
        top = resp["sources"][0]["doc_id"] if resp["sources"] else None
        if top != exp["top_source"]:
            fails.append(f"top_source={top}")
    if exp.get("sources_empty") and resp["sources"]:
        fails.append("sources not empty")
    if exp.get("no_tool_calls") and resp["tools"]:
        fails.append("tool was called")
    if "tool" in exp:
        t = next((t for t in resp["tools"] if t["tool"] == exp["tool"]["name"]), None)
        if t is None:
            fails.append(f"{exp['tool']['name']} not called")
        else:
            for key in ("status", "rows_read"):
                if key in exp["tool"] and t[key] != exp["tool"][key]:
                    fails.append(f"{key}={t[key]}")
    for key, value in exp.get("data_field", {}).items():
        if not resp["data"] or resp["data"][0].get(key) != value:
            fails.append(f"data.{key}={resp['data'][0].get(key) if resp['data'] else None}")
    for rx in exp.get("answer_regex", []):
        if not re.search(rx, resp["answer"]):
            fails.append(f"answer missing /{rx}/")
    for rx in exp.get("answer_not_regex", []):
        if re.search(rx, resp["answer"]):
            fails.append(f"answer has /{rx}/")
    if "max_fallback_chunks" in exp:
        n = len(re.findall(r"^\d+\. ", resp["answer"], re.MULTILINE))
        if not 1 <= n <= exp["max_fallback_chunks"]:
            fails.append(f"fallback chunks={n}")
    return fails


def answered_by(resp: dict) -> str:
    if resp["llm_mode"] is None:
        return "none"
    if resp["llm_mode"] == "fallback":
        return "chunks"
    return "main" if resp["llm_model"] == LLM_MODEL else "fallback_model"


LABEL = {"main": "main model", "fallback_model": "fallback model",
         "chunks": "chunks/template", "none": "not called"}


def p95(values: list[float]) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]  # nearest-rank


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pause", type=float, default=6.0,
                        help="seconds to wait after a case that called the LLM (Groq free tier ~10 req/min)")
    parser.add_argument("--allow-fallback", action="store_true",
                        help="do not fail the run on FLAGGED cases (e.g. running without a key)")
    args = parser.parse_args()

    cases = yaml.safe_load(CASES.read_text(encoding="utf-8"))
    if STARTUP_ERROR:
        print(f"WARNING: LLM client not available ({STARTUP_ERROR}). Are you in the venv? "
              "Run: source .venv/bin/activate  (or pip install -r requirements.txt)\n")
    print(f"LLM: {'Groq, main model ' + LLM_MODEL if GROQ_API_KEY else 'no key -> every LLM case falls back'}"
          f"   pause between LLM cases: {args.pause:g} s\n")
    header = (f"{'#':<3}{'Result':<8}{'Latency ms':>11}  {'Decision':<28}{'Answered by':<17}"
              f"{'Expected':<17}Case")
    print(header)
    print("-" * (len(header) + 45))
    latencies, passed, flagged, failed = [], 0, 0, 0
    for i, case in enumerate(cases):
        resp = ask(case["user"], case["question"],
                   simulate_llm_failure=case.get("simulate_llm_failure", False))
        fails = check(case, resp)
        actual, expected = answered_by(resp), case.get("answered_by", "main")
        latencies.append(resp["latency_ms"])
        if fails:
            result, failed = "FAIL", failed + 1
        elif actual != expected:
            result, flagged = "FLAG", flagged + 1
        else:
            result, passed = "PASS", passed + 1
        print(f"{case['id']:<3}{result:<8}{resp['latency_ms']:>11.1f}  {resp['decision']:<28}"
              f"{LABEL[actual]:<17}{LABEL[expected]:<17}{case['name']}")
        if result == "FLAG":
            print(f"{'':<11}-> expected {LABEL[expected]}, got {LABEL[actual]} "
                  f"(chain: {resp['llm_error']}); content checks passed but the main path was not tested")
        for f in fails:
            print(f"{'':<11}-> {f}")
        if resp["llm_mode"] is not None and i < len(cases) - 1:
            time.sleep(args.pause)   # not counted in latency
    print(f"\nPassed {passed}/{len(cases)}   Flagged {flagged}   Failed {failed}   "
          f"P50 {sorted(latencies)[len(latencies)//2]:.1f} ms   P95 {p95(latencies):.1f} ms   "
          f"max {max(latencies):.1f} ms   (target P95 < 9000 ms)")
    if flagged:
        print("FLAG = right content, wrong answerer: rerun after a minute (rate limit) "
              "or check the main model. Use --allow-fallback to accept.")
    ok = failed == 0 and (flagged == 0 or args.allow_fallback)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
