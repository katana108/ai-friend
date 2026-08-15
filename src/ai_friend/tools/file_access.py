from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

from ai_friend.config import get_settings
from ai_friend.storage.local_store import LocalStore


TEXT_EXTENSIONS = {".md", ".txt", ".yaml", ".yml", ".json", ".jsonl", ".csv"}
DOCUMENT_EXTENSIONS = TEXT_EXTENSIONS | {".pdf", ".docx"}
SENSITIVE_NAME_MARKERS = {
    ".env",
    "credential",
    "credentials",
    "secret",
    "token",
    "password",
    "passwd",
    "api_key",
    "apikey",
    "private_key",
}


@dataclass(frozen=True)
class ApprovedRoot:
    """A local folder Sofi may read."""

    root_id: str
    path: Path
    description: str


@dataclass(frozen=True)
class FileHit:
    """One file discovered under an approved root."""

    root_id: str
    relative_path: str
    suffix: str
    size_bytes: int


class ApprovedFileAccess:
    """Read-only access to explicitly approved folders."""

    def __init__(self, store: LocalStore):
        self.store = store

    def roots(self) -> List[ApprovedRoot]:
        settings = get_settings()
        roots = [
            ApprovedRoot(
                root_id="private",
                path=self.store.user_dir,
                description="AI Friend private data for this user.",
            )
        ]
        for configured in settings.read_roots:
            if not configured.exists() or not configured.is_dir():
                continue
            root_id = self._slug(configured.name)
            if root_id in {root.root_id for root in roots}:
                root_id = self._slug(str(configured).replace("/", "_"))
            roots.append(
                ApprovedRoot(
                    root_id=root_id,
                    path=configured,
                    description=f"Configured read-only folder: {configured}",
                )
            )
        return roots

    def root_by_id(self, root_id: str) -> Optional[ApprovedRoot]:
        for root in self.roots():
            if root.root_id == root_id:
                return root
        return None

    def list_files(
        self,
        *,
        root_id: str = "all",
        max_depth: int = 4,
        extensions: Optional[Iterable[str]] = None,
        max_results: int = 200,
    ) -> List[FileHit]:
        max_depth = max(1, min(int(max_depth or 4), 8))
        max_results = max(1, min(int(max_results or 200), 1000))
        allowed_extensions = self._normalize_extensions(extensions)
        selected_roots = self.roots() if root_id in {"", "all"} else [self.root_by_id(root_id)]

        hits: List[FileHit] = []
        for root in selected_roots:
            if root is None:
                continue
            base = root.path.resolve()
            for path in base.rglob("*"):
                if len(hits) >= max_results:
                    return hits
                if not path.is_file() or self.is_sensitive(path) or self.is_hidden_or_system(path, base):
                    continue
                relative = path.relative_to(base)
                if len(relative.parts) > max_depth:
                    continue
                suffix = path.suffix.lower()
                if allowed_extensions and suffix not in allowed_extensions:
                    continue
                try:
                    size_bytes = path.stat().st_size
                except OSError:
                    continue
                hits.append(
                    FileHit(
                        root_id=root.root_id,
                        relative_path=str(relative),
                        suffix=suffix,
                        size_bytes=size_bytes,
                    )
                )
        return hits

    def resolve_safe(self, root_id: str, relative_path: str) -> Path:
        root = self.root_by_id(root_id)
        if root is None:
            raise ValueError(f"Unknown root_id: {root_id}")
        base = root.path.resolve()
        target = (base / str(relative_path).lstrip("/")).resolve()
        try:
            target.relative_to(base)
        except ValueError as exc:
            raise ValueError("Path is outside approved root.") from exc
        if self.is_sensitive(target):
            raise ValueError("Refused: file name looks like it may contain credentials or secrets.")
        if self.is_hidden_or_system(target, base):
            raise ValueError("Refused: hidden/system files are not readable by this tool.")
        return target

    @staticmethod
    def is_sensitive(path: Path) -> bool:
        lowered_parts = [part.lower() for part in path.parts]
        lowered_name = path.name.lower()
        if lowered_name.startswith(".env"):
            return True
        return any(marker in lowered_name for marker in SENSITIVE_NAME_MARKERS) or any(
            part in {".git", ".ssh", ".gnupg"} for part in lowered_parts
        )

    @staticmethod
    def is_hidden_or_system(path: Path, root: Path) -> bool:
        try:
            relative = path.relative_to(root)
        except ValueError:
            return True
        return any(part.startswith(".") or part == "__pycache__" for part in relative.parts)

    @staticmethod
    def _normalize_extensions(extensions: Optional[Iterable[str]]) -> set[str]:
        if not extensions:
            return set()
        normalized = set()
        for item in extensions:
            ext = str(item).strip().lower()
            if not ext:
                continue
            normalized.add(ext if ext.startswith(".") else f".{ext}")
        return normalized

    @staticmethod
    def _slug(value: str) -> str:
        clean = "".join(ch.lower() if ch.isalnum() else "_" for ch in value).strip("_")
        while "__" in clean:
            clean = clean.replace("__", "_")
        return clean or "root"
