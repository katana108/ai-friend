from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import yaml

from ai_friend.storage.local_store import LocalStore
from ai_friend.tools.file_access import DOCUMENT_EXTENSIONS

from .duplicates import apply_duplicate_matches, detect_inbox_duplicates
from .ids import document_id, file_sha256, inbox_item_id, stable_id
from .models import InboxItem, IngestionBatch, render_issues


class LearningInboxService:
    """Read-only inbox discovery and staging-manifest generation."""

    inbox_dir = "learning/inbox"
    staging_dir = "learning/staging"
    catalog_file = "learning/library/_catalog.yaml"
    scan_manifest = "learning/staging/inbox-scan.yaml"

    def __init__(self, store: LocalStore):
        self.store = store
        for relative in [
            self.inbox_dir,
            self.staging_dir,
            "learning/integration/weekly",
            "learning/integration/monthly",
        ]:
            self.store.path(relative).mkdir(parents=True, exist_ok=True)

    def scan(self, max_items: int = 200) -> Dict[str, Any]:
        inbox = self.store.path(self.inbox_dir)
        items: List[InboxItem] = []
        skipped = []
        for path in sorted(inbox.rglob("*")):
            if len(items) >= max_items:
                skipped.append("Scan limit reached; narrow the inbox or raise max_items.")
                break
            if not path.is_file() or path.name.startswith("."):
                continue
            suffix = path.suffix.lower()
            relative = str(path.relative_to(inbox))
            if suffix not in DOCUMENT_EXTENSIONS:
                skipped.append(f"{relative}: unsupported file type {suffix or '(none)'}")
                continue
            try:
                checksum = file_sha256(path)
                size_bytes = path.stat().st_size
            except OSError as exc:
                skipped.append(f"{relative}: could not read file ({exc})")
                continue
            item = InboxItem(
                item_id=inbox_item_id(relative, checksum),
                relative_path=relative,
                suffix=suffix,
                size_bytes=size_bytes,
                checksum_sha256=checksum,
                document_id=document_id(checksum),
                title_guess=_title_from_path(path),
                source_type_guess=_source_type(path),
            )
            item.errors.extend(render_issues(item.validate()))
            items.append(item)

        matches = detect_inbox_duplicates(items)
        apply_duplicate_matches(items, matches)
        self._mark_catalog_duplicates(items)
        created_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        batch = IngestionBatch(
            batch_id=stable_id("batch", created_at, *(item.checksum_sha256 for item in items)),
            created_at=created_at,
            items=items,
        )
        issues = render_issues(batch.validate())
        result = {
            "schema_version": 1,
            "batch": batch.to_dict(),
            "duplicates": [match.__dict__ for match in matches],
            "validation": issues,
            "skipped": skipped,
            "movement_performed": False,
            "next_step": "Review only. Topic placement and file movement require Phase 3 approval controls.",
        }
        self.store.write_yaml(self.scan_manifest, result)
        return result

    def latest_scan(self) -> Dict[str, Any]:
        return self.store.read_yaml(self.scan_manifest)

    def catalog_summary(self) -> Dict[str, Any]:
        catalog = self.store.read_yaml(self.catalog_file)
        packages = catalog.get("packages", []) if isinstance(catalog, dict) else []
        topics = catalog.get("topics", []) if isinstance(catalog, dict) else []
        return {
            "topics": topics if isinstance(topics, list) else [],
            "approved_package_count": len(packages) if isinstance(packages, list) else 0,
            "weekly_integration_ready": bool(packages),
        }

    def _mark_catalog_duplicates(self, items: List[InboxItem]) -> None:
        catalog = self.store.read_yaml(self.catalog_file)
        packages = catalog.get("packages", []) if isinstance(catalog, dict) else []
        if not isinstance(packages, list):
            return
        checksums = {}
        for package in packages:
            if not isinstance(package, dict):
                continue
            source = package.get("source", {})
            if not isinstance(source, dict):
                source = {}
            checksum = str(package.get("checksum_sha256") or source.get("checksum_sha256") or "")
            if checksum:
                checksums[checksum] = str(package.get("package_id") or package.get("document_id") or "catalog")
        for item in items:
            existing = checksums.get(item.checksum_sha256)
            if existing and existing not in item.exact_duplicate_of:
                item.exact_duplicate_of.append(existing)


def _title_from_path(path: Path) -> str:
    value = re.sub(r"[_-]+", " ", path.stem)
    return re.sub(r"\s+", " ", value).strip()


def _source_type(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return "paper"
    if suffix in {".md", ".txt"}:
        lowered = path.name.casefold()
        if "transcript" in lowered:
            return "transcript"
        if "chat" in lowered:
            return "chat_export"
        return "note"
    return "other"
