"""Retrieval: filter by the user's access_level BEFORE search, then BM25.

BM25 stands in for the Embedding Service + Vector DB of the design (bge-m3 + Qdrant):
it runs on CPU with no model download. search() keeps the same contract, so an
embedding retriever can replace it without touching the rest of the pipeline.
"""
import re
from dataclasses import dataclass
from functools import lru_cache

from rank_bm25 import BM25Okapi

from .access_check import can_read
from .ingestion import Chunk, ingest_all

STOPWORDS = set("""
a an the and or of to in on for with by at from is are was were be been it its this that
what whats which who whom how many much can could do does did i we you my our your me us
about there their they them if when where why should would will need get please tell
policy policies company employee employees rule rules
""".split())
MIN_SCORE = 1.0      # below this the question is "not found" (no guessing)


@dataclass
class Hit:
    chunk: Chunk
    score: float


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS]


@lru_cache(maxsize=1)
def _all_chunks() -> tuple[Chunk, ...]:
    return tuple(ingest_all())


@lru_cache(maxsize=4)
def _index_for_level(level: str) -> tuple[tuple[Chunk, ...], BM25Okapi]:
    # RBAC filter first: the index for a level only ever contains chunks that level may read.
    allowed = tuple(c for c in _all_chunks() if can_read(level, c.access_level))
    corpus = [tokenize(f"{c.title} {c.heading} {c.text}") for c in allowed]
    return allowed, BM25Okapi(corpus)


def search(query: str, user_level: str, k: int = 5) -> list[Hit]:
    terms = tokenize(query)
    if not terms:
        return []
    chunks, bm25 = _index_for_level(user_level)
    scores = bm25.get_scores(terms)
    ranked = sorted(zip(chunks, scores), key=lambda pair: pair[1], reverse=True)
    return [Hit(c, float(s)) for c, s in ranked[:k] if s >= MIN_SCORE]


def restricted_markers(user_level: str) -> set[str]:
    """doc_ids and titles the user may NOT see (used by the Output Safeguard)."""
    return {m for c in _all_chunks() if not can_read(user_level, c.access_level)
            for m in (c.doc_id, c.title)}
