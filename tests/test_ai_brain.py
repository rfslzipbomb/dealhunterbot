import os
import unittest
from unittest.mock import patch

from services import ai_brain


class AiBrainTests(unittest.TestCase):
    def test_get_gemini_client_uses_current_google_genai_api(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=False):
            with patch("services.ai_brain.genai.Client", return_value=object()) as mock_client:
                client = ai_brain.get_gemini_client()

                mock_client.assert_called_once_with(api_key="test-key")
                self.assertIs(client, mock_client.return_value)


if __name__ == "__main__":
    unittest.main()
