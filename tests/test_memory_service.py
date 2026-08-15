from __future__ import annotations

import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from ai_friend.core.context_builder import ContextBuilder
from ai_friend.memory.reminders import ReminderService
from ai_friend.memory.service import MemoryService, _local_now
from ai_friend.storage.local_store import LocalStore


class MemoryServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = LocalStore(Path(self.temp_dir.name), "tester")
        self.memory = MemoryService(self.store)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_set_replaces_canonical_value_and_archive_keeps_proposal(self) -> None:
        self.store.write_yaml("soul.yaml", {"style": {"emoji_usage": "none"}})
        proposal = self.memory.create_proposal(
            target_file="soul.yaml",
            target_section="style.emoji_usage",
            change_type="soul_update",
            proposal="Use occasional emojis",
            rationale="The user changed their preference.",
            operations=[{"op": "set", "path": "style.emoji_usage", "value": "occasional"}],
        )

        result = self.memory.approve_proposal(proposal["id"])

        self.assertTrue(result["ok"])
        self.assertEqual(self.store.read_yaml("soul.yaml")["style"]["emoji_usage"], "occasional")
        self.assertEqual(self.memory.proposals()[0]["status"], "approved")

    def test_legacy_list_patch_replaces_instead_of_blindly_appending(self) -> None:
        self.store.write_yaml("about-you.yaml", {"aims": ["old aim"]})
        proposal = self.memory.create_proposal(
            target_file="about-you.yaml",
            target_section="aims",
            change_type="user_model_update",
            proposal="Replace the active aims",
            rationale="The new list is canonical.",
            patch={"aims": ["new aim"]},
        )

        self.memory.approve_proposal(proposal["id"])

        self.assertEqual(self.store.read_yaml("about-you.yaml")["aims"], ["new aim"])

    def test_append_unique_does_not_duplicate_cumulative_notes(self) -> None:
        self.store.write_yaml("about-you.yaml", {"memory_notes": ["keep this"]})
        proposal = self.memory.create_proposal(
            target_file="about-you.yaml",
            target_section="memory_notes",
            change_type="user_model_update",
            proposal="Keep this note",
            rationale="It is cumulative.",
            operations=[{"op": "append_unique", "path": "memory_notes", "value": "keep this"}],
        )

        self.memory.approve_proposal(proposal["id"])

        self.assertEqual(self.store.read_yaml("about-you.yaml")["memory_notes"], ["keep this"])

    def test_journal_records_role_and_scope(self) -> None:
        path = self.memory.remember_this(
            "Diagrams helped with the concept.",
            role="sofico",
            scope="role",
        )

        text = Path(path).read_text(encoding="utf-8")

        self.assertIn("- role: sofico", text)
        self.assertIn("- scope: role", text)

    def test_role_filtered_memory_keeps_shared_and_matching_entries(self) -> None:
        self.memory.remember_this("Shared preference", scope="universal")
        self.memory.remember_this("Learning difficulty", role="sofico", scope="role")
        self.memory.remember_this("Creative fragment", role="creative", scope="role")

        result = self.memory.read_recent_memory(role="sofico")

        self.assertIn("Shared preference", result)
        self.assertIn("Learning difficulty", result)
        self.assertNotIn("Creative fragment", result)

    def test_learner_model_proposal_is_approved_safely(self) -> None:
        self.store.write_yaml("learning/learner-model.yaml", {"misconceptions": []})
        proposal = self.memory.create_proposal(
            target_file="learning/learner-model.yaml",
            target_section="misconceptions",
            change_type="learner_model_update",
            proposal="Track a demonstrated misconception",
            rationale="Observed during a Sofico conversation.",
            operations=[
                {
                    "op": "append_unique",
                    "path": "misconceptions",
                    "value": {"text": "Example misconception", "confidence": "high"},
                }
            ],
            role_context="sofico",
            memory_scope="role",
        )

        result = self.memory.approve_proposal(proposal["id"])

        self.assertTrue(result["ok"])
        model = self.store.read_yaml("learning/learner-model.yaml")
        self.assertEqual(model["misconceptions"][0]["text"], "Example misconception")
        self.assertEqual(self.memory.proposals()[0]["role_context"], "sofico")

    def test_rejected_proposal_does_not_change_target(self) -> None:
        self.store.write_yaml("soul.yaml", {"style": {"emoji_usage": "none"}})
        proposal = self.memory.create_proposal(
            target_file="soul.yaml",
            target_section="style.emoji_usage",
            change_type="soul_update",
            proposal="Use many emojis",
            rationale="Candidate only.",
            operations=[{"op": "set", "path": "style.emoji_usage", "value": "many"}],
        )

        self.memory.reject_proposal(proposal["id"])

        self.assertEqual(self.store.read_yaml("soul.yaml")["style"]["emoji_usage"], "none")

    def test_invalid_journal_proposal_is_refused_before_queue(self) -> None:
        result = self.memory.create_proposal(
            target_file="memory/journal.jsonl",
            target_section="entries",
            change_type="user_model_update",
            proposal="Duplicate journal material",
            rationale="Should be direct memory, not a proposal.",
            operations=[{"op": "append_unique", "path": "entries", "value": "x"}],
        )

        self.assertEqual(result["status"], "refused")
        self.assertEqual(self.memory.proposals(), [])

    def test_json_pointer_operation_is_refused_before_queue(self) -> None:
        result = self.memory.create_proposal(
            target_file="soul.yaml",
            target_section="style",
            change_type="soul_update",
            proposal="Malformed path",
            rationale="Regression test.",
            operations=[{"op": "set", "path": "/style/emoji_usage", "value": "many"}],
        )

        self.assertEqual(result["status"], "refused")
        self.assertEqual(result["change_type"], "invalid_operation")

    @patch("ai_friend.memory.service.has_api_key", return_value=True)
    @patch("ai_friend.memory.service.complete_text", return_value="malformed summary")
    def test_malformed_daily_summary_does_not_overwrite_archive(self, _complete, _has_key) -> None:
        day = _local_now().date().isoformat()
        relative = f"memory/summaries/daily/{day}.md"
        self.store.write_text(relative, "existing valid summary")
        self.store.write_text(f"memory/journal/{day}.md", "# Journal\n")

        result = self.memory.run_daily_summary(day)

        self.assertFalse(result["ok"])
        self.assertEqual(self.store.read_text(relative), "existing valid summary")

    def test_startup_catchup_runs_only_for_unsummarized_completed_activity_days(self) -> None:
        old_day = (_local_now().date() - timedelta(days=2)).isoformat()
        self.store.write_text(f"memory/journal/{old_day}.md", f"# Memory Journal - {old_day}\n")
        fake_result = {
            "ok": True,
            "message": "written",
            "path": str(self.store.path(f"memory/summaries/daily/{old_day}.md")),
        }

        with patch.object(self.memory, "run_daily_summary", return_value=fake_result) as run:
            result = self.memory.startup_catchup()

        run.assert_called_once_with(old_day)
        self.assertTrue(result["ran"])
        self.assertEqual(result["gap_days"], 2)
        self.assertIn("What have you been up to?", result["absence_prompt"])

    def test_runtime_context_includes_local_clock(self) -> None:
        prompt = ContextBuilder(self.store).build_system_prompt()

        self.assertIn("runtime_clock", prompt)
        self.assertIn("Europe/Lisbon", prompt)

    def test_sofico_context_loads_learner_model_and_recent_memory(self) -> None:
        self.store.write_yaml("roles/sofico.yaml", {"name": "Sofico"})
        self.store.write_yaml(
            "learning/learner-model.yaml",
            {"preferences": {"explanation": ["diagrams"]}},
        )
        self.store.write_text(
            "memory/summaries/daily/2026-07-04.md",
            "# Daily Memory Summary\n\n## Main Topics\n- [role: sofico] Graph theory\n",
        )

        sofico_prompt = ContextBuilder(self.store).build_system_prompt("sofico")
        general_prompt = ContextBuilder(self.store).build_system_prompt()

        self.assertIn("role_learner_model", sofico_prompt)
        self.assertIn("diagrams", sofico_prompt)
        self.assertIn("Graph theory", sofico_prompt)
        self.assertNotIn("diagrams", general_prompt)

    @patch("ai_friend.memory.service.has_api_key", return_value=True)
    @patch(
        "ai_friend.memory.service.complete_text",
        return_value=(
            "# Daily Memory Summary\n\n## Main Topics\n- [role: sofico] Learning\n\n"
            "## Role-Specific Carry-Forward\n### sofico\n- Continue\n"
        ),
    )
    def test_daily_summary_source_preserves_conversation_role(self, complete, _has_key) -> None:
        day = _local_now().date().isoformat()
        self.store.append_message("user", "Teach me graphs", active_role="sofico")

        result = self.memory.run_daily_summary(day)

        self.assertTrue(result["ok"])
        user_prompt = complete.call_args.kwargs["user"]
        self.assertIn("[role=sofico] user: Teach me graphs", user_prompt)

    def test_reminder_is_delivered_only_once_per_day(self) -> None:
        reminders = ReminderService(self.store)
        today = _local_now().date().isoformat()
        created = reminders.create(text="Review the grant", due_date=today)

        first = reminders.claim_due_message(today)
        second = reminders.claim_due_message(today)

        self.assertTrue(created["ok"])
        self.assertIn("Review the grant", first)
        self.assertEqual(second, "")

    def test_duplicate_reminder_is_upserted(self) -> None:
        reminders = ReminderService(self.store)
        today = _local_now().date().isoformat()

        first = reminders.create(text="Review the grant", due_date=today)
        second = reminders.create(text="Review the grant", due_date=today)

        self.assertFalse(first["deduplicated"])
        self.assertTrue(second["deduplicated"])
        self.assertEqual(len(reminders.list()), 1)


if __name__ == "__main__":
    unittest.main()
