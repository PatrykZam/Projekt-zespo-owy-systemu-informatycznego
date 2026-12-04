"""CRUD operations for user-owned food diary entries."""

import math
import sqlite3
from contextlib import closing
from datetime import date
from typing import Optional

from .db import DatabasePath, get_connection


def _validate_id(value: int, field_name: str) -> int:
    """Validate a positive integer database identifier."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field_name} musi być dodatnią liczbą całkowitą.")
    return value


def _validate_text(value: str, field_name: str) -> str:
    """Return trimmed, non-empty text."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} nie może być pusty.")
    return value.strip()


def _validate_date(value: str, field_name: str = "Data") -> str:
    """Validate a calendar date in canonical YYYY-MM-DD format."""
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError(f"{field_name} musi mieć format RRRR-MM-DD.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{field_name} musi być poprawną datą w formacie RRRR-MM-DD.") from error
    if parsed.isoformat() != value:
        raise ValueError(f"{field_name} musi mieć format RRRR-MM-DD.")
    return value


def _validate_unit(unit: str) -> str:
    """Validate a supported diary entry unit."""
    if not isinstance(unit, str):
        raise ValueError("Jednostka musi mieć wartość g, kg, ml lub l.")
    normalized = unit.strip().lower()
    if normalized not in ("g", "kg", "ml", "l"):
        raise ValueError("Jednostka musi mieć wartość g, kg, ml lub l.")
    return normalized


def _validate_number(value: float, field_name: str, *, allow_zero: bool) -> float:
    """Validate a finite positive or non-negative numeric value."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Wartość '{field_name}' musi być liczbą.")
    numeric_value = float(value)
    valid = numeric_value >= 0 if allow_zero else numeric_value > 0
    if not math.isfinite(numeric_value) or not valid:
        qualifier = "nieujemną" if allow_zero else "większą od zera"
        raise ValueError(f"Wartość '{field_name}' musi być skończoną liczbą {qualifier}.")
    return numeric_value


def _entry_to_dict(row: sqlite3.Row) -> dict:
    """Convert a food entry row into a plain dictionary."""
    return {
        "id": int(row["id"]),
        "user_id": int(row["user_id"]),
        "product_id": int(row["product_id"]) if row["product_id"] is not None else None,
        "product_name": row["product_name"],
        "consumed_on": row["consumed_on"],
        "quantity": float(row["quantity"]),
        "unit": row["unit"],
        "kcal": float(row["kcal"]),
        "protein_g": float(row["protein_g"]),
        "fat_g": float(row["fat_g"]),
        "carbs_g": float(row["carbs_g"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_food_entry(
    user_id: int,
    product_name: str,
    consumed_on: str,
    quantity: float,
    unit: str,
    kcal: float,
    protein_g: float,
    fat_g: float,
    carbs_g: float,
    product_id: Optional[int] = None,
    db_path: Optional[DatabasePath] = None,
) -> int:
    """Create a diary entry and return its ID.

    Nutritional values are snapshots for the full consumed quantity, not values
    per 100 g/ml. The optional product_id links the entry to the user's product.
    The database must have been initialized with init_db() first.
    """
    user_id = _validate_id(user_id, "user_id")
    normalized_name = _validate_text(product_name, "Nazwa produktu")
    normalized_date = _validate_date(consumed_on)
    normalized_unit = _validate_unit(unit)
    normalized_quantity = _validate_number(quantity, "quantity", allow_zero=False)
    nutrients = (
        _validate_number(kcal, "kcal", allow_zero=True),
        _validate_number(protein_g, "protein_g", allow_zero=True),
        _validate_number(fat_g, "fat_g", allow_zero=True),
        _validate_number(carbs_g, "carbs_g", allow_zero=True),
    )
    if product_id is not None:
        product_id = _validate_id(product_id, "product_id")

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO food_entries (
                    user_id, product_id, product_name, consumed_on, quantity,
                    unit, kcal, protein_g, fat_g, carbs_g
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    product_id,
                    normalized_name,
                    normalized_date,
                    normalized_quantity,
                    normalized_unit,
                    *nutrients,
                ),
            )
            return int(cursor.lastrowid)


def get_food_entry(
    user_id: int,
    entry_id: int,
    db_path: Optional[DatabasePath] = None,
) -> Optional[dict]:
    """Return one entry owned by the user, or None when it is not found."""
    user_id = _validate_id(user_id, "user_id")
    entry_id = _validate_id(entry_id, "entry_id")

    with closing(get_connection(db_path)) as connection:
        row = connection.execute(
            """
            SELECT *
            FROM food_entries
            WHERE id = ? AND user_id = ?
            """,
            (entry_id, user_id),
        ).fetchone()

    return _entry_to_dict(row) if row is not None else None


def list_food_entries(
    user_id: int,
    consumed_on: Optional[str] = None,
    db_path: Optional[DatabasePath] = None,
) -> list:
    """Return a user's diary entries, optionally for one YYYY-MM-DD date.

    Entries are ordered newest date first and, within a date, newest entry first.
    """
    user_id = _validate_id(user_id, "user_id")
    if consumed_on is not None:
        consumed_on = _validate_date(consumed_on, "Data")

    with closing(get_connection(db_path)) as connection:
        if consumed_on is None:
            rows = connection.execute(
                """
                SELECT *
                FROM food_entries
                WHERE user_id = ?
                ORDER BY consumed_on DESC, id DESC
                """,
                (user_id,),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT *
                FROM food_entries
                WHERE user_id = ? AND consumed_on = ?
                ORDER BY id DESC
                """,
                (user_id, consumed_on),
            ).fetchall()

    return [_entry_to_dict(row) for row in rows]


def update_food_entry(
    user_id: int,
    entry_id: int,
    *,
    product_name: Optional[str] = None,
    consumed_on: Optional[str] = None,
    quantity: Optional[float] = None,
    unit: Optional[str] = None,
    kcal: Optional[float] = None,
    protein_g: Optional[float] = None,
    fat_g: Optional[float] = None,
    carbs_g: Optional[float] = None,
    db_path: Optional[DatabasePath] = None,
) -> bool:
    """Update supplied fields of a diary entry owned by the user.

    Returns False when the entry does not exist or belongs to another user.
    At least one field must be supplied. Nutritional values remain snapshots
    and are expected to be recalculated by the caller when quantity changes.
    """
    user_id = _validate_id(user_id, "user_id")
    entry_id = _validate_id(entry_id, "entry_id")

    values = {}
    if product_name is not None:
        values["product_name"] = _validate_text(product_name, "Nazwa produktu")
    if consumed_on is not None:
        values["consumed_on"] = _validate_date(consumed_on, "Data")
    if quantity is not None:
        values["quantity"] = _validate_number(quantity, "quantity", allow_zero=False)
    if unit is not None:
        values["unit"] = _validate_unit(unit)
    for field_name, value in (
        ("kcal", kcal),
        ("protein_g", protein_g),
        ("fat_g", fat_g),
        ("carbs_g", carbs_g),
    ):
        if value is not None:
            values[field_name] = _validate_number(value, field_name, allow_zero=True)

    if not values:
        raise ValueError("Należy podać co najmniej jedno pole do aktualizacji.")

    assignments = ", ".join(f"{column} = ?" for column in values)
    parameters = list(values.values()) + [entry_id, user_id]

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                f"""
                UPDATE food_entries
                SET {assignments}, updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND user_id = ?
                """,
                parameters,
            )
            return cursor.rowcount > 0


def delete_food_entry(
    user_id: int,
    entry_id: int,
    db_path: Optional[DatabasePath] = None,
) -> bool:
    """Delete a diary entry owned by the user; return whether a row was deleted."""
    user_id = _validate_id(user_id, "user_id")
    entry_id = _validate_id(entry_id, "entry_id")

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                "DELETE FROM food_entries WHERE id = ? AND user_id = ?",
                (entry_id, user_id),
            )
            return cursor.rowcount > 0
