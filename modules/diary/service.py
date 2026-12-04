from __future__ import annotations

from datetime import date, timedelta
from typing import Any
from uuid import uuid4

import streamlit as st

# Próba importu funkcji z MOD-03 (jeśli są już gotowe w projekcie).
# Jeśli MOD-03 jeszcze nie ma tych funkcji, moduł użyje bezpiecznego fallbacku w session_state.
try:
    from modules.database import (  # type: ignore
        db_add_diary_entry,
        db_delete_diary_entry,
        db_get_diary_entries,
        db_get_goals,
        db_save_goals,
        db_update_diary_entry,
    )

    HAS_DB_FUNCTIONS = True
except ImportError:
    HAS_DB_FUNCTIONS = False


DEFAULT_GOALS: dict[str, float] = {
    "calories": 2200.0,
    "protein": 140.0,
    "fat": 70.0,
    "carbs": 250.0,
}


def _current_user_key() -> str:
    """Zwraca identyfikator bieżącego użytkownika z sesji (lub 'demo_user' przed pełną integracją)."""
    user = st.session_state.get("user")
    if isinstance(user, dict) and user.get("id") is not None:
        return str(user["id"])
    if st.session_state.get("username"):
        return str(st.session_state["username"])
    return "demo_user"


def _ensure_session_storage() -> None:
    """Inicjalizuje przykładowe dane w session_state w trybie lokalnym/demonstracyjnym."""
    if "mod04_entries" not in st.session_state:
        today_str = date.today().isoformat()
        yesterday_str = (date.today() - timedelta(days=1)).isoformat()
        st.session_state.mod04_entries = {
            "demo_user": [
                {
                    "id": str(uuid4()),
                    "entry_date": today_str,
                    "product_name": "Skyr pitny naturalny",
                    "amount": 300.0,
                    "unit": "ml",
                    "calories": 210.0,
                    "protein": 24.0,
                    "fat": 1.5,
                    "carbs": 27.0,
                },
                {
                    "id": str(uuid4()),
                    "entry_date": today_str,
                    "product_name": "Płatki owsiane górskie",
                    "amount": 80.0,
                    "unit": "g",
                    "calories": 296.0,
                    "protein": 10.4,
                    "fat": 5.6,
                    "carbs": 49.6,
                },
                {
                    "id": str(uuid4()),
                    "entry_date": yesterday_str,
                    "product_name": "Pierś z kurczaka (pieczona)",
                    "amount": 200.0,
                    "unit": "g",
                    "calories": 330.0,
                    "protein": 62.0,
                    "fat": 7.2,
                    "carbs": 0.0,
                },
            ]
        }

    if "mod04_goals" not in st.session_state:
        st.session_state.mod04_goals = {"demo_user": dict(DEFAULT_GOALS)}


def get_diary_entries(target_date: date, user_id: str | None = None) -> list[dict[str, Any]]:
    """Zwraca listę wpisów żywieniowych dla wskazanego dnia i użytkownika."""
    uid = user_id or _current_user_key()
    date_str = target_date.isoformat()

    if HAS_DB_FUNCTIONS:
        try:
            entries = db_get_diary_entries(uid, date_str)
            return list(entries or [])
        except Exception:
            pass

    _ensure_session_storage()
    user_entries = st.session_state.mod04_entries.setdefault(uid, [])
    return [item for item in user_entries if item["entry_date"] == date_str]


def save_diary_entry(
    entry_date: date,
    product_name: str,
    amount: float,
    unit: str,
    calories: float,
    protein: float,
    fat: float,
    carbs: float,
    user_id: str | None = None,
) -> dict[str, Any]:
    """Dodaje nowy wpis do dziennika dla wybranej daty."""
    uid = user_id or _current_user_key()
    record = {
        "id": str(uuid4()),
        "entry_date": entry_date.isoformat(),
        "product_name": product_name.strip(),
        "amount": round(float(amount), 2),
        "unit": unit,
        "calories": round(float(calories), 1),
        "protein": round(float(protein), 1),
        "fat": round(float(fat), 1),
        "carbs": round(float(carbs), 1),
    }

    if HAS_DB_FUNCTIONS:
        try:
            db_add_diary_entry(uid, record)
            return record
        except Exception:
            pass

    _ensure_session_storage()
    st.session_state.mod04_entries.setdefault(uid, []).append(record)
    return record


def update_diary_entry(
    entry_id: str,
    updated_data: dict[str, Any],
    user_id: str | None = None,
) -> bool:
    """Aktualizuje istniejący wpis w dzienniku."""
    uid = user_id or _current_user_key()
    cleaned = {
        "product_name": str(updated_data["product_name"]).strip(),
        "amount": round(float(updated_data["amount"]), 2),
        "unit": str(updated_data["unit"]),
        "calories": round(float(updated_data["calories"]), 1),
        "protein": round(float(updated_data["protein"]), 1),
        "fat": round(float(updated_data["fat"]), 1),
        "carbs": round(float(updated_data["carbs"]), 1),
    }

    if HAS_DB_FUNCTIONS:
        try:
            return bool(db_update_diary_entry(uid, entry_id, cleaned))
        except Exception:
            pass

    _ensure_session_storage()
    user_entries = st.session_state.mod04_entries.setdefault(uid, [])
    for idx, item in enumerate(user_entries):
        if item["id"] == entry_id:
            user_entries[idx] = {**item, **cleaned}
            return True
    return False


def delete_diary_entry(entry_id: str, user_id: str | None = None) -> bool:
    """Usuwa wpis z dziennika."""
    uid = user_id or _current_user_key()

    if HAS_DB_FUNCTIONS:
        try:
            return bool(db_delete_diary_entry(uid, entry_id))
        except Exception:
            pass

    _ensure_session_storage()
    user_entries = st.session_state.mod04_entries.setdefault(uid, [])
    before_count = len(user_entries)
    st.session_state.mod04_entries[uid] = [item for item in user_entries if item["id"] != entry_id]
    return len(st.session_state.mod04_entries[uid]) < before_count


def calculate_daily_summary(entries: list[dict[str, Any]]) -> dict[str, float]:
    """Sumuje kalorie oraz makroskładniki z listy wpisów."""
    return {
        "calories": round(sum(float(e.get("calories", 0.0)) for e in entries), 1),
        "protein": round(sum(float(e.get("protein", 0.0)) for e in entries), 1),
        "fat": round(sum(float(e.get("fat", 0.0)) for e in entries), 1),
        "carbs": round(sum(float(e.get("carbs", 0.0)) for e in entries), 1),
    }


def get_daily_goals(user_id: str | None = None) -> dict[str, float]:
    """Pobiera dzienne cele żywieniowe użytkownika."""
    uid = user_id or _current_user_key()

    if HAS_DB_FUNCTIONS:
        try:
            goals = db_get_goals(uid)
            if goals:
                return {
                    "calories": float(goals.get("calories", DEFAULT_GOALS["calories"])),
                    "protein": float(goals.get("protein", DEFAULT_GOALS["protein"])),
                    "fat": float(goals.get("fat", DEFAULT_GOALS["fat"])),
                    "carbs": float(goals.get("carbs", DEFAULT_GOALS["carbs"])),
                }
        except Exception:
            pass

    _ensure_session_storage()
    return dict(st.session_state.mod04_goals.setdefault(uid, dict(DEFAULT_GOALS)))


def save_daily_goals(goals: dict[str, float], user_id: str | None = None) -> None:
    """Zapisuje dzienne cele żywieniowe użytkownika."""
    uid = user_id or _current_user_key()
    normalized = {
        "calories": round(float(goals["calories"]), 1),
        "protein": round(float(goals["protein"]), 1),
        "fat": round(float(goals["fat"]), 1),
        "carbs": round(float(goals["carbs"]), 1),
    }

    if HAS_DB_FUNCTIONS:
        try:
            db_save_goals(uid, normalized)
            return
        except Exception:
            pass

    _ensure_session_storage()
    st.session_state.mod04_goals[uid] = normalized


def get_history_summaries(days_back: int = 14, user_id: str | None = None) -> list[dict[str, Any]]:
    """Zwraca dzienne podsumowania z ostatnich N dni (od najnowszych)."""
    uid = user_id or _current_user_key()
    _ensure_session_storage()

    today = date.today()
    summaries: list[dict[str, Any]] = []

    for offset in range(days_back):
        d = today - timedelta(days=offset)
        day_entries = get_diary_entries(d, user_id=uid)
        day_sum = calculate_daily_summary(day_entries)
        summaries.append(
            {
                "date": d,
                "date_str": d.isoformat(),
                "entries_count": len(day_entries),
                "calories": day_sum["calories"],
                "protein": day_sum["protein"],
                "fat": day_sum["fat"],
                "carbs": day_sum["carbs"],
            }
        )

    return summaries