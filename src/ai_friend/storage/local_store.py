from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class LocalStore:
    """Read and write one user's private local files."""

    def __init__(self, data_root: Path, user_id: str):
        self.data_root = Path(data_root)
        self.user_id = user_id
        self.user_dir = self.data_root / user_id
        self.user_dir.mkdir(parents=True, exist_ok=True)
        (self.user_dir / "roles").mkdir(parents=True, exist_ok=True)
        (self.user_dir / "conversation").mkdir(parents=True, exist_ok=True)
        (self.user_dir / "memory").mkdir(parents=True, exist_ok=True)

    def path(self, relative: str) -> Path:
        clean = relative.strip().lstrip("/")
        return self.user_dir / clean

    def read_yaml(self, relative: str) -> Dict[str, Any]:
        path = self.path(relative)
        if not path.exists():
            return {}
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}

    def write_yaml(self, relative: str, data: Dict[str, Any]) -> Path:
        path = self.path(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            yaml.safe_dump(data, sort_keys=False, allow_unicode=False),
            encoding="utf-8",
        )
        return path

    def read_text(self, relative: str) -> str:
        path = self.path(relative)
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def write_text(self, relative: str, text: str) -> Path:
        path = self.path(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def append_jsonl(self, relative: str, item: Dict[str, Any]) -> Path:
        path = self.path(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(item, ensure_ascii=True) + "\n")
        return path

    def read_jsonl(self, relative: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        path = self.path(relative)
        if not path.exists():
            return []
        rows: List[Dict[str, Any]] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                parsed = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                rows.append(parsed)
        return rows[-limit:] if limit else rows

    def append_message(self, role: str, content: str, *, active_role: str = "") -> None:
        row = {"created_at": now_iso(), "role": role, "content": content}
        if active_role.strip():
            row["active_role"] = active_role.strip()
        self.append_jsonl("conversation/log.jsonl", row)

    def conversation_history(self, limit: Optional[int] = 30) -> List[Dict[str, Any]]:
        return self.read_jsonl("conversation/log.jsonl", limit=limit)

    def clear_conversation(self) -> None:
        path = self.path("conversation/log.jsonl")
        if path.exists():
            path.unlink()

    def role_names(self) -> List[str]:
        roles_dir = self.path("roles")
        if not roles_dir.exists():
            return []
        return sorted(path.stem for path in roles_dir.glob("*.yaml"))
