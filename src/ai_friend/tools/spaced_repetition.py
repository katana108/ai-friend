from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any, Dict, List, Optional
from uuid import uuid4

from ai_friend.storage.local_store import LocalStore, now_iso


class SpacedRepetitionStore:
    """Tiny local SM-2 style review store."""

    file_name = "learning/review_cards.jsonl"

    def __init__(self, store: LocalStore):
        self.store = store

    def create_card(
        self,
        *,
        question: str,
        answer: str,
        source: str = "",
        tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        card = {
            "id": uuid4().hex[:12],
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "question": question,
            "answer": answer,
            "source": source,
            "tags": tags or [],
            "schedule": {
                "interval_days": 1,
                "ease": 2.5,
                "repetitions": 0,
                "last_reviewed": "",
                "next_review": date.today().isoformat(),
                "mastery": 0.0,
            },
        }
        self.store.append_jsonl(self.file_name, card)
        return card

    def cards(self) -> List[Dict[str, Any]]:
        return self.store.read_jsonl(self.file_name)

    def due_cards(self, limit: int = 20) -> List[Dict[str, Any]]:
        today = date.today().isoformat()
        due = [
            card
            for card in self.cards()
            if (card.get("schedule", {}) or {}).get("next_review", today) <= today
        ]
        return due[: max(1, min(int(limit or 20), 100))]

    def update_score(self, card_id: str, score: int) -> Dict[str, Any]:
        score = max(0, min(int(score), 5))
        cards = self.cards()
        updated: Dict[str, Any] = {}
        for card in cards:
            if card.get("id") == card_id:
                schedule = self._next_schedule(card.get("schedule", {}) or {}, score)
                card["schedule"] = schedule
                card["updated_at"] = now_iso()
                updated = card
                break
        if not updated:
            return {"error": f"Card not found: {card_id}"}
        self._rewrite(cards)
        return updated

    def summary(self) -> Dict[str, Any]:
        cards = self.cards()
        due = self.due_cards(limit=1000)
        if not cards:
            return {"total_cards": 0, "due_cards": 0, "average_mastery": 0.0}
        mastery = [
            float((card.get("schedule", {}) or {}).get("mastery", 0.0) or 0.0)
            for card in cards
        ]
        return {
            "total_cards": len(cards),
            "due_cards": len(due),
            "average_mastery": round(sum(mastery) / len(mastery), 3),
        }

    def _rewrite(self, cards: List[Dict[str, Any]]) -> None:
        path = self.store.path(self.file_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "\n".join(json.dumps(card, ensure_ascii=True) for card in cards) + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def _next_schedule(schedule: Dict[str, Any], score: int) -> Dict[str, Any]:
        ease = float(schedule.get("ease", 2.5) or 2.5)
        interval = int(schedule.get("interval_days", 1) or 1)
        repetitions = int(schedule.get("repetitions", 0) or 0)
        if score < 3:
            interval = 1
            repetitions = 0
        else:
            if repetitions == 0:
                interval = 1
            elif repetitions == 1:
                interval = 6
            else:
                interval = max(1, round(interval * ease))
            repetitions += 1
        ease = max(1.3, ease + (0.1 - (5 - score) * (0.08 + (5 - score) * 0.02)))
        next_review = date.today() + timedelta(days=interval)
        return {
            "interval_days": interval,
            "ease": round(ease, 2),
            "repetitions": repetitions,
            "last_reviewed": date.today().isoformat(),
            "next_review": next_review.isoformat(),
            "mastery": score / 5.0,
        }
