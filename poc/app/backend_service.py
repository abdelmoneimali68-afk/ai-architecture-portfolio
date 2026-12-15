"""Backend Service: API entry. POST /ask {user_id, question}.

Identity: the X-User-Id header (set by Company login / the gateway in production)
wins over the body field. It is never read from the question text.
"""
from fastapi import FastAPI, Header
from pydantic import BaseModel, Field

from . import audit_log
from .pipeline import ask

app = FastAPI(title="Internal Operations Assistant (PoC)")


class AskRequest(BaseModel):
    user_id: str | None = None
    question: str = Field(..., max_length=2000)


@app.post("/ask")
def ask_endpoint(body: AskRequest, x_user_id: str | None = Header(default=None)) -> dict:
    return ask(x_user_id or body.user_id, body.question)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/audit")
def audit(limit: int = 20) -> list[dict]:
    return audit_log.recent(limit)
