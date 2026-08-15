from __future__ import annotations

import hashlib
import re
from pathlib import Path


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def stable_id(prefix: str, *parts: str, length: int = 16) -> str:
    normalized = "\n".join(_normalize(part) for part in parts)
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:length]
    return f"{prefix}-{digest}"


def document_id(checksum: str) -> str:
    return f"doc-{checksum[:16]}"


def question_id(document: str, family: str, question: str) -> str:
    return stable_id("q", document, family, question)


def inbox_item_id(relative_path: str, checksum: str) -> str:
    return stable_id("inbox", relative_path, checksum)


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().casefold())
