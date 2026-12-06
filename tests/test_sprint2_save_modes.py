"""Testy: zapis do katalogu i dziennika to dwie niezależne operacje."""
import unittest
from datetime import date
from unittest.mock import patch

from modules.calculator import calculator_ui as ui


RESULT = {
    "nazwa": "Skyr test",
    "podstawa": "100 g",
    "ilosc": 200.0,
    "jednostka": "g",
    "kcal": 124.0,
    "bialko": 20.0,
    "tluszcze": 0.4,
    "weglowodany": 9.0,
    "wartosci_na_100": {
        "kcal": 62.0,
        "bialko": 10.0,
        "tluszcze": 0.2,
        "weglowodany": 4.5,
    },
}


class TestSeparateSaveModes(unittest.TestCase):
    def test_saving_catalog_does_not_add_food_entry(self):
        with (
            patch.object(ui.st, "session_state", {"user_id": 7}),
            patch.object(ui, "list_products", return_value=[]),
            patch.object(ui, "create_product", return_value=91) as save_product,
            patch.object(ui, "create_food_entry") as save_entry,
        ):
            self.assertEqual(ui._save_product_to_catalog(RESULT), 91)
            save_product.assert_called_once()
            self.assertEqual(save_product.call_args.kwargs["kcal_per_100"], 62.0)
            save_entry.assert_not_called()

    def test_saving_diary_does_not_add_product(self):
        with (
            patch.object(ui.st, "session_state", {"user_id": 7}),
            patch.object(ui, "list_products", return_value=[]),
            patch.object(ui, "create_product") as save_product,
            patch.object(ui, "create_food_entry", return_value=45) as save_entry,
        ):
            self.assertEqual(ui._save_result_to_diary(RESULT, date(2026, 12, 7)), 45)
            save_product.assert_not_called()
            save_entry.assert_called_once()
            self.assertIsNone(save_entry.call_args.kwargs["product_id"])
            self.assertEqual(save_entry.call_args.kwargs["consumed_on"], "2026-12-07")
            self.assertEqual(save_entry.call_args.kwargs["kcal"], 124.0)

    def test_existing_catalog_product_can_be_linked_without_update(self):
        existing = {
            "id": 91,
            "name": "skyr TEST",
            "reference_unit": "g",
            "kcal_per_100": 62.0,
            "protein_g_per_100": 10.0,
            "fat_g_per_100": 0.2,
            "carbs_g_per_100": 4.5,
        }
        with (
            patch.object(ui.st, "session_state", {"user_id": 7}),
            patch.object(ui, "list_products", return_value=[existing]),
            patch.object(ui, "update_product") as update_product,
            patch.object(ui, "create_food_entry", return_value=46) as save_entry,
        ):
            self.assertEqual(ui._save_result_to_diary(RESULT, date(2026, 12, 7)), 46)
            self.assertEqual(save_entry.call_args.kwargs["product_id"], 91)
            update_product.assert_not_called()


if __name__ == "__main__":
    unittest.main()
