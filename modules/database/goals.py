"""CRUD operations for per-user daily nutritional goals."""

import math
import sqlite3
from contextlib import closing
from typing import Optional

from .db import DatabasePath, get_connection


_GOAL_FIELDS = ("calories", "protein_g", "fat_g", "carbs_g")


def _validate_user_id(user_id: int) -> int:
    """Validate a positive integer user identifier."""
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("user_id musi być dodatnią liczbą całkowitą.")
    return user_id


def _validate_goal(value: float, field_name: str) -> float:
    """Validate a finite, non-negative goal value."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Wartość celu '{field_name}' musi być liczbą.")
    numeric_value = float(value)
    if not math.isfinite(numeric_value) or numeric_value < 0:
        raise ValueError(f"Wartość celu '{field_name}' musi być skończoną liczbą nieujemną.")
    return numeric_value


def _goal_to_dict(row: sqlite3.Row) -> dict:
    """Convert a daily goal row into a plain dictionary."""
    return {
        "id": int(row["id"]),
        "user_id": int(row["user_id"]),
        "calories": float(row["calories"]),
        "protein_g": float(row["protein_g"]),
        "fat_g": float(row["fat_g"]),
        "carbs_g": float(row["carbs_g"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_daily_goals(
    user_id: int,
    calories: float,
    protein_g: float,
    fat_g: float,
    carbs_g: float,
    db_path: Optional[DatabasePath] = None,
) -> int:
    """Create one daily goal set for a user and return its ID.

    A user may have only one daily goal set. Use update_daily_goals() to change
    an existing set. The database must have been initialized with init_db().
    Raises ValueError when that user already has a goal set.
    """
    user_id = _validate_user_id(user_id)
    values = (
        _validate_goal(calories, "calories"),
        _validate_goal(protein_g, "protein_g"),
        _validate_goal(fat_g, "fat_g"),
        _validate_goal(carbs_g, "carbs_g"),
    )

    try:
        with closing(get_connection(db_path)) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    INSERT INTO daily_goals (
                        user_id, calories, protein_g, fat_g, carbs_g
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (user_id, *values),
                )
                return int(cursor.lastrowid)
    except sqlite3.IntegrityError as error:
        if "UNIQUE constraint failed: daily_goals.user_id" in str(error):
            raise ValueError("Użytkownik ma już ustawione dzienne cele.") from error
        raise


def get_daily_goals(
    user_id: int,
    db_path: Optional[DatabasePath] = None,
) -> Optional[dict]:
    """Return the user's daily goals, or None when no goals are configured."""
    user_id = _validate_user_id(user_id)

    with closing(get_connection(db_path)) as connection:
        row = connection.execute(
            "SELECT * FROM daily_goals WHERE user_id = ?",
            (user_id,),
        ).fetchone()

    return _goal_to_dict(row) if row is not None else None


def update_daily_goals(
    user_id: int,
    *,
    calories: Optional[float] = None,
    protein_g: Optional[float] = None,
    fat_g: Optional[float] = None,
    carbs_g: Optional[float] = None,
    db_path: Optional[DatabasePath] = None,
) -> bool:
    """Update supplied goal values for the user.

    Returns False when the user has no goal set. At least one value must be
    supplied. Zero is a valid goal value; None means leave the field unchanged.
    """
    user_id = _validate_user_id(user_id)
    values = {}
    for field_name, value in (
        ("calories", calories),
        ("protein_g", protein_g),
        ("fat_g", fat_g),
        ("carbs_g", carbs_g),
    ):
        if value is not None:
            values[field_name] = _validate_goal(value, field_name)

    if not values:
        raise ValueError("Należy podać co najmniej jedną wartość celu do aktualizacji.")

    assignments = ", ".join(f"{field_name} = ?" for field_name in values)
    parameters = list(values.values()) + [user_id]

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                f"""
                UPDATE daily_goals
                SET {assignments}, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
                """,
                parameters,
            )
            return cursor.rowcount > 0


def delete_daily_goals(
    user_id: int,
    db_path: Optional[DatabasePath] = None,
) -> bool:
    """Delete the user's daily goal set; return whether a row was deleted."""
    user_id = _validate_user_id(user_id)

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                "DELETE FROM daily_goals WHERE user_id = ?",
                (user_id,),
            )
            return cursor.rowcount > 0
