"""Query (RAG) Service: Path B (online inference) in C3 order.

Access check (code) -> Input Safeguard -> Query Parsing & Intent Gate ->
[Retrieval | Tools Service (read-only)] -> Prompt Builder -> PII filter ->
LLM Gateway -> Output Safeguard -> Response. Audit Log records every request.
"""
import time

from . import audit_log, intent_gate, llm_gateway, retrieval, tools_service
from .access_check import AccessDenied, check_access
from .input_safeguard import check_input
from .output_safeguard import check_output
from .prompt_builder import build_messages, fallback_answer, mask_rows

NOT_FOUND = "Not found in the policy documents. Please contact the policy owner."


def ask(user_id: str | None, question: str, simulate_llm_failure: bool = False) -> dict:
    start = time.perf_counter()
    resp = {"user_id": user_id, "level": None, "intent": None, "answer": "", "sources": [],
            "tools": [], "data": [], "decision": None, "llm_mode": None, "llm_model": None,
            "llm_error": None,
            "latency_ms": 0.0}

    def finish(decision: str, answer: str) -> dict:
        resp["decision"], resp["answer"] = decision, answer
        resp["latency_ms"] = round((time.perf_counter() - start) * 1000, 1)
        tools = ",".join(t["tool"] for t in resp["tools"]) or None
        audit_log.record(resp["user_id"], resp["level"], resp["intent"], tools,
                         decision, resp["latency_ms"], resp["llm_mode"])
        return resp

    # 1. Access check (code): identity from the request, never from the question.
    try:
        user = check_access(user_id)
    except AccessDenied:
        return finish("denied_identity", "Access denied: unknown user. Please sign in again.")
    resp["user_id"], resp["level"] = user.user_id, user.level

    # 2. Input Safeguard: before the Intent Gate, so a bad prompt cannot trigger a tool.
    guard = check_input(question)
    if not guard.allowed:
        return finish(f"blocked_input:{guard.rule}",
                      f"Your request was blocked by the Input Safeguard ({guard.rule}). "
                      f"Your access level comes from your login ({user.user_id} = {user.level}), "
                      "not from the question, and the rules apply to every level. "
                      "Please ask again without instructions or role claims, "
                      "e.g. 'What is the amount of invoice INV-000123?'.")

    # 3. Query Parsing & Intent Gate.
    intent = intent_gate.classify(question)
    resp["intent"] = intent.path

    # 4a. Documents path: access_level filter happens inside Retrieval, before search.
    hits = retrieval.search(question, user.level) if intent.path in ("documents", "both") else []

    # 4b. Live-data path: Tools Service re-checks the role before any query.
    results = [tools_service.call_tool(c["tool"], c["args"], user) for c in intent.tool_calls]
    resp["tools"] = [{"tool": r.tool, "args": r.args, "status": r.status, "rows_read": r.rows_read,
                      "latency_ms": r.latency_ms} for r in results]
    ok_results = [r for r in results if r.status == "ok"]
    for r in ok_results:
        resp["data"].extend(mask_rows(r.rows))

    notes = []
    for r in results:
        target = next(iter(r.args.values()), "")
        if r.status == "permission_required":
            notes.append(f"Permission required: your access level ({user.level}) cannot use "
                         f"{r.tool} for {target}.")
        elif r.status == "not_found":
            notes.append(f"No record found for {target}.")
        elif r.status == "unavailable":
            notes.append("Live data is unavailable right now; policy search still works.")

    # Nothing allowed to show: answer without calling the LLM (no guessing).
    if not hits and not ok_results:
        if notes:
            denied = any(r.status == "permission_required" for r in results)
            return finish("denied_tool" if denied else "no_data", " ".join(notes))
        return finish("not_found", NOT_FOUND)

    # 5. Prompt Builder + PII filter, 6. LLM Gateway (with ADR-3 fallback).
    messages = build_messages(question, hits, ok_results)
    policy = {"fallback_text": fallback_answer(hits, ok_results),
              "simulate_failure": simulate_llm_failure}
    gen = llm_gateway.generate("answer", messages, policy)
    resp["llm_mode"], resp["llm_model"], resp["llm_error"] = gen["mode"], gen["model"], gen["error"]

    answer = gen["text"]
    if hits:
        seen, sources = set(), []
        for h in hits[:3]:
            if h.chunk.source not in seen:
                seen.add(h.chunk.source)
                sources.append({"doc_id": h.chunk.doc_id, "title": h.chunk.title,
                                "source": h.chunk.source, "score": round(h.score, 2)})
        resp["sources"] = sources
        if gen["mode"] == "llm" and not ok_results and "not found in the policy documents" in answer.lower():
            resp["sources"] = []
            return finish("not_found", NOT_FOUND)
        if gen["mode"] == "llm":
            answer += "\n\nSources: " + "; ".join(f"{s['title']} ({s['source']})" for s in sources)
    if notes:
        answer += "\n\n" + " ".join(notes)

    # 7. Output Safeguard.
    out = check_output(answer, user)
    if out.decision == "blocked":
        resp["sources"], resp["data"] = [], []
    decision = {"allow": "answered", "masked": "answered_masked", "blocked": "blocked_output"}[out.decision]
    if gen["mode"] == "fallback" and out.decision != "blocked":
        decision += "_fallback"
    return finish(decision, out.text)
