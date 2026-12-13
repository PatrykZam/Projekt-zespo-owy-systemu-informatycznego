"""Testy: zapis do katalogu i dziennika to dwie niezależne operacje."""
import unittest
from contextlib import ExitStack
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



INVALID_RESULT = {
    **RESULT,
    "wartosci_na_100": {
        "kcal": 1700.0,
        "bialko": 100.0,
        "tluszcze": 100.0,
        "weglowodany": 100.0,
    },
}


WARNING_RESULT = {
    **RESULT,
    "kcal": 200.0,
    "bialko": 20.0,
    "tluszcze": 10.0,
    "weglowodany": 20.0,
    "wartosci_na_100": {
        "kcal": 100.0,
        "bialko": 10.0,
        "tluszcze": 5.0,
        "weglowodany": 10.0,
    },
}


class TestImpossibleNutritionDoesNotSave(unittest.TestCase):
    def test_invalid_mass_sum_does_not_save_product(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(ui.st, "session_state", {"user_id": 7}))
            create_product = stack.enter_context(patch.object(ui, "create_product"))
            update_product = stack.enter_context(patch.object(ui, "update_product"))
            with self.assertRaises(ValueError):
                ui._save_product_to_catalog(INVALID_RESULT)
            create_product.assert_not_called()
            update_product.assert_not_called()

    def test_invalid_mass_sum_does_not_save_diary_entry(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(ui.st, "session_state", {"user_id": 7}))
            create_entry = stack.enter_context(patch.object(ui, "create_food_entry"))
            with self.assertRaises(ValueError):
                ui._save_result_to_diary(INVALID_RESULT, date(2026, 12, 7))
            create_entry.assert_not_called()


class TestEnergyWarningDoesNotBlockSave(unittest.TestCase):
    def test_energy_warning_does_not_block_catalog_save(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(ui.st, "session_state", {"user_id": 7}))
            stack.enter_context(patch.object(ui, "list_products", return_value=[]))
            save_product = stack.enter_context(patch.object(ui, "create_product", return_value=92))
            self.assertEqual(ui._save_product_to_catalog(WARNING_RESULT), 92)
            save_product.assert_called_once()

    def test_energy_warning_does_not_block_diary_save(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(ui.st, "session_state", {"user_id": 7}))
            stack.enter_context(patch.object(ui, "list_products", return_value=[]))
            save_entry = stack.enter_context(patch.object(ui, "create_food_entry", return_value=47))
            self.assertEqual(
                ui._save_result_to_diary(WARNING_RESULT, date(2026, 12, 7)),
                47,
            )
            save_entry.assert_called_once()


class TestSeparateSaveModes(unittest.TestCase):
    def test_saving_catalog_does_not_add_food_entry(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(ui.st, "session_state", {"user_id": 7}))
            stack.enter_context(patch.object(ui, "list_products", return_value=[]))
            save_product = stack.enter_context(patch.object(ui, "create_product", return_value=91))
            save_entry = stack.enter_context(patch.object(ui, "create_food_entry"))
            self.assertEqual(ui._save_product_to_catalog(RESULT), 91)
            save_product.assert_called_once()
            self.assertEqual(save_product.call_args.kwargs["kcal_per_100"], 62.0)
            save_entry.assert_not_called()

    def test_saving_diary_does_not_add_product(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(ui.st, "session_state", {"user_id": 7}))
            stack.enter_context(patch.object(ui, "list_products", return_value=[]))
            save_product = stack.enter_context(patch.object(ui, "create_product"))
            save_entry = stack.enter_context(patch.object(ui, "create_food_entry", return_value=45))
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
        with ExitStack() as stack:
            stack.enter_context(patch.object(ui.st, "session_state", {"user_id": 7}))
            stack.enter_context(patch.object(ui, "list_products", return_value=[existing]))
            update_product = stack.enter_context(patch.object(ui, "update_product"))
            save_entry = stack.enter_context(patch.object(ui, "create_food_entry", return_value=46))
            self.assertEqual(ui._save_result_to_diary(RESULT, date(2026, 12, 7)), 46)
            self.assertEqual(save_entry.call_args.kwargs["product_id"], 91)
            update_product.assert_not_called()


if __name__ == "__main__":
    unittest.main()
