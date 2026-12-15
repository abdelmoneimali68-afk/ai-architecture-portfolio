"""Ingestion Service (Path A, offline): Parsing -> Chunking & Metadata Tagging.

Policies are split on headings first (C.1), so a rule stays in one chunk.
Each chunk carries doc_id, title, version, access_level, department, updated_at.
"""
import re
from dataclasses import dataclass
from pathlib import Path

from .config import POLICIES_DIR


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    heading: str
    text: str
    access_level: str
    version: str
    department: str
    updated_at: str
    source: str          # source link shown to the user, e.g. refund.md#eligibility


def _parse_front_matter(raw: str) -> tuple[dict, str]:
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.DOTALL)
    if not match:
        raise ValueError("policy file needs front matter with access_level")
    meta = dict(line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)
    return {k.strip(): v.strip() for k, v in meta.items()}, match.group(2)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def chunk_document(path: Path) -> list[Chunk]:
    meta, body = _parse_front_matter(path.read_text(encoding="utf-8"))
    chunks = []
    for i, section in enumerate(re.split(r"^## ", body, flags=re.MULTILINE)[1:]):
        heading, _, text = section.partition("\n")
        chunks.append(Chunk(
            chunk_id=f"{meta['doc_id']}#{i}",
            doc_id=meta["doc_id"],
            title=meta["title"],
            heading=heading.strip(),
            text=text.strip(),
            access_level=meta["access_level"],
            version=meta.get("version", ""),
            department=meta.get("department", ""),
            updated_at=meta.get("updated_at", ""),
            source=f"{path.name}#{_slug(heading)}",
        ))
    return chunks


def ingest_all(policies_dir: Path = POLICIES_DIR) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(policies_dir.glob("*.md")):
        chunks.extend(chunk_document(path))
    return chunks
