from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ai_friend.core.agent_loop import AgentLoop
from ai_friend.core.messages import IncomingMessage
from ai_friend.storage.local_store import LocalStore


class AgentLoopTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = LocalStore(Path(self.temp_dir.name), "tester")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    @patch("ai_friend.core.agent_loop.has_api_key", return_value=True)
    @patch("ai_friend.core.agent_loop.create_message_stream")
    def test_turn_streams_text_and_records_latency(self, create_stream, _has_key) -> None:
        def fake_stream(**kwargs):
            kwargs["on_text"]("Hello")
            return SimpleNamespace(content=[SimpleNamespace(type="text", text="Hello")])

        create_stream.side_effect = fake_stream
        streamed = []

        reply = AgentLoop(self.store).handle(
            IncomingMessage(user_id="tester", text="hello", source="test"),
            on_text=streamed.append,
        )

        self.assertEqual(reply.text, "Hello")
        self.assertEqual(streamed, ["Hello"])
        self.assertEqual(reply.metadata["timings"]["model_calls"], 1)
        self.assertEqual(len(self.store.read_jsonl("runtime/turn_metrics.jsonl")), 1)

    def test_recent_transcript_respects_character_budget(self) -> None:
        for index in range(10):
            self.store.append_message("user", f"{index}:" + ("x" * 500))

        rows, transcript = AgentLoop(self.store)._recent_transcript(1200)

        self.assertLessEqual(len(transcript), 1200)
        self.assertTrue(rows)
        self.assertIn("9:", transcript)


if __name__ == "__main__":
    unittest.main()
