"""Verify that a fresh clone can seed the complete offline catalog."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import mongomock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "DACN123"))
import seed_data


class SeedDataTests(unittest.TestCase):
    def setUp(self):
        self.db = mongomock.MongoClient().techstore

    def run_seed(self):
        with (patch.object(seed_data, "get_db", return_value=self.db),
              patch.object(seed_data, "check_connection", return_value=(True, "")),
              patch.object(seed_data, "ensure_indexes"),
              patch.object(seed_data, "ensure_default_users")):
            seed_data.seed(force=True)

    def test_complete_catalog_and_product_links_survive_reseed(self):
        self.run_seed()
        self.run_seed()
        products = list(self.db.products.find())
        self.assertEqual(len(products), 54)
        self.assertEqual(len({p["sku"] for p in products}), 54)
        self.assertEqual(sum(len(p["image_path"]) for p in products), 110)
        self.assertTrue(all(p.get("description") and p.get("specifications")
                            and p.get("brand") and p.get("image_path")
                            for p in products))
        self.assertTrue(all((seed_data.APP_DIR / path).is_file()
                            for p in products for path in p["image_path"]))
        self.assertEqual(self.db.promotions.count_documents({}), 3)
        self.assertEqual(self.db.reviews.count_documents({}), 162)
        ids = {p["_id"] for p in products}
        self.assertTrue(all(r["product_id"] in ids for r in self.db.reviews.find()))

    def test_missing_image_stops_before_database_reset(self):
        self.db.products.insert_one({"sku": "KEEP"})
        with patch.object(Path, "is_file", return_value=False):
            with self.assertRaises(FileNotFoundError):
                self.run_seed()
        self.assertEqual(self.db.products.count_documents({"sku": "KEEP"}), 1)


if __name__ == "__main__":
    unittest.main()
