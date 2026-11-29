"""Tests for per-user daily goals CRUD operations."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from modules.database.db import get_connection, init_db
from modules.database.goals import (
    create_daily_goals,
    delete_daily_goals,
    get_daily_goals,
    update_daily_goals,
)


class DailyGoalsCrudTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "goals.db"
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

    def create_goals(self, user_id=None, **values):
        goals = {
            "calories": 2000, "protein_g": 120,
            "fat_g": 70, "carbs_g": 220,
        }
        goals.update(values)
        return create_daily_goals(
            user_id or self.user_id, **goals, db_path=self.db_path
        )

    def test_create_and_get_daily_goals(self):
        goal_id = self.create_goals()
        goals = get_daily_goals(self.user_id, self.db_path)

        self.assertEqual(goals["id"], goal_id)
        self.assertEqual(goals["user_id"], self.user_id)
        self.assertEqual(goals["calories"], 2000)
        self.assertEqual(goals["protein_g"], 120)
        self.assertEqual(goals["fat_g"], 70)
        self.assertEqual(goals["carbs_g"], 220)

    def test_get_returns_none_when_goals_are_not_set(self):
        self.assertIsNone(get_daily_goals(self.user_id, self.db_path))

    def test_user_can_have_only_one_daily_goal_set(self):
        self.create_goals()
        with self.assertRaisesRegex(ValueError, "już ustawione"):
            self.create_goals()

    def test_update_changes_only_supplied_goal_values(self):
        self.create_goals()
        updated = update_daily_goals(
            self.user_id, calories=2300, protein_g=140,
            db_path=self.db_path
        )
        goals = get_daily_goals(self.user_id, self.db_path)

        self.assertTrue(updated)
        self.assertEqual(goals["calories"], 2300)
        self.assertEqual(goals["protein_g"], 140)
        self.assertEqual(goals["fat_g"], 70)
        self.assertEqual(goals["carbs_g"], 220)

    def test_zero_is_a_valid_goal_value(self):
        self.create_goals()
        self.assertTrue(update_daily_goals(
            self.user_id, fat_g=0, db_path=self.db_path
        ))
        self.assertEqual(
            get_daily_goals(self.user_id, self.db_path)["fat_g"], 0
        )

    def test_users_goals_are_isolated(self):
        self.create_goals()
        self.create_goals(user_id=self.other_user_id, calories=1800)

        self.assertEqual(
            get_daily_goals(self.user_id, self.db_path)["calories"], 2000
        )
        self.assertEqual(
            get_daily_goals(self.other_user_id, self.db_path)["calories"], 1800
        )

    def test_update_without_existing_goals_returns_false(self):
        self.assertFalse(update_daily_goals(
            self.user_id, calories=2100, db_path=self.db_path
        ))

    def test_update_requires_at_least_one_value(self):
        self.create_goals()
        with self.assertRaisesRegex(ValueError, "co najmniej jedną"):
            update_daily_goals(self.user_id, db_path=self.db_path)

    def test_delete_daily_goals(self):
        self.create_goals()
        self.assertTrue(delete_daily_goals(self.user_id, self.db_path))
        self.assertIsNone(get_daily_goals(self.user_id, self.db_path))
        self.assertFalse(delete_daily_goals(self.user_id, self.db_path))

    def test_invalid_goal_values_are_rejected(self):
        invalid_values = [
            {"calories": -1},
            {"protein_g": -0.1},
            {"fat_g": float("nan")},
            {"carbs_g": float("inf")},
            {"calories": "2000"},
        ]

        for values in invalid_values:
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    self.create_goals(**values)

    def test_update_rejects_invalid_values_without_changing_existing_goals(self):
        self.create_goals()
        with self.assertRaises(ValueError):
            update_daily_goals(
                self.user_id, calories=-500, db_path=self.db_path
            )
        self.assertEqual(
            get_daily_goals(self.user_id, self.db_path)["calories"], 2000
        )

    def test_unknown_user_is_rejected_by_database(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.create_goals(user_id=99999)


if __name__ == "__main__":
    unittest.main()
