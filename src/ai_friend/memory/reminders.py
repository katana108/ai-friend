from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional
from uuid import uuid4

from ai_friend.storage.local_store import LocalStore, now_iso


class ReminderService:
    """Persistent local reminders delivered at most once per calendar day."""

    reminder_file = "memory/reminders.yaml"

    def __init__(self, store: LocalStore):
        self.store = store

    def reminders(self) -> List[Dict[str, Any]]:
        data = self.store.read_yaml(self.reminder_file)
        items = data.get("reminders", []) if isinstance(data, dict) else []
        return items if isinstance(items, list) else []

    def save(self, reminders: List[Dict[str, Any]]) -> None:
        self.store.write_yaml(
            self.reminder_file,
            {"schema_version": 1, "updated_at": now_iso(), "reminders": reminders},
        )

    def create(self, *, text: str, due_date: str, context: str = "") -> Dict[str, Any]:
        clean_text = text.strip()
        clean_due = due_date.strip()
        if not clean_text:
            return {"ok": False, "message": "Reminder text is required."}
        try:
            date.fromisoformat(clean_due)
        except ValueError:
            return {"ok": False, "message": "due_date must use YYYY-MM-DD."}

        reminders = self.reminders()
        for item in reminders:
            if (
                item.get("status") == "pending"
                and str(item.get("text") or "").strip().casefold() == clean_text.casefold()
                and item.get("due_date") == clean_due
            ):
                return {"ok": True, "deduplicated": True, "reminder": item}

        reminder = {
            "id": f"rem-{uuid4().hex[:10]}",
            "created_at": now_iso(),
            "due_date": clean_due,
            "text": clean_text,
            "context": context.strip(),
            "status": "pending",
            "last_delivered_on": "",
            "completed_at": "",
            "cancelled_at": "",
        }
        reminders.append(reminder)
        self.save(reminders)
        return {"ok": True, "deduplicated": False, "reminder": reminder}

    def list(self, *, status: str = "pending") -> List[Dict[str, Any]]:
        items = self.reminders()
        if not status or status == "all":
            return items
        return [item for item in items if item.get("status") == status]

    def complete(self, reminder_id: str) -> Dict[str, Any]:
        return self._change_status(reminder_id, "completed")

    def cancel(self, reminder_id: str) -> Dict[str, Any]:
        return self._change_status(reminder_id, "cancelled")

    def claim_due_message(self, local_date: str) -> str:
        """Return one compact due-reminder message and mark today's delivery."""

        try:
            today = date.fromisoformat(local_date)
        except ValueError:
            return ""
        reminders = self.reminders()
        due = [
            item
            for item in reminders
            if item.get("status") == "pending"
            and str(item.get("due_date") or "") <= today.isoformat()
            and item.get("last_delivered_on") != today.isoformat()
        ]
        if not due:
            return ""
        for item in due:
            item["last_delivered_on"] = today.isoformat()
        self.save(reminders)

        lines = ["A few reminders for today:"] if len(due) > 1 else ["A reminder for today:"]
        for item in due:
            lines.append(f"- {item.get('text')}")
            if str(item.get("context") or "").strip():
                lines.append(f"  Context: {item.get('context')}")
        lines.append("Tell me when one is done, or if you want to cancel or reschedule it.")
        return "\n".join(lines)

    def _change_status(self, reminder_id: str, status: str) -> Dict[str, Any]:
        reminders = self.reminders()
        for item in reminders:
            if item.get("id") != reminder_id:
                continue
            if item.get("status") != "pending":
                return {"ok": False, "message": "Only pending reminders can change status."}
            item["status"] = status
            item[f"{status}_at"] = now_iso()
            self.save(reminders)
            return {"ok": True, "reminder": item}
        return {"ok": False, "message": f"Reminder not found: {reminder_id}"}
