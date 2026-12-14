"""MOD-04 service layer adapted to the MOD-03 SQLite API.

The service translates the field names used by the diary UI into the
canonical names and integer identifiers used by the database layer.
"""

from __future__ import annotations

from datetime import date, timedelta
import math
from typing import Any

from modules.calculator.calculator_logic import validate_nutrition_values

from modules.database import (
    create_daily_goals,
    create_food_entry,
    delete_food_entry,
    get_daily_goals as db_get_daily_goals,
    list_food_entries,
    list_products,
    create_product,
    update_product,
    update_daily_goals,
    update_food_entry,
)

DEFAULT_GOALS: dict[str, float] = {
    "calories": 2200.0,
    "protein": 140.0,
    "fat": 70.0,
    "carbs": 250.0,
}


# Tolerancje ponad cel dzienny, zanim aplikacja poprosi o potwierdzenie.
# Białko jest celem minimalnym; ostrzegamy dopiero przy wyraźnym przekroczeniu.
GOAL_WARNING_THRESHOLDS: dict[str, tuple[str, str, float]] = {
    "calories": ("Kalorie", "kcal", 50.0),
    "fat": ("Tłuszcze", "g", 3.0),
    "carbs": ("Węglowodany", "g", 5.0),
    "protein": ("Białko", "g", 40.0),
}


def calculate_goal_warnings(
    base_totals: dict[str, float],
    proposed_values: dict[str, float],
    goals: dict[str, float],
    *,
    previous_totals: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Return daily goal warnings for the projected totals after an entry change.

    base_totals excludes the edited entry when editing. previous_totals is the
    full total before the change, so a nutrient that does not increase does
    not trigger a new warning just because the day was already over its limit.
    """
    warnings: list[dict[str, Any]] = []
    for nutrient, (label, unit, tolerance) in GOAL_WARNING_THRESHOLDS.items():
        try:
            base_value = float(base_totals.get(nutrient, 0.0))
            portion_value = float(proposed_values[nutrient])
            goal_value = float(goals[nutrient])
            previous_value = (
                float(previous_totals[nutrient])
                if previous_totals is not None
                else None
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("Nie można sprawdzić przewidywanego bilansu dziennego.") from error

        if not all(
            math.isfinite(value)
            for value in (base_value, portion_value, goal_value)
        ) or (previous_value is not None and not math.isfinite(previous_value)):
            raise ValueError("Wartości bilansu i celów muszą być liczbami skończonymi.")
        if base_value < 0 or portion_value < 0 or goal_value < 0:
            raise ValueError("Wartości bilansu i celów nie mogą być ujemne.")

        projected_value = round(base_value + portion_value, 1)
        if projected_value <= goal_value + tolerance + 1e-9:
            continue
        if previous_value is not None and projected_value <= previous_value + 1e-9:
            continue

        warnings.append(
            {
                "nutrient": nutrient,
                "label": label,
                "unit": unit,
                "projected": projected_value,
                "goal": round(goal_value, 1),
                "excess": round(projected_value - goal_value, 1),
                "tolerance": tolerance,
            }
        )
    return warnings


def get_daily_goal_warnings(
    target_date: date,
    proposed_values: dict[str, float],
    user_id: int,
    *,
    exclude_entry_id: int | None = None,
) -> list[dict[str, Any]]:
    """Check whether adding/replacing one diary entry exceeds a daily goal tolerance."""
    uid = _validate_user_id(user_id)
    if not isinstance(target_date, date):
        raise ValueError("Data wpisu musi być obiektem date.")

    entries = get_diary_entries(target_date, uid)
    previous_totals = calculate_daily_summary(entries)
    if exclude_entry_id is not None:
        entries = [
            entry for entry in entries
            if int(entry["id"]) != int(exclude_entry_id)
        ]

    base_totals = calculate_daily_summary(entries)
    goals = get_daily_goals(uid)
    return calculate_goal_warnings(
        base_totals,
        proposed_values,
        goals,
        previous_totals=previous_totals,
    )


def _validate_user_id(user_id: int) -> int:
    """Require the numeric ID assigned by MOD-01 after a successful login."""
    if isinstance(user_id, bool):
        raise ValueError("Brak prawidłowego identyfikatora użytkownika.")
    try:
        normalized = int(user_id)
    except (TypeError, ValueError) as error:
        raise ValueError("Brak prawidłowego identyfikatora użytkownika.") from error
    if normalized <= 0 or str(normalized) != str(user_id).strip():
        raise ValueError("Identyfikator użytkownika musi być dodatnią liczbą całkowitą.")
    return normalized


def _entry_from_db(row: dict[str, Any]) -> dict[str, Any]:
    """Map a MOD-03 food_entries row to the field names expected by MOD-04."""
    return {
        "id": int(row["id"]),
        "entry_date": row["consumed_on"],
        "product_name": row["product_name"],
        "amount": float(row["quantity"]),
        "unit": row["unit"],
        "calories": float(row["kcal"]),
        "protein": float(row["protein_g"]),
        "fat": float(row["fat_g"]),
        "carbs": float(row["carbs_g"]),
    }


def get_diary_entries(target_date: date, user_id: int) -> list[dict[str, Any]]:
    """Return one user's entries for the selected date."""
    uid = _validate_user_id(user_id)
    if not isinstance(target_date, date):
        raise ValueError("Data wpisu musi być obiektem date.")
    rows = list_food_entries(uid, consumed_on=target_date.isoformat())
    return [_entry_from_db(row) for row in rows]


def save_diary_entry(
    entry_date: date,
    product_name: str,
    amount: float,
    unit: str,
    calories: float,
    protein: float,
    fat: float,
    carbs: float,
    user_id: int,
    product_id: int | None = None,
) -> dict[str, Any]:
    """Persist a MOD-04 diary entry in SQLite and return its UI representation."""
    uid = _validate_user_id(user_id)
    if not isinstance(entry_date, date):
        raise ValueError("Data wpisu musi być obiektem date.")
    entry_id = create_food_entry(
        user_id=uid,
        product_name=product_name,
        consumed_on=entry_date.isoformat(),
        quantity=amount,
        unit=unit,
        kcal=calories,
        protein_g=protein,
        fat_g=fat,
        carbs_g=carbs,
        product_id=product_id,
    )
    return {
        "id": int(entry_id),
        "entry_date": entry_date.isoformat(),
        "product_name": product_name.strip(),
        "amount": float(amount),
        "unit": unit,
        "calories": float(calories),
        "protein": float(protein),
        "fat": float(fat),
        "carbs": float(carbs),
    }



def save_calculator_entry(
    result: dict[str, Any],
    entry_date: date,
    user_id: int,
) -> dict[str, Any]:
    """Save a MOD-02 result as a user product and a diary portion snapshot."""
    uid = _validate_user_id(user_id)
    if not isinstance(entry_date, date):
        raise ValueError("Data wpisu musi być obiektem date.")

    reference_unit = result.get("reference_unit")
    nutrients = result.get("nutrition_per_100")
    if reference_unit not in ("g", "ml") or not isinstance(nutrients, dict):
        raise ValueError("Wynik kalkulatora nie zawiera danych produktu na 100 g/ml.")

    # Ostrzeżenie energetyczne nie blokuje zapisu; blokada dotyczy tylko
    # fizycznie niemożliwej sumy makroskładników dla wartości na 100 g.
    validate_nutrition_values(
        nutrients["kcal"],
        nutrients["protein_g"],
        nutrients["fat_g"],
        nutrients["carbs_g"],
        reference_unit,
    )

    product_values = {
        "kcal_per_100": float(nutrients["kcal"]),
        "protein_g_per_100": float(nutrients["protein_g"]),
        "fat_g_per_100": float(nutrients["fat_g"]),
        "carbs_g_per_100": float(nutrients["carbs_g"]),
    }

    existing_product = next(
        (
            product for product in list_products(uid)
            if product["name"].casefold() == str(result["product_name"]).casefold()
            and product["reference_unit"] == reference_unit
        ),
        None,
    )

    if existing_product is None:
        product_id = create_product(
            user_id=uid,
            name=str(result["product_name"]),
            reference_unit=reference_unit,
            **product_values,
        )
    else:
        product_id = int(existing_product["id"])
        if not update_product(uid, product_id, **product_values):
            raise RuntimeError("Nie udało się zaktualizować produktu w bazie danych.")

    return save_diary_entry(
        entry_date=entry_date,
        product_name=str(result["product_name"]),
        amount=float(result["amount"]),
        unit=str(result["unit"]),
        calories=float(result["calories"]),
        protein=float(result["protein"]),
        fat=float(result["fat"]),
        carbs=float(result["carbs"]),
        user_id=uid,
        product_id=product_id,
    )


def update_diary_entry(
    entry_id: int,
    updated_data: dict[str, Any],
    user_id: int,
) -> bool:
    """Update an entry owned by this user, translating MOD-04 field names."""
    uid = _validate_user_id(user_id)
    try:
        normalized_entry_id = int(entry_id)
    except (TypeError, ValueError) as error:
        raise ValueError("Identyfikator wpisu musi być liczbą całkowitą.") from error

    field_map = {
        "entry_date": "consumed_on",
        "amount": "quantity",
        "calories": "kcal",
        "protein": "protein_g",
        "fat": "fat_g",
        "carbs": "carbs_g",
    }
    updates: dict[str, Any] = {}
    for key, value in updated_data.items():
        db_key = field_map.get(key, key)
        if db_key == "consumed_on" and isinstance(value, date):
            value = value.isoformat()
        if db_key in {
            "product_name", "consumed_on", "quantity", "unit",
            "kcal", "protein_g", "fat_g", "carbs_g",
        }:
            updates[db_key] = value

    return update_food_entry(uid, normalized_entry_id, **updates)


def delete_diary_entry(entry_id: int, user_id: int) -> bool:
    """Delete an entry only when it belongs to the authenticated user."""
    uid = _validate_user_id(user_id)
    try:
        normalized_entry_id = int(entry_id)
    except (TypeError, ValueError) as error:
        raise ValueError("Identyfikator wpisu musi być liczbą całkowitą.") from error
    return delete_food_entry(uid, normalized_entry_id)


def calculate_daily_summary(entries: list[dict[str, Any]]) -> dict[str, float]:
    """Sum calories and macronutrients in MOD-04's UI representation."""
    return {
        "calories": round(sum(float(item.get("calories", 0.0)) for item in entries), 1),
        "protein": round(sum(float(item.get("protein", 0.0)) for item in entries), 1),
        "fat": round(sum(float(item.get("fat", 0.0)) for item in entries), 1),
        "carbs": round(sum(float(item.get("carbs", 0.0)) for item in entries), 1),
    }


def get_daily_goals(user_id: int) -> dict[str, float]:
    """Read the user's current goal set; use display defaults if none is saved."""
    uid = _validate_user_id(user_id)
    goals = db_get_daily_goals(uid)
    if goals is None:
        return dict(DEFAULT_GOALS)
    return {
        "calories": float(goals["calories"]),
        "protein": float(goals["protein_g"]),
        "fat": float(goals["fat_g"]),
        "carbs": float(goals["carbs_g"]),
    }


def save_daily_goals(goals: dict[str, float], user_id: int) -> None:
    """Create the user's goal set or update the existing one in SQLite."""
    uid = _validate_user_id(user_id)
    values = {
        "calories": float(goals["calories"]),
        "protein_g": float(goals["protein"]),
        "fat_g": float(goals["fat"]),
        "carbs_g": float(goals["carbs"]),
    }
    existing = db_get_daily_goals(uid)
    if existing is None:
        create_daily_goals(
            uid,
            values["calories"],
            values["protein_g"],
            values["fat_g"],
            values["carbs_g"],
        )
    else:
        updated = update_daily_goals(uid, **values)
        if not updated:
            raise RuntimeError("Nie udało się zaktualizować celów żywieniowych.")


def get_history_summaries(
    days_back: int = 14,
    *,
    user_id: int,
) -> list[dict[str, Any]]:
    """Return daily summaries from SQLite for the requested recent date range."""
    uid = _validate_user_id(user_id)
    if isinstance(days_back, bool) or int(days_back) <= 0:
        raise ValueError("Zakres historii musi być dodatnią liczbą dni.")

    today = date.today()
    summaries: list[dict[str, Any]] = []
    for offset in range(int(days_back)):
        selected_day = today - timedelta(days=offset)
        entries = get_diary_entries(selected_day, uid)
        totals = calculate_daily_summary(entries)
        summaries.append(
            {
                "date": selected_day,
                "date_str": selected_day.isoformat(),
                "entries_count": len(entries),
                **totals,
            }
        )
    return summaries
