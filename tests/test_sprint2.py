"""Podstawowe testy integracji Sprintu 2 bez dodatkowych zależności.

Uruchomienie z katalogu głównego:
    .venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""
import tempfile
import unittest
from datetime import date
from pathlib import Path

from modules.calculator.calculator_logic import przelicz_wartosci
from modules.database import (
    init_db, register_user, authenticate_user,
    create_product, list_products, create_food_entry,
    list_food_entries, update_food_entry, delete_food_entry,
    create_daily_goals, get_daily_goals, update_daily_goals,
)



class TestKalkulator(unittest.TestCase):
    def test_poracja_w_gramach(self):
        wynik = przelicz_wartosci(64, 10, 2, 4, 250, "g")
        self.assertEqual(wynik, {
            "kcal": 160.0, "bialko": 25.0,
            "tluszcze": 5.0, "weglowodany": 10.0,
        })

    def test_jednostki_masy_i_objetosci(self):
        dane = (60, 3, 1, 8)
        self.assertEqual(
            przelicz_wartosci(*dane, 1000, "g"),
            przelicz_wartosci(*dane, 1, "kg"),
        )
        self.assertEqual(
            przelicz_wartosci(*dane, 500, "ml"),
            przelicz_wartosci(*dane, 0.5, "l"),
        )

    def test_walidacja_danych(self):
        with self.assertRaises(ValueError):
            przelicz_wartosci(50, 5, 1, 8, 0, "g")
        with self.assertRaises(ValueError):
            przelicz_wartosci(-1, 5, 1, 8, 100, "g")
        with self.assertRaises(ValueError):
            przelicz_wartosci(50, 5, 1, 8, 100, "szt")
        with self.assertRaises(ValueError):
            przelicz_wartosci(float("inf"), 5, 1, 8, 100, "g")


class TestBazaSQLite(unittest.TestCase):
    def setUp(self):
        self.tymczasowy_folder = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tymczasowy_folder.name) / "sprint2_test.db"
        init_db(self.db_path)
        self.user_a = register_user("konto_sprint2_a", "BezpieczneHaslo12!", db_path=self.db_path)
        self.user_b = register_user("konto_sprint2_b", "BezpieczneHaslo34!", db_path=self.db_path)

    def tearDown(self):
        self.tymczasowy_folder.cleanup()

    def test_rejestracja_i_logowanie(self):
        self.assertEqual(
            authenticate_user("konto_sprint2_a", "BezpieczneHaslo12!", db_path=self.db_path)["id"],
            self.user_a,
        )
        self.assertIsNone(
            authenticate_user("konto_sprint2_a", "zle_haslo", db_path=self.db_path)
        )

    def test_produkty_dziennik_i_izolacja_kont(self):
        product_id = create_product(
            user_id=self.user_a,
            name="Skyr test",
            reference_unit="g",
            kcal_per_100=62.0,
            protein_g_per_100=10.0,
            fat_g_per_100=0.2,
            carbs_g_per_100=4.5,
            db_path=self.db_path,
        )
        self.assertEqual(len(list_products(self.user_a, db_path=self.db_path)), 1)
        self.assertEqual(list_products(self.user_b, db_path=self.db_path), [])

        day = date.today().isoformat()
        entry_id = create_food_entry(
            user_id=self.user_a,
            product_id=product_id,
            product_name="Skyr test",
            consumed_on=day,
            quantity=300.0,
            unit="g",
            kcal=186.0,
            protein_g=30.0,
            fat_g=0.6,
            carbs_g=13.5,
            db_path=self.db_path,
        )
        wpisy = list_food_entries(self.user_a, consumed_on=day, db_path=self.db_path)
        self.assertEqual(len(wpisy), 1)
        self.assertEqual(wpisy[0]["kcal"], 186.0)
        self.assertEqual(list_food_entries(self.user_b, db_path=self.db_path), [])
        self.assertFalse(update_food_entry(self.user_b, entry_id, kcal=0.0, db_path=self.db_path))
        self.assertFalse(delete_food_entry(self.user_b, entry_id, db_path=self.db_path))
        self.assertTrue(delete_food_entry(self.user_a, entry_id, db_path=self.db_path))

    def test_cele_uzytkownika(self):
        create_daily_goals(self.user_a, 2400.0, 160.0, 70.0, 300.0, db_path=self.db_path)
        self.assertIsNone(get_daily_goals(self.user_b, db_path=self.db_path))
        self.assertEqual(get_daily_goals(self.user_a, db_path=self.db_path)["calories"], 2400.0)
        self.assertTrue(update_daily_goals(self.user_a, calories=2300.0, db_path=self.db_path))
        self.assertEqual(get_daily_goals(self.user_a, db_path=self.db_path)["calories"], 2300.0)


if __name__ == "__main__":
    unittest.main()
