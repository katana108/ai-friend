from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai_friend.learning.duplicates import detect_inbox_duplicates
from ai_friend.learning.ids import document_id, inbox_item_id, question_id, stable_id
from ai_friend.learning.inbox import LearningInboxService
from ai_friend.learning.models import (
    InboxItem,
    ReviewQuestion,
    SourceMetadata,
    StudyPackage,
    TopicProposal,
    WeeklyIntegration,
)
from ai_friend.storage.local_store import LocalStore


class LearningModelTests(unittest.TestCase):
    def test_stable_ids_are_repeatable(self) -> None:
        self.assertEqual(stable_id("doc", "A", "B"), stable_id("doc", " a ", "b"))
        self.assertEqual(question_id("doc-1", "recall", "What is X?"), question_id("doc-1", "RECALL", " what is x? "))

    def test_package_validation_reports_human_readable_fields(self) -> None:
        source = SourceMetadata(document_id="bad", source_type="mystery", title="")
        package = StudyPackage(
            package_id="bad",
            source=source,
            question_profile="conceptual",
            suggested_topics=[],
            summary="",
        )

        rendered = [issue.render() for issue in package.validate()]

        self.assertTrue(any("source.document_id" in issue for issue in rendered))
        self.assertTrue(any("package.summary" in issue for issue in rendered))
        self.assertTrue(any("suggested_topics" in issue for issue in rendered))

    def test_unanswered_open_question_cannot_be_review_question(self) -> None:
        question = ReviewQuestion(
            question_id="q-123",
            family="recall",
            question="What remains unknown?",
            answer="",
            source_location="Section 2",
        )

        issues = question.validate("conceptual")

        self.assertTrue(any(issue.field == "question.answer" for issue in issues))

    def test_topic_proposal_rejects_unapproved_top_level(self) -> None:
        proposal = TopicProposal("business/grants", "Relevant to work", 0.8, True)

        issues = proposal.validate()

        self.assertTrue(any("top-level topic" in issue.message for issue in issues))

    def test_exact_and_likely_duplicates_are_distinguished(self) -> None:
        checksum = "a" * 64
        items = [
            _item("one.pdf", checksum, "Generative Agents"),
            _item("copy.pdf", checksum, "Different filename"),
            _item("other.pdf", "b" * 64, "Generative Agents paper"),
        ]

        matches = detect_inbox_duplicates(items)

        self.assertTrue(any(match.kind == "exact" for match in matches))
        self.assertTrue(any(match.kind == "likely" for match in matches))

    def test_weekly_integration_requires_sources_when_completed(self) -> None:
        weekly = WeeklyIntegration("weekly-1", "2026-W27", status="completed")

        issues = weekly.validate()

        self.assertTrue(any(issue.field == "weekly.included_document_ids" for issue in issues))


class LearningInboxTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = LocalStore(Path(self.temp_dir.name), "tester")
        self.service = LearningInboxService(self.store)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_scan_hashes_supported_files_without_moving_them(self) -> None:
        source = self.store.path("learning/inbox/weekly-note.md")
        source.write_text("# Weekly note\nA concept", encoding="utf-8")
        self.store.path("learning/inbox/ignored.exe").write_bytes(b"no")

        result = self.service.scan()

        items = result["batch"]["items"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["relative_path"], "weekly-note.md")
        self.assertTrue(source.exists())
        self.assertFalse(result["movement_performed"])
        self.assertTrue(self.store.path(self.service.scan_manifest).exists())

    def test_scan_marks_catalog_checksum_duplicate(self) -> None:
        source = self.store.path("learning/inbox/paper.pdf")
        source.write_bytes(b"same paper")
        checksum = __import__("hashlib").sha256(b"same paper").hexdigest()
        self.store.write_yaml(
            "learning/library/_catalog.yaml",
            {"packages": [{"package_id": "pkg-existing", "checksum_sha256": checksum}]},
        )

        result = self.service.scan()

        self.assertEqual(result["batch"]["items"][0]["exact_duplicate_of"], ["pkg-existing"])


def _item(path: str, checksum: str, title: str) -> InboxItem:
    return InboxItem(
        item_id=inbox_item_id(path, checksum),
        relative_path=path,
        suffix=".pdf",
        size_bytes=10,
        checksum_sha256=checksum,
        document_id=document_id(checksum),
        title_guess=title,
        source_type_guess="paper",
    )


if __name__ == "__main__":
    unittest.main()
