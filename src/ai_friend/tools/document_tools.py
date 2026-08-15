from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import Any, Dict, List

import yaml

from .file_access import DOCUMENT_EXTENSIONS


def read_document_text(path: Path, max_chars: int = 12000) -> str:
    """Extract text from a supported local document."""

    suffix = path.suffix.lower()
    max_chars = max(1000, min(int(max_chars or 12000), 50000))
    try:
        size_bytes = path.stat().st_size
    except OSError as exc:
        return f"Could not inspect file size: {exc}"
    if suffix in {".md", ".txt", ".yaml", ".yml", ".json", ".jsonl", ".csv"}:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            return handle.read(max_chars)
    if suffix == ".pdf":
        if size_bytes > 75_000_000:
            return (
                "File is too large for synchronous chat reading "
                f"({size_bytes / 1_000_000:.1f} MB). Use a narrower excerpt, "
                "a smaller file, or a later indexing job."
            )
        return _read_pdf(path, max_chars=max_chars)
    if suffix == ".docx":
        if size_bytes > 25_000_000:
            return (
                "DOCX is too large for synchronous chat reading "
                f"({size_bytes / 1_000_000:.1f} MB). Use a smaller file or "
                "a later indexing job."
            )
        return _read_docx(path, max_chars=max_chars)
    return f"Unsupported document type: {suffix}"


def inspect_document(path: Path, max_chars: int = 6000) -> Dict[str, Any]:
    """Return lightweight metadata and an excerpt for a document."""

    text = read_document_text(path, max_chars=max_chars)
    return {
        "name": path.name,
        "suffix": path.suffix.lower(),
        "size_bytes": path.stat().st_size,
        "excerpt": text[:max_chars],
        "metadata_guess": guess_metadata(path, text),
        "graph_metadata": graph_metadata(path, text),
    }


def guess_metadata(path: Path, text: str) -> Dict[str, Any]:
    """Best-effort metadata extraction for librarian workflows."""

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    title = ""
    if lines:
        title = re.sub(r"^#+\s*", "", lines[0])[:200]
    year_match = re.search(r"\b(19|20)\d{2}\b", text[:5000])
    keywords = _keyword_guess(path.name + "\n" + text[:8000])
    return {
        "title_guess": title or path.stem,
        "year_guess": year_match.group(0) if year_match else "",
        "keywords_guess": keywords,
    }


def graph_metadata(path: Path, text: str) -> Dict[str, Any]:
    """Metadata fields useful for a future knowledge graph."""

    guessed = guess_metadata(path, text)
    return {
        "node_type": "document",
        "source_path": str(path),
        "title": guessed["title_guess"],
        "year": guessed["year_guess"],
        "keywords": guessed["keywords_guess"],
        "entities_to_extract_later": [
            "authors",
            "concepts",
            "theories",
            "methods",
            "claims",
            "citations",
            "open_questions",
        ],
    }


def suggest_folder(path: Path, text: str, available_folders: List[str]) -> Dict[str, Any]:
    """Suggest a likely library folder without moving anything."""

    haystack = f"{path.name}\n{text[:6000]}".lower()
    scoring = {
        "ai": [" ai ", "artificial intelligence", "agent", "llm", "machine learning", "alignment"],
        "consciousness": ["consciousness", "phenomenology", "qualia", "awareness"],
        "creativity": ["creativity", "creative", "art", "imagination"],
        "psychology": ["psychology", "motivation", "emotion", "attachment"],
        "neuroscience": ["neuroscience", "brain", "neural", "cortex"],
        "business": ["business", "startup", "market", "strategy"],
        "python": ["python", "coding", "software", "engineering"],
    }
    scores = {
        label: sum(1 for marker in markers if marker in haystack)
        for label, markers in scoring.items()
    }
    best_label = max(scores, key=scores.get) if scores else ""
    candidates = [
        folder
        for folder in available_folders
        if best_label and best_label.replace("_", " ") in folder.lower()
    ]
    return {
        "suggested_theme": best_label if scores.get(best_label, 0) else "",
        "candidate_folders": candidates[:8],
        "rationale": "Keyword-based suggestion only; no file was moved.",
    }


def _read_pdf(path: Path, max_chars: int) -> str:
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        parts: List[str] = []
        for page in reader.pages[:20]:
            parts.append(page.extract_text() or "")
            if len("\n".join(parts)) >= max_chars:
                break
        return "\n".join(parts)[:max_chars]
    except Exception as exc:
        return f"Could not read PDF: {exc}"


def _read_docx(path: Path, max_chars: int) -> str:
    try:
        import docx

        document = docx.Document(str(path))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)[:max_chars]
    except Exception as exc:
        return f"Could not read DOCX: {exc}"


def _keyword_guess(text: str) -> List[str]:
    words = re.findall(r"[A-Za-z][A-Za-z\-]{3,}", text.lower())
    stop = {
        "that",
        "this",
        "with",
        "from",
        "have",
        "were",
        "which",
        "their",
        "there",
        "about",
        "would",
        "could",
        "should",
        "paper",
        "study",
    }
    counts: Dict[str, int] = {}
    for word in words:
        if word in stop:
            continue
        counts[word] = counts.get(word, 0) + 1
    return [word for word, _ in sorted(counts.items(), key=lambda item: item[1], reverse=True)[:12]]
