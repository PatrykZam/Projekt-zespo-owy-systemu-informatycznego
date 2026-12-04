from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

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


def _render_goal_progress(label: str, consumed: float, goal: float, unit: str) -> None:
    """Wyświetla pasek postępu oraz informację o spożyciu i pozostałej ilości."""
    safe_goal = goal if goal > 0 else 1.0
    ratio = consumed / safe_goal
    bar_value = min(max(ratio, 0.0), 1.0)
    remaining = round(goal - consumed, 1)

    st.markdown(f"**{label}:** {consumed:.1f} / {goal:.1f} {unit}")
    st.progress(bar_value)

    if remaining >= 0:
        st.caption(f"Pozostało: {remaining:.1f} {unit} ({ratio * 100:.0f}% celu)")
    else:
        st.caption(
            f"Przekroczono cel o {abs(remaining):.1f} {unit} ({ratio * 100:.0f}% celu)"
        )


def _render_add_entry_form(selected_date: date) -> None:
    """DEV-10: Dodawanie produktu (lub wyniku z kalkulatora) do dziennika na wybraną datę."""
    st.subheader("Dodaj wpis do dziennika")

    # Opcjonalne pobranie gotowego wyniku z kalkulatora (jeśli MOD-02 zapisze go w session_state)
    calc_result = st.session_state.get("calculator_result")
    use_calc = False
    if isinstance(calc_result, dict):
        use_calc = st.checkbox(
            f"Wstaw wynik z kalkulatora: {calc_result.get('product_name', 'Produkt')} "
            f"({calc_result.get('calories', 0)} kcal)",
            value=True,
            key="mod04_use_calc_result",
        )

    default_name = str(calc_result.get("product_name", "")) if (use_calc and calc_result) else ""
    default_amount = float(calc_result.get("amount", 100.0)) if (use_calc and calc_result) else 100.0
    default_unit = str(calc_result.get("unit", "g")) if (use_calc and calc_result) else "g"
    if default_unit not in ("g", "kg", "ml", "l"):
        default_unit = "g"
    default_kcal = float(calc_result.get("calories", 0.0)) if (use_calc and calc_result) else 0.0
    default_protein = float(calc_result.get("protein", 0.0)) if (use_calc and calc_result) else 0.0
    default_fat = float(calc_result.get("fat", 0.0)) if (use_calc and calc_result) else 0.0
    default_carbs = float(calc_result.get("carbs", 0.0)) if (use_calc and calc_result) else 0.0

    with st.form("mod04_add_entry_form", clear_on_submit=True):
        col1, col2, col3 = st.columns([3, 1.5, 1])
        with col1:
            product_name = st.text_input("Nazwa produktu", value=default_name, placeholder="np. Skyr pitny")
        with col2:
            amount = st.number_input("Ilość", min_value=0.1, value=max(0.1, default_amount), step=10.0)
        with col3:
            unit = st.selectbox("Jednostka", options=["g", "kg", "ml", "l"], index=["g", "kg", "ml", "l"].index(default_unit))

        col4, col5, col6, col7 = st.columns(4)
        with col4:
            calories = st.number_input("Kalorie (kcal)", min_value=0.0, value=max(0.0, default_kcal), step=10.0)
        with col5:
            protein = st.number_input("Białko (g)", min_value=0.0, value=max(0.0, default_protein), step=1.0)
        with col6:
            fat = st.number_input("Tłuszcze (g)", min_value=0.0, value=max(0.0, default_fat), step=1.0)
        with col7:
            carbs = st.number_input("Węglowodany (g)", min_value=0.0, value=max(0.0, default_carbs), step=1.0)

        submitted = st.form_submit_button("Zapisz w dzienniku", type="primary")
        if submitted:
            if not product_name.strip():
                st.error("Podaj nazwę produktu.")
                return

            save_diary_entry(
                entry_date=selected_date,
                product_name=product_name,
                amount=amount,
                unit=unit,
                calories=calories,
                protein=protein,
                fat=fat,
                carbs=carbs,
            )
            st.success(f"Dodano „{product_name.strip()}” do dnia {selected_date.isoformat()}.")
            st.rerun()


def _render_entries_list(selected_date: date) -> None:
    """DEV-11: Przeglądanie, edytowanie i usuwanie wpisów wybranego dnia."""
    st.subheader(f"Wpisy z dnia {selected_date.isoformat()}")
    entries = get_diary_entries(selected_date)

    if not entries:
        st.info("Brak zapisanych produktów w tym dniu.")
        return

    editing_id = st.session_state.get("mod04_editing_entry_id")

    for entry in entries:
        entry_id = entry["id"]
        with st.container(border=True):
            top_col, act_col1, act_col2 = st.columns([5, 1, 1])
            with top_col:
                st.markdown(
                    f"**{entry['product_name']}** ({entry['amount']} {entry['unit']}) — "
                    f"**{entry['calories']:.1f} kcal** | "
                    f"B: {entry['protein']:.1f} g, "
                    f"T: {entry['fat']:.1f} g, "
                    f"W: {entry['carbs']:.1f} g"
                )
            with act_col1:
                if st.button("Edytuj", key=f"edit_btn_{entry_id}"):
                    st.session_state.mod04_editing_entry_id = entry_id
                    st.rerun()
            with act_col2:
                if st.button("Usuń", key=f"del_btn_{entry_id}"):
                    if delete_diary_entry(entry_id):
                        if st.session_state.get("mod04_editing_entry_id") == entry_id:
                            st.session_state.mod04_editing_entry_id = None
                        st.success("Usunięto wpis.")
                        st.rerun()

            if editing_id == entry_id:
                with st.form(f"edit_form_{entry_id}"):
                    e1, e2, e3 = st.columns([3, 1.5, 1])
                    with e1:
                        new_name = st.text_input("Nazwa", value=entry["product_name"])
                    with e2:
                        new_amount = st.number_input(
                            "Ilość", min_value=0.1, value=max(0.1, float(entry["amount"])), step=10.0
                        )
                    with e3:
                        u_list = ["g", "kg", "ml", "l"]
                        u_idx = u_list.index(entry["unit"]) if entry["unit"] in u_list else 0
                        new_unit = st.selectbox("Jednostka", options=u_list, index=u_idx)

                    m1, m2, m3, m4 = st.columns(4)
                    with m1:
                        new_kcal = st.number_input("Kalorie (kcal)", min_value=0.0, value=float(entry["calories"]), step=10.0)
                    with m2:
                        new_prot = st.number_input("Białko (g)", min_value=0.0, value=float(entry["protein"]), step=1.0)
                    with m3:
                        new_fat = st.number_input("Tłuszcze (g)", min_value=0.0, value=float(entry["fat"]), step=1.0)
                    with m4:
                        new_carbs = st.number_input("Węglowodany (g)", min_value=0.0, value=float(entry["carbs"]), step=1.0)

                    save_col, cancel_col = st.columns(2)
                    with save_col:
                        if st.form_submit_button("Zapisz zmiany"):
                            if not new_name.strip():
                                st.error("Nazwa produktu nie może być pusta.")
                            else:
                                update_diary_entry(
                                    entry_id,
                                    {
                                        "product_name": new_name,
                                        "amount": new_amount,
                                        "unit": new_unit,
                                        "calories": new_kcal,
                                        "protein": new_prot,
                                        "fat": new_fat,
                                        "carbs": new_carbs,
                                    },
                                )
                                st.session_state.mod04_editing_entry_id = None
                                st.success("Zaktualizowano wpis.")
                                st.rerun()
                    with cancel_col:
                        if st.form_submit_button("Anuluj"):
                            st.session_state.mod04_editing_entry_id = None
                            st.rerun()


def _render_goals_and_summary(selected_date: date) -> None:
    """DEV-12: Sumowanie kalorii/makroskładników oraz ustawianie i postęp dziennych celów."""
    entries = get_diary_entries(selected_date)
    summary = calculate_daily_summary(entries)
    goals = get_daily_goals()

    st.subheader("Podsumowanie dnia i cele")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Kalorie", f"{summary['calories']:.0f} kcal")
    m2.metric("Białko", f"{summary['protein']:.1f} g")
    m3.metric("Tłuszcze", f"{summary['fat']:.1f} g")
    m4.metric("Węglowodany", f"{summary['carbs']:.1f} g")

    st.markdown("#### Postęp realizacji celów dziennych")
    _render_goal_progress("Kalorie", summary["calories"], goals["calories"], "kcal")
    _render_goal_progress("Białko", summary["protein"], goals["protein"], "g")
    _render_goal_progress("Tłuszcze", summary["fat"], goals["fat"], "g")
    _render_goal_progress("Węglowodany", summary["carbs"], goals["carbs"], "g")

    with st.expander("Ustaw dzienne cele żywieniowe"):
        with st.form("mod04_goals_form"):
            g_kcal = st.number_input("Cel kalorii (kcal)", min_value=100.0, value=float(goals["calories"]), step=50.0)
            g_prot = st.number_input("Cel białka (g)", min_value=0.0, value=float(goals["protein"]), step=5.0)
            g_fat = st.number_input("Cel tłuszczów (g)", min_value=0.0, value=float(goals["fat"]), step=5.0)
            g_carbs = st.number_input("Cel węglowodanów (g)", min_value=0.0, value=float(goals["carbs"]), step=5.0)

            if st.form_submit_button("Zapisz cele"):
                save_daily_goals(
                    {
                        "calories": g_kcal,
                        "protein": g_prot,
                        "fat": g_fat,
                        "carbs": g_carbs,
                    }
                )
                st.success("Zapisano dzienne cele.")
                st.rerun()


def _render_history_tab() -> None:
    """DEV-13: Prosta historia spożycia z poprzednich dni."""
    st.subheader("Historia poprzednich dni")

    days_range = st.selectbox(
        "Zakres dni wstecz",
        options=[7, 14, 30],
        index=1,
        key="mod04_history_range",
    )

    history = get_history_summaries(days_back=int(days_range))
    rows = [
        {
            "Data": row["date_str"],
            "Liczba wpisów": row["entries_count"],
            "Kalorie (kcal)": row["calories"],
            "Białko (g)": row["protein"],
            "Tłuszcze (g)": row["fat"],
            "Węglowodany (g)": row["carbs"],
        }
        for row in history
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)

    st.caption("Wybierz dzień, aby szybko przejść do jego podglądu:")
    quick_cols = st.columns(min(5, len(history)))
    for idx, row in enumerate(history[:5]):
        with quick_cols[idx]:
            label = "Dzisiaj" if row["date"] == date.today() else row["date_str"][5:]
            if st.button(label, key=f"hist_jump_{row['date_str']}"):
                st.session_state.mod04_selected_date = row["date"]
                st.rerun()


def render_diary_module() -> None:
    """Główna funkcja renderująca moduł MOD-04 w aplikacji Streamlit."""
    st.header("Dziennik żywieniowy, cele i historia")

    if "mod04_selected_date" not in st.session_state:
        st.session_state.mod04_selected_date = date.today()

    selected_date = st.date_input(
        "Wybierz datę dziennika",
        value=st.session_state.mod04_selected_date,
        max_value=date.today() + timedelta(days=365),
        key="mod04_date_picker",
    )
    st.session_state.mod04_selected_date = selected_date

    tab_diary, tab_goals, tab_history = st.tabs(
        ["Dziennik", "Cele dzienne", "Historia"]
    )

    with tab_diary:
        _render_add_entry_form(selected_date)
        st.divider()
        _render_entries_list(selected_date)

    with tab_goals:
        _render_goals_and_summary(selected_date)

    with tab_history:
        _render_history_tab()