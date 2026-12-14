"""MOD-04 diary, goals and history module."""

from .service import (
    calculate_daily_summary,
    delete_diary_entry,
    get_daily_goals,
    get_diary_entries,
    get_history_summaries,
    save_daily_goals,
    save_diary_entry,
    update_diary_entry,
)
from .view import render_diary_module

__all__ = [
    "render_diary_module",
    "get_diary_entries",
    "save_diary_entry",
    "update_diary_entry",
    "delete_diary_entry",
    "calculate_daily_summary",
    "get_daily_goals",
    "save_daily_goals",
    "get_history_summaries",
]
