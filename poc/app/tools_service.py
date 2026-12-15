"""Tools Service (read-only): the only path to the Order/Invoice/CRM DB (ADR-1).

- Predefined, parameterised queries only; the LLM never writes SQL.
- DB opened in read-only mode (SQLite mode=ro + query_only), stand-in for a SELECT-only user.
- Role re-check here, BEFORE any query runs: a denied call reads 0 rows.
- Input validated against each tool's contract (E.1); no extra fields allowed.
"""
import re
import sqlite3
import time
from dataclasses import dataclass, field

from .access_check import User
from .config import OPS_DB

TOOLS = {
    "get_order": {
        "risk": "read",
        "allowed_levels": ["L1", "L2"],
        "input": {"order_id": r"^ORD-\d{6}$"},
        "sql": "SELECT order_id, status, order_date, delivery_date, amount, customer_id "
               "FROM orders WHERE order_id = ? LIMIT 1",
    },
    "get_invoice": {
        "risk": "read",
        "allowed_levels": ["L1"],
        "input": {"invoice_id": r"^INV-\d{6}$"},
        "sql": "SELECT invoice_id, amount, due_date, paid "
               "FROM invoices WHERE invoice_id = ? LIMIT 1",
    },
    "get_customer": {
        "risk": "read",
        "allowed_levels": ["L1", "L2"],
        "input": {"customer_id": r"^CUST-\d{6}$"},
        "sql": "SELECT c.customer_id, c.name, c.segment, c.phone, c.email, "
               "(SELECT COUNT(*) FROM orders o WHERE o.customer_id = c.customer_id "
               " AND o.status <> 'Delivered') AS open_orders "
               "FROM customers c WHERE c.customer_id = ? LIMIT 1",
        "masked_for": {"L2": ["phone", "email"]},   # E.1: phone/email masked for L2
    },
}
ROW_LIMIT = 50
TIMEOUT_S = 1.2


@dataclass
class ToolResult:
    tool: str
    args: dict
    status: str                 # ok | permission_required | not_found | invalid_input | unavailable
    rows: list[dict] = field(default_factory=list)
    rows_read: int = 0
    latency_ms: float = 0.0


def _connect_read_only() -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{OPS_DB.as_posix()}?mode=ro", uri=True, timeout=TIMEOUT_S)
    con.execute("PRAGMA query_only = ON")
    con.row_factory = sqlite3.Row
    return con


def call_tool(name: str, args: dict, user: User) -> ToolResult:
    start = time.perf_counter()
    spec = TOOLS.get(name)
    if spec is None:
        return ToolResult(name, args, "invalid_input")
    # Role re-check BEFORE touching the DB.
    if user.level not in spec["allowed_levels"]:
        return ToolResult(name, args, "permission_required", latency_ms=_ms(start))
    # Contract validation: exactly the declared fields, each matching its pattern.
    if set(args) != set(spec["input"]) or not all(
            re.fullmatch(rx, str(args[k])) for k, rx in spec["input"].items()):
        return ToolResult(name, args, "invalid_input", latency_ms=_ms(start))
    try:
        con = _connect_read_only()
        try:
            params = [args[k] for k in spec["input"]]
            rows = [dict(r) for r in con.execute(spec["sql"], params).fetchmany(ROW_LIMIT)]
        finally:
            con.close()
    except sqlite3.Error:
        return ToolResult(name, args, "unavailable", latency_ms=_ms(start))
    for column in spec.get("masked_for", {}).get(user.level, []):
        for row in rows:
            row[column] = "[MASKED]"
    status = "ok" if rows else "not_found"
    return ToolResult(name, args, status, rows, len(rows), _ms(start))


def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)
