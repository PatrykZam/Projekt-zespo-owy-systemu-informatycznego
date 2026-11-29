"""Database layer for CalorieTracker."""

from .db import DB_PATH, get_connection, init_db
from .users import authenticate_user, register_user
from .products import create_product, get_product, list_products, update_product, delete_product
from .entries import create_food_entry, get_food_entry, list_food_entries, update_food_entry, delete_food_entry
from .goals import create_daily_goals, get_daily_goals, update_daily_goals, delete_daily_goals

__all__ = [
    "DB_PATH",
    "get_connection",
    "init_db",
    "register_user",
    "authenticate_user",
    "create_product",
    "get_product",
    "list_products",
    "update_product",
    "delete_product",
    "create_food_entry",
    "get_food_entry",
    "list_food_entries",
    "update_food_entry",
    "delete_food_entry",
    "create_daily_goals",
    "get_daily_goals",
    "update_daily_goals",
    "delete_daily_goals",
]
