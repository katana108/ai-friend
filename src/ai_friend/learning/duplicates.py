from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import List

from .models import InboxItem


@dataclass(frozen=True)
class DuplicateMatch:
    left_item_id: str
    right_item_id: str
    kind: str
    confidence: float
    reason: str


def detect_inbox_duplicates(items: List[InboxItem]) -> List[DuplicateMatch]:
    matches = []
    for left_index, left in enumerate(items):
        for right in items[left_index + 1 :]:
            if left.checksum_sha256 == right.checksum_sha256:
                matches.append(
                    DuplicateMatch(left.item_id, right.item_id, "exact", 1.0, "identical SHA-256 checksum")
                )
                continue
            title_score = SequenceMatcher(None, _normalize(left.title_guess), _normalize(right.title_guess)).ratio()
            if title_score >= 0.9:
                matches.append(
                    DuplicateMatch(
                        left.item_id,
                        right.item_id,
                        "likely",
                        round(title_score, 3),
                        "high normalized-title similarity; content differs",
                    )
                )
    return matches


def apply_duplicate_matches(items: List[InboxItem], matches: List[DuplicateMatch]) -> None:
    by_id = {item.item_id: item for item in items}
    for match in matches:
        left = by_id[match.left_item_id]
        right = by_id[match.right_item_id]
        left_list = left.exact_duplicate_of if match.kind == "exact" else left.likely_duplicate_of
        right_list = right.exact_duplicate_of if match.kind == "exact" else right.likely_duplicate_of
        if right.item_id not in left_list:
            left_list.append(right.item_id)
        if left.item_id not in right_list:
            right_list.append(left.item_id)


def _normalize(value: str) -> str:
    generic = {"paper", "article", "document", "copy", "final", "version"}
    words = str(value or "").casefold().replace("_", " ").replace("-", " ").split()
    return " ".join(word for word in words if word not in generic)
