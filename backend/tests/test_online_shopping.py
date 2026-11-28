import json
import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from app.services.online_shopping import search_online_prices


class OnlineShoppingTests(unittest.TestCase):
    def test_localized_web_results_only_include_clear_mad_seller_prices(self):
        settings = SimpleNamespace(serpapi_api_key="test-key", online_search_country="ma", online_search_language="fr")
        payload = {"organic_results": [
            {"title": "iPhone 18 Pro Max 512GB", "snippet": "Prix actuel 19 499 DH", "link": "https://store-a.example/product"},
            {"title": "iPhone 18 Pro Max 512GB", "snippet": "MAD 23,990", "link": "https://store-b.example/product"},
            {"title": "iPhone 18 Pro Max", "snippet": "45 DH livraison", "link": "https://shipping.example/product"},
            {"title": "iPhone 18 Pro Max", "snippet": "1 041 DH/mois", "link": "https://monthly.example/product"},
            {"title": "iPhone 18 Pro Max", "snippet": "19 000 MAD", "link": "https://www.toko.ma/product"},
            {"title": "iPhone 18 Pro Max 256GB", "snippet": "15 499 MAD", "link": "https://variant.example/product"},
            {"title": "Review", "snippet": "See price on page", "link": "https://review.example/page"},
        ]}
        with patch("app.services.online_shopping.get_settings", return_value=settings), patch(
            "app.services.online_shopping.urlopen", return_value=BytesIO(json.dumps(payload).encode()),
        ) as open_url:
            result = search_online_prices("iPhone 18 Pro Max 512GB")

        self.assertEqual(result["status"], "available")
        self.assertEqual([item["source"] for item in result["results"]], ["store-a.example", "store-b.example"])
        self.assertTrue(result["results"][0]["best_price"])
        self.assertEqual(result["results"][0]["extracted_price"], 19499)
        params = parse_qs(urlparse(open_url.call_args.args[0].full_url).query)
        self.assertEqual(params["engine"], ["google"])
        self.assertNotIn("tbm", params)
        self.assertEqual(params["gl"], ["ma"])
        self.assertEqual(params["hl"], ["fr"])
        self.assertIn("prix Maroc", params["q"][0])

    def test_without_search_key_does_not_make_network_request(self):
        settings = SimpleNamespace(serpapi_api_key=None, online_search_country="ma", online_search_language="fr")
        with patch("app.services.online_shopping.get_settings", return_value=settings), patch(
            "app.services.online_shopping.urlopen",
        ) as open_url:
            result = search_online_prices("iPhone 18")
        self.assertEqual(result["status"], "not_configured")
        self.assertEqual(result["results"], [])
        open_url.assert_not_called()


if __name__ == "__main__":
    unittest.main()
