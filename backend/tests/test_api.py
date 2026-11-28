import unittest
from unittest.mock import patch
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db
from app.models import Category, Product
from main import app


class CatalogApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(cls.engine)
        cls.session_factory = sessionmaker(bind=cls.engine, expire_on_commit=False)

        with cls.session_factory.begin() as session:
            laptops = Category(name="Laptops", description="Portable computers")
            phones = Category(name="Smartphones", description="Mobile phones")
            session.add_all([laptops, phones])
            session.flush()
            session.add_all([
                Product(
                    name="Demo DevBook 16", description="Portable laptop for programming", category_id=laptops.id,
                    brand="Acer", price=Decimal("7200"), image_url="", rating=4.6, stock=4,
                    specifications={"ram_gb": 16, "storage_gb": 512, "advantages": ["16 GB RAM"], "disadvantages": ["Integrated graphics"]},
                ),
                Product(
                    name="Demo Slim 8", description="Compact laptop for everyday use", category_id=laptops.id,
                    brand="Lenovo", price=Decimal("6500"), image_url="", rating=4.2, stock=3,
                    specifications={"ram_gb": 8, "storage_gb": 256},
                ),
                Product(
                    name="Demo Phone 50", description="Phone with a 50 MP camera", category_id=phones.id,
                    brand="Samsung", price=Decimal("3200"), image_url="", rating=4.4, stock=8,
                    specifications={"camera_mp": 50, "battery_mah": 5000},
                ),
            ])

        def override_get_db():
            with cls.session_factory() as session:
                yield session

        app.dependency_overrides[get_db] = override_get_db
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()
        cls.engine.dispose()

    def test_catalog_search_filters_by_query_and_category(self):
        response = self.client.get("/api/products/search", params={"q": "DevBook", "category": "Laptops"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([product["name"] for product in response.json()], ["Demo DevBook 16"])

    def test_details_and_categories(self):
        product = self.client.get("/api/products/1")
        self.assertEqual(product.status_code, 200)
        self.assertEqual(product.json()["category"]["name"], "Laptops")
        categories = self.client.get("/api/categories")
        self.assertEqual(categories.status_code, 200)
        self.assertEqual(len(categories.json()), 2)

    def test_recommendation_uses_catalog_filters_and_returns_explanations(self):
        response = self.client.post("/api/ai/recommend", json={"query": "laptop with at least 16GB RAM under 8000 MAD"})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["mode"], "fallback")
        self.assertEqual([item["product"]["name"] for item in body["products"]], ["Demo DevBook 16"])
        self.assertIn("16 GB RAM", body["products"][0]["explanation"])

    def test_chat_and_product_comparison(self):
        chat = self.client.post("/api/ai/chat", json={"message": "smartphone under 4000 MAD"})
        self.assertEqual(chat.status_code, 200)
        self.assertEqual(chat.json()["products"][0]["product"]["name"], "Demo Phone 50")
        compare = self.client.post("/api/ai/compare", json={"product_ids": [1, 2]})
        self.assertEqual(compare.status_code, 200)
        self.assertEqual(len(compare.json()["products"]), 2)
        self.assertTrue(compare.json()["summary"])

    def test_chat_keeps_recommendations_in_electronics_catalog(self):
        response = self.client.post("/api/ai/chat", json={"message": "I want a red dress with only 500 DH"})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["products"], [])
        self.assertTrue(body["criteria"]["out_of_scope"])
        self.assertIn("electronics only", body["answer"])
        self.assertEqual(str(body["criteria"]["max_price"]), "500")

    def test_chat_includes_live_seller_price_comparison(self):
        offer = {
            "title": "Demo Phone 50 at Example Store",
            "source": "Example Store",
            "price": "3,100 MAD",
            "currency": "MAD",
            "extracted_price": 3100,
            "link": "https://example.com/product",
            "thumbnail": None,
            "delivery": "Free delivery",
            "rating": None,
            "best_price": True,
        }
        with patch("app.ai.agent.search_online_prices", return_value={"status": "available", "results": [offer], "searched_at": "2026-01-01T00:00:00+00:00"}):
            response = self.client.post("/api/ai/chat", json={"message": "iPhone 18 price comparison"})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["criteria"]["category"], "Smartphones")
        self.assertEqual(body["online_search_status"], "available")
        self.assertEqual(body["online_results"][0]["source"], "Example Store")
        self.assertIn("3,100 MAD", body["answer"])

    def test_photo_chat_without_provider_key_asks_for_setup(self):
        photo = "data:image/png;base64,iVBORw0KGgo="
        with patch("app.ai.provider.get_settings") as settings:
            settings.return_value.active_ai_provider = None
            response = self.client.post("/api/ai/chat", json={"message": "Find similar items", "image_data_url": photo})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["products"], [])
        self.assertIn("Photo recognition needs", body["answer"])

    def test_photo_classification_returns_similar_catalog_items(self):
        photo = "data:image/png;base64,iVBORw0KGgo="
        analysis = {
            "is_electronics": True,
            "category": "Smartphones",
            "item_type": "smartphone",
            "visual_details": "black phone with a visible camera array",
            "brand_or_model": "",
        }
        with patch("app.ai.agent.identify_electronic_image", return_value=(analysis, "gemini")):
            response = self.client.post("/api/ai/chat", json={"message": "Find similar items", "image_data_url": photo})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["criteria"]["category"], "Smartphones")
        self.assertTrue(body["products"])
        self.assertTrue(all(item["product"]["category"]["name"] == "Smartphones" for item in body["products"]))
        self.assertIn("photo appears to show smartphone", body["answer"])

    def test_chat_rejects_unsupported_or_malformed_photo_data(self):
        response = self.client.post("/api/ai/chat", json={"message": "Find similar items", "image_data_url": "data:image/gif;base64,R0lGODlh"})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
