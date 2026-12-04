"""Integration tests for the SQLite persistence layer."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from modules.database import (
    authenticate_user,
    create_daily_goals,
    create_food_entry,
    create_product,
    delete_food_entry,
    get_daily_goals,
    get_food_entry,
    get_product,
    init_db,
    list_food_entries,
    list_products,
    register_user,
    update_daily_goals,
)
from modules.calculator.calculator_logic import przelicz_wartosci


class CalorieTrackerDatabaseIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_calorietracker.db"
        init_db(self.db_path)
        self.user_id = register_user("jan_test", "BezpieczneHaslo123", self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_registration_and_authentication(self):
        user = authenticate_user("jan_test", "BezpieczneHaslo123", self.db_path)
        self.assertIsNotNone(user)
        self.assertEqual(user["id"], self.user_id)
        self.assertIsNone(authenticate_user("jan_test", "zle_haslo", self.db_path))
        self.assertIsNone(authenticate_user("nie_ma", "BezpieczneHaslo123", self.db_path))
        with self.assertRaises(ValueError):
            register_user("JAN_TEST", "InneHaslo123", self.db_path)

    def test_calculation_matches_portion_snapshot(self):
        result = przelicz_wartosci(70, 8, 2, 5, 250, "ml")
        self.assertEqual(result, {
            "kcal": 175.0,
            "bialko": 20.0,
            "tluszcze": 5.0,
            "weglowodany": 12.5,
        })

    def test_product_and_food_entry_are_persisted(self):
        product_id = create_product(
            user_id=self.user_id,
            name="Skyr naturalny",
            reference_unit="ml",
            kcal_per_100=70,
            protein_g_per_100=8,
            fat_g_per_100=2,
            carbs_g_per_100=5,
            db_path=self.db_path,
        )
        self.assertEqual(len(list_products(self.user_id, db_path=self.db_path)), 1)
        self.assertEqual(get_product(self.user_id, product_id, self.db_path)["name"], "Skyr naturalny")

        entry_id = create_food_entry(
            user_id=self.user_id,
            product_id=product_id,
            product_name="Skyr naturalny",
            consumed_on="2026-12-04",
            quantity=250,
            unit="ml",
            kcal=175,
            protein_g=20,
            fat_g=5,
            carbs_g=12.5,
            db_path=self.db_path,
        )

        entry = get_food_entry(self.user_id, entry_id, self.db_path)
        self.assertEqual(entry["kcal"], 175.0)
        self.assertEqual(entry["quantity"], 250.0)
        self.assertEqual(len(list_food_entries(self.user_id, "2026-12-04", self.db_path)), 1)

        # A fresh connection must still read the saved values.
        self.assertEqual(
            get_food_entry(self.user_id, entry_id, self.db_path)["product_name"],
            "Skyr naturalny",
        )

    def test_users_cannot_read_or_delete_another_users_entries(self):
        product_id = create_product(
            self.user_id, "Owsianka", "g", 370, 13, 7, 62, self.db_path
        )
        entry_id = create_food_entry(
            self.user_id, "Owsianka", "2026-12-04", 50, "g",
            185, 6.5, 3.5, 31, product_id, self.db_path,
        )
        other_user_id = register_user("anna_test", "InneHaslo123", self.db_path)

        self.assertEqual(list_food_entries(other_user_id, db_path=self.db_path), [])
        self.assertIsNone(get_food_entry(other_user_id, entry_id, self.db_path))
        self.assertFalse(delete_food_entry(other_user_id, entry_id, self.db_path))
        self.assertIsNotNone(get_food_entry(self.user_id, entry_id, self.db_path))

    def test_daily_goals_can_be_created_read_and_updated(self):
        create_daily_goals(
            self.user_id, 2100, 130, 70, 240, db_path=self.db_path
        )
        goals = get_daily_goals(self.user_id, self.db_path)
        self.assertEqual(goals["calories"], 2100.0)

        self.assertTrue(update_daily_goals(
            self.user_id, calories=2200, protein_g=140, db_path=self.db_path
        ))
        updated = get_daily_goals(self.user_id, self.db_path)
        self.assertEqual(updated["calories"], 2200.0)
        self.assertEqual(updated["protein_g"], 140.0)
        self.assertEqual(updated["fat_g"], 70.0)

    def test_database_rejects_incompatible_product_and_entry_units(self):
        product_id = create_product(
            self.user_id, "Napój", "ml", 30, 1, 0, 6, self.db_path
        )
        with self.assertRaises(sqlite3.IntegrityError):
            create_food_entry(
                self.user_id, "Napój", "2026-12-04", 100, "g",
                30, 1, 0, 6, product_id, self.db_path,
            )


if __name__ == "__main__":
    unittest.main()
