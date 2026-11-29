"""Database layer for CalorieTracker."""

from .db import DB_PATH, get_connection, init_db
from .users import authenticate_user, register_user
from .products import create_product, get_product, list_products, update_product, delete_product
from .entries import create_food_entry, get_food_entry, list_food_entries, update_food_entry, delete_food_entry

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
]
