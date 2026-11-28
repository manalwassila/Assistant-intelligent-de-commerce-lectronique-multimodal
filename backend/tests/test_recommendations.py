import unittest

from app.services.recommendations import parse_shopping_query


class QueryParsingTests(unittest.TestCase):
    def test_extracts_category_budget_and_ram(self):
        criteria = parse_shopping_query(
            "I need a laptop for programming with at least 16GB RAM, under 8000 MAD",
            ["Acer", "ASUS"],
        )
        self.assertEqual(criteria.category, "Laptops")
        self.assertEqual(str(criteria.max_price), "8000")
        self.assertEqual(criteria.min_ram_gb, 16)
        self.assertIn("programming", criteria.feature_terms)

    def test_extracts_phone_camera_battery_and_brand(self):
        criteria = parse_shopping_query(
            "Samsung smartphone with 50MP camera and at least 5000 mAh battery under 4500",
            ["Samsung", "Xiaomi"],
        )
        self.assertEqual(criteria.category, "Smartphones")
        self.assertEqual(criteria.brand, "Samsung")
        self.assertEqual(criteria.min_camera_mp, 50)
        self.assertEqual(criteria.min_battery_mah, 5000)
        self.assertEqual(str(criteria.max_price), "4500")

    def test_flags_non_electronic_items_and_understands_only_budget(self):
        criteria = parse_shopping_query("I want a red dress with only 500 DH")
        self.assertTrue(criteria.out_of_scope)
        self.assertEqual(criteria.requested_item, "dress")
        self.assertEqual(str(criteria.max_price), "500")

    def test_phone_model_storage_does_not_become_a_budget(self):
        criteria = parse_shopping_query("iPhone 18 Pro Max 512GB price comparison")
        self.assertIsNone(criteria.max_price)


if __name__ == "__main__":
    unittest.main()
