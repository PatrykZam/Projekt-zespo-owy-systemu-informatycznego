"""Tests for diary entry CRUD functions."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from modules.database.db import get_connection, init_db
from modules.database.entries import (
    create_food_entry, delete_food_entry, get_food_entry,
    list_food_entries, update_food_entry,
)
from modules.database.products import create_product


class FoodEntryCrudTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "entries.db"
        init_db(self.db_path)
        with closing(get_connection(self.db_path)) as connection:
            with connection:
                self.user_id = connection.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    ("anna", "hash"),
                ).lastrowid
                self.other_user_id = connection.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    ("jan", "hash"),
                ).lastrowid

    def tearDown(self):
        self.temp.cleanup()

    def add_product(self, user_id=None, name="Owsianka", unit="g"):
        return create_product(
            user_id or self.user_id, name, unit, 370, 13, 7, 60, self.db_path
        )

    def add_entry(self, **kwargs):
        data = {
            "user_id": self.user_id, "product_name": "Owsianka",
            "consumed_on": "2026-11-29", "quantity": 50, "unit": "g",
            "kcal": 185, "protein_g": 6.5, "fat_g": 3.5, "carbs_g": 30,
            "db_path": self.db_path,
        }
        data.update(kwargs)
        return create_food_entry(**data)

    def test_create_get_and_list_entries(self):
        product_id = self.add_product()
        entry_id = self.add_entry(product_id=product_id)
        entry = get_food_entry(self.user_id, entry_id, self.db_path)
        self.assertEqual(entry["product_id"], product_id)
        self.assertEqual(entry["kcal"], 185.0)
        self.assertEqual([x["id"] for x in list_food_entries(
            self.user_id, db_path=self.db_path
        )], [entry_id])

    def test_date_filter_and_user_isolation(self):
        older_id = self.add_entry(consumed_on="2026-11-28")
        selected_id = self.add_entry()
        self.add_entry(user_id=self.other_user_id)
        entries = list_food_entries(self.user_id, "2026-11-29", self.db_path)
        self.assertEqual([x["id"] for x in entries], [selected_id])
        self.assertNotEqual(selected_id, older_id)

    def test_update_changes_supplied_fields(self):
        entry_id = self.add_entry()
        self.assertTrue(update_food_entry(
            self.user_id, entry_id, quantity=75, kcal=277.5,
            consumed_on="2026-11-28", db_path=self.db_path
        ))
        entry = get_food_entry(self.user_id, entry_id, self.db_path)
        self.assertEqual(entry["quantity"], 75)
        self.assertEqual(entry["kcal"], 277.5)
        self.assertEqual(entry["consumed_on"], "2026-11-28")

    def test_user_cannot_access_another_users_entry(self):
        entry_id = self.add_entry()
        self.assertIsNone(get_food_entry(self.other_user_id, entry_id, self.db_path))
        self.assertFalse(update_food_entry(
            self.other_user_id, entry_id, product_name="Zmiana",
            db_path=self.db_path
        ))
        self.assertFalse(delete_food_entry(
            self.other_user_id, entry_id, self.db_path
        ))
        self.assertIsNotNone(get_food_entry(self.user_id, entry_id, self.db_path))

    def test_delete_entry(self):
        entry_id = self.add_entry()
        self.assertTrue(delete_food_entry(self.user_id, entry_id, self.db_path))
        self.assertIsNone(get_food_entry(self.user_id, entry_id, self.db_path))
        self.assertFalse(delete_food_entry(self.user_id, entry_id, self.db_path))

    def test_entry_cannot_link_to_another_users_product(self):
        product_id = self.add_product(user_id=self.other_user_id)
        with self.assertRaises(sqlite3.IntegrityError):
            self.add_entry(product_id=product_id)

    def test_entry_unit_must_match_linked_product(self):
        product_id = self.add_product(name="Mleko", unit="ml")
        with self.assertRaises(sqlite3.IntegrityError):
            self.add_entry(product_id=product_id, product_name="Mleko", unit="g")

    def test_product_deletion_keeps_entry_snapshot(self):
        product_id = self.add_product()
        entry_id = self.add_entry(product_id=product_id)
        with closing(get_connection(self.db_path)) as connection:
            with connection:
                connection.execute(
                    "DELETE FROM products WHERE id = ?", (product_id,)
                )
        entry = get_food_entry(self.user_id, entry_id, self.db_path)
        self.assertIsNone(entry["product_id"])
        self.assertEqual(entry["product_name"], "Owsianka")
        self.assertEqual(entry["kcal"], 185)

    def test_invalid_input_is_rejected(self):
        invalid = [
            {"product_name": " "}, {"consumed_on": "2026-02-30"},
            {"quantity": 0}, {"quantity": -2}, {"unit": "kgm"},
            {"kcal": -1}, {"protein_g": float("inf")},
        ]
        for data in invalid:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    self.add_entry(**data)

    def test_custom_entry_without_product_link(self):
        entry_id = self.add_entry(product_name="Domowy posiłek")
        entry = get_food_entry(self.user_id, entry_id, self.db_path)
        self.assertIsNone(entry["product_id"])
        self.assertEqual(entry["product_name"], "Domowy posiłek")

    def test_update_requires_a_field(self):
        entry_id = self.add_entry()
        with self.assertRaisesRegex(ValueError, "co najmniej jedno pole"):
            update_food_entry(self.user_id, entry_id, db_path=self.db_path)


if __name__ == "__main__":
    unittest.main()
