"""Demo CLI. Examples:
  python cli.py --user sara "How many days do customers have to request a refund?"
  python cli.py --user omar "What is the amount of invoice INV-000123?"
  python cli.py --user sara --simulate-llm-failure "How many days of annual leave do I get?"
  python cli.py --audit
"""
import argparse
import json

from app.deps_check import require_deps

require_deps()
from app import audit_log  # noqa: E402
from app.pipeline import ask  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Internal Operations Assistant (PoC)")
    parser.add_argument("question", nargs="?")
    parser.add_argument("--user", default="sara", help="user id from data/users.json")
    parser.add_argument("--simulate-llm-failure", action="store_true")
    parser.add_argument("--json", action="store_true", help="print the full response")
    parser.add_argument("--audit", action="store_true", help="show the last audit rows")
    args = parser.parse_args()

    if args.audit:
        for row in audit_log.recent(15):
            print(row)
        return
    if not args.question:
        parser.error("question is required")

    resp = ask(args.user, args.question, simulate_llm_failure=args.simulate_llm_failure)
    if args.json:
        print(json.dumps(resp, indent=2, ensure_ascii=False))
        return
    print(f"\nUser: {resp['user_id']} ({resp['level']})   intent: {resp['intent']}   "
          f"decision: {resp['decision']}   llm: {resp['llm_mode']}   {resp['latency_ms']} ms")
    for t in resp["tools"]:
        print(f"Tool: {t['tool']} {t['args']} -> {t['status']} (rows read: {t['rows_read']})")
    print(f"\n{resp['answer']}\n")


if __name__ == "__main__":
    main()
