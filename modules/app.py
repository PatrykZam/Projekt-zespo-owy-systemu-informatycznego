"""Main Streamlit application for CalorieTracker."""

import streamlit as st

from modules.auth.auth import show_auth_page
from modules.calculator.calculator_ui import show_calculator
from modules.database import init_db
from modules.diary import render_diary_module


st.set_page_config(
    page_title="CalorieTracker",
    page_icon="🥗",
    layout="centered",
)


@st.cache_resource
def initialize_database():
    """Initialize the persistent SQLite database once per app process."""
    init_db()
    return True


def wyloguj():
    """Clear the authenticated user's session."""
    st.session_state["logged_in"] = False
    st.session_state["username"] = None
    st.session_state["user_id"] = None
    st.session_state["show_login"] = False

    # Clear calculator drafts/results when the account changes on this session.
    for key in [key for key in st.session_state if key.startswith("mod02_")]:
        st.session_state.pop(key, None)
    for key in (
        "mod04_selected_date",
        "mod04_editing_entry_id",
        "mod04_use_calculator_result",
    ):
        st.session_state.pop(key, None)
    st.rerun()


def main():
    try:
        initialize_database()
    except Exception as error:
        st.error("Nie udało się uruchomić bazy danych SQLite.")
        st.exception(error)
        st.stop()

    for key, default in (
        ("logged_in", False),
        ("username", None),
        ("user_id", None),
        ("show_login", False),
    ):
        if key not in st.session_state:
            st.session_state[key] = default

    logged_in = bool(st.session_state["logged_in"])

    if not logged_in and st.session_state["show_login"]:
        if st.button("← Wróć do kalkulatora"):
            st.session_state["show_login"] = False
            st.rerun()
        show_auth_page()
        return

    left, right = st.columns([3, 1], vertical_alignment="center")
    with left:
        st.markdown("### 🥗 CalorieTracker")
    with right:
        if logged_in:
            if st.button("Wyloguj się", use_container_width=True):
                wyloguj()
        elif st.button("Zaloguj się", type="primary", use_container_width=True):
            st.session_state["show_login"] = True
            st.rerun()

    if not logged_in:
        st.caption(
            "Tryb gościa — kalkulator jest dostępny bez konta. "
            "Zaloguj się, aby zapisywać produkty, prowadzić dziennik i ustawiać cele."
        )
        show_calculator()
        return

    user_id = st.session_state.get("user_id")
    if user_id is None:
        st.error("Sesja logowania nie zawiera identyfikatora użytkownika. Zaloguj się ponownie.")
        st.session_state["logged_in"] = False
        st.stop()

    with st.sidebar:
        st.write(f'👤 Zalogowano jako: **{st.session_state["username"]}**')
        menu = st.radio(
            "Nawigacja",
            ["🧮 Kalkulator porcji", "📔 Dziennik, cele i historia"],
        )

    if menu == "🧮 Kalkulator porcji":
        show_calculator()
    else:
        render_diary_module(int(user_id))


if __name__ == "__main__":
    main()
