"""Main Streamlit application for CalorieTracker."""
from collections import defaultdict
from datetime import date

import streamlit as st

from modules.auth.auth import show_auth_page
from modules.calculator.calculator_ui import show_calculator
from modules.database import (
    create_daily_goals,
    delete_food_entry,
    get_daily_goals,
    init_db,
    list_food_entries,
    update_daily_goals,
)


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
    st.rerun()


def show_diary_page():
    """Show entries saved from the calculator, scoped to the logged-in user."""
    user_id = int(st.session_state["user_id"])
    st.header("📔 Twój dziennik żywieniowy")
    selected_date = st.date_input("Data", value=date.today(), key="diary_selected_date")
    entries = list_food_entries(user_id, consumed_on=selected_date.isoformat())

    if not entries:
        st.info("Nie masz jeszcze zapisanych produktów dla tego dnia. Dodaj produkt w kalkulatorze.")
        return

    totals = {
        "kcal": sum(entry["kcal"] for entry in entries),
        "protein_g": sum(entry["protein_g"] for entry in entries),
        "fat_g": sum(entry["fat_g"] for entry in entries),
        "carbs_g": sum(entry["carbs_g"] for entry in entries),
    }

    st.subheader("Podsumowanie dnia")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Kalorie", f'{totals["kcal"]:.0f} kcal')
    c2.metric("Białko", f'{totals["protein_g"]:.1f} g')
    c3.metric("Tłuszcze", f'{totals["fat_g"]:.1f} g')
    c4.metric("Węglowodany", f'{totals["carbs_g"]:.1f} g')
    st.divider()

    st.subheader("Zapisane produkty")
    for entry in entries:
        with st.container(border=True):
            left, right = st.columns([4, 1])
            with left:
                st.markdown(f'**{entry["product_name"]}**')
                st.caption(
                    f'{entry["quantity"]:g} {entry["unit"]} · '
                    f'{entry["kcal"]:.0f} kcal · '
                    f'B: {entry["protein_g"]:.1f} g · '
                    f'T: {entry["fat_g"]:.1f} g · '
                    f'W: {entry["carbs_g"]:.1f} g'
                )
            with right:
                if st.button("Usuń", key=f'delete_entry_{entry["id"]}'):
                    delete_food_entry(user_id, entry["id"])
                    st.success("Wpis został usunięty.")
                    st.rerun()


def show_goals_page():
    """Create/update daily targets and show progress plus recent history."""
    user_id = int(st.session_state["user_id"])
    st.header("🎯 Cele i historia")
    goals = get_daily_goals(user_id)

    st.subheader("Twoje dzienne cele")
    with st.form("daily_goals_form"):
        calories = st.number_input(
            "Kalorie (kcal)", min_value=0.0, step=50.0,
            value=float(goals["calories"]) if goals else 2000.0,
        )
        col1, col2, col3 = st.columns(3)
        with col1:
            protein = st.number_input(
                "Białko (g)", min_value=0.0, step=5.0,
                value=float(goals["protein_g"]) if goals else 120.0,
            )
        with col2:
            fat = st.number_input(
                "Tłuszcze (g)", min_value=0.0, step=5.0,
                value=float(goals["fat_g"]) if goals else 70.0,
            )
        with col3:
            carbs = st.number_input(
                "Węglowodany (g)", min_value=0.0, step=5.0,
                value=float(goals["carbs_g"]) if goals else 220.0,
            )
        submitted = st.form_submit_button("Zapisz cele", type="primary")

    if submitted:
        if goals:
            update_daily_goals(
                user_id, calories=calories, protein_g=protein,
                fat_g=fat, carbs_g=carbs,
            )
        else:
            create_daily_goals(
                user_id, calories, protein, fat, carbs,
            )
        st.success("Cele zostały zapisane w bazie danych.")
        st.rerun()

    st.divider()
    st.subheader("Dzisiejszy postęp")
    todays_entries = list_food_entries(user_id, consumed_on=date.today().isoformat())
    totals = {
        "kcal": sum(entry["kcal"] for entry in todays_entries),
        "protein_g": sum(entry["protein_g"] for entry in todays_entries),
        "fat_g": sum(entry["fat_g"] for entry in todays_entries),
        "carbs_g": sum(entry["carbs_g"] for entry in todays_entries),
    }

    if goals:
        metrics = [
            ("Kalorie", "kcal", "calories", "kcal"),
            ("Białko", "protein_g", "protein_g", "g"),
            ("Tłuszcze", "fat_g", "fat_g", "g"),
            ("Węglowodany", "carbs_g", "carbs_g", "g"),
        ]
        for label, consumed_key, goal_key, unit in metrics:
            consumed = totals[consumed_key]
            target = goals[goal_key]
            st.write(f"**{label}:** {consumed:.1f} / {target:.1f} {unit}")
            if target > 0:
                st.progress(min(consumed / target, 1.0))
            else:
                st.caption("Dla tego składnika nie ustawiono dodatniego celu.")
    else:
        st.info("Ustaw cele powyżej, aby zobaczyć postęp.")

    st.divider()
    st.subheader("Ostatnia historia")
    all_entries = list_food_entries(user_id)
    by_day = defaultdict(lambda: {"kcal": 0.0, "protein_g": 0.0, "fat_g": 0.0, "carbs_g": 0.0, "items": 0})
    for entry in all_entries:
        day = by_day[entry["consumed_on"]]
        for field in ("kcal", "protein_g", "fat_g", "carbs_g"):
            day[field] += entry[field]
        day["items"] += 1

    history = [
        {
            "Data": day,
            "Produkty": values["items"],
            "Kalorie (kcal)": round(values["kcal"], 1),
            "Białko (g)": round(values["protein_g"], 1),
            "Tłuszcze (g)": round(values["fat_g"], 1),
            "Węglowodany (g)": round(values["carbs_g"], 1),
        }
        for day, values in sorted(by_day.items(), reverse=True)[:14]
    ]
    if history:
        st.dataframe(history, use_container_width=True, hide_index=True)
    else:
        st.info("Historia pojawi się po zapisaniu pierwszego produktu.")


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

    with st.sidebar:
        st.write(f'👤 Zalogowano jako: **{st.session_state["username"]}**')
        menu = st.radio(
            "Nawigacja",
            ["🧮 Kalkulator porcji", "📔 Dziennik żywieniowy", "🎯 Cele i historia"],
        )

    if menu == "🧮 Kalkulator porcji":
        show_calculator()
    elif menu == "📔 Dziennik żywieniowy":
        show_diary_page()
    else:
        show_goals_page()


if __name__ == "__main__":
    main()
