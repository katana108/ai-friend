from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from ai_friend.config import get_settings, has_api_key


class ProviderConfigTests(unittest.TestCase):
    def test_fireworks_uses_kimi_and_compatible_base_url(self) -> None:
        with patch.dict(
            os.environ,
            {
                "AI_FRIEND_PROVIDER": "fireworks",
                "FIREWORKS_API_KEY": "test-key",
            },
            clear=False,
        ):
            os.environ.pop("AI_FRIEND_MODEL", None)
            os.environ.pop("AI_FRIEND_API_BASE_URL", None)
            settings = get_settings()

        self.assertEqual(settings.provider, "fireworks")
        self.assertEqual(settings.model, "accounts/fireworks/models/kimi-k2p6")
        self.assertEqual(settings.api_base_url, "https://api.fireworks.ai/inference")
        self.assertEqual(settings.reasoning_mode, "disabled")

    def test_active_provider_controls_key_readiness(self) -> None:
        with patch.dict(
            os.environ,
            {"AI_FRIEND_PROVIDER": "fireworks", "FIREWORKS_API_KEY": ""},
            clear=False,
        ):
            self.assertFalse(has_api_key())


if __name__ == "__main__":
    unittest.main()
