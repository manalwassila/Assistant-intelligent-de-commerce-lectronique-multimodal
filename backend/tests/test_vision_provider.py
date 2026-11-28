import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.ai.provider import identify_electronic_image


class VisionProviderTests(unittest.TestCase):
    def test_gemini_image_request_uses_data_url_image_and_catalog_categories(self):
        settings = SimpleNamespace(
            active_ai_provider="gemini",
            gemini_model="gemini-test",
            gemini_api_key="test-key",
        )
        response = {
            "steps": [{
                "type": "model_output",
                "content": [{
                    "type": "text",
                    "text": '{"is_electronics":true,"category":"Headphones","item_type":"headphones","visual_details":"over-ear","brand_or_model":null}',
                }],
            }],
        }
        with patch("app.ai.provider.get_settings", return_value=settings), patch("app.ai.provider._post_json", return_value=response) as post:
            result, provider = identify_electronic_image("data:image/png;base64,iVBORw0KGgo=", ["Headphones", "Smartphones"])

        self.assertEqual(provider, "gemini")
        self.assertEqual(result["category"], "Headphones")
        self.assertTrue(result["is_electronics"])
        payload = post.call_args.args[1]
        self.assertEqual(payload["input"][1]["type"], "image")
        self.assertEqual(payload["input"][1]["mime_type"], "image/png")
        self.assertFalse(payload["store"])

    def test_openai_image_request_uses_responses_input_image(self):
        settings = SimpleNamespace(active_ai_provider="openai", openai_model="gpt-test", openai_api_key="test-key")
        response = {
            "output": [{
                "content": [{
                    "type": "output_text",
                    "text": '{"is_electronics":true,"category":"Smartphones","item_type":"phone","visual_details":"black","brand_or_model":null}',
                }],
            }],
        }
        with patch("app.ai.provider.get_settings", return_value=settings), patch("app.ai.provider._post_json", return_value=response) as post:
            result, provider = identify_electronic_image("data:image/jpeg;base64,/9j/AA==", ["Smartphones"])

        self.assertEqual(provider, "openai")
        self.assertEqual(result["category"], "Smartphones")
        payload = post.call_args.args[1]
        self.assertEqual(payload["input"][0]["content"][1]["type"], "input_image")
        self.assertEqual(payload["input"][0]["content"][1]["image_url"], "data:image/jpeg;base64,/9j/AA==")


if __name__ == "__main__":
    unittest.main()
