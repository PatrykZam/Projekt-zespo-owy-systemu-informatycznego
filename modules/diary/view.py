from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

import streamlit as st

from modules.calculator.calculator_logic import przelicz_wartosci, validate_nutrition_values
from modules.database import list_products
from modules.ui_style import page_heading, progress_ring, macro_bars

from .service import (
    calculate_daily_summary,
    delete_diary_entry,
    get_daily_goals,
    get_diary_entries,
    get_daily_goal_warnings,
    get_history_summaries,
    save_calculator_entry,
    save_daily_goals,
    save_diary_entry,
    update_diary_entry,
)


def _calculator_result() -> dict[str, Any] | None:
    """Adapt the complete MOD-02 result, including nutrition per 100 g/ml."""
    result = st.session_state.get("mod02_wynik")
    if not isinstance(result, dict):
        return None

    required = (
        "nazwa", "ilosc", "jednostka", "podstawa",
        "kcal", "bialko", "tluszcze", "weglowodany",
        "wartosci_na_100",
    )
    if any(key not in result for key in required):
        return None
    if not isinstance(result["wartosci_na_100"], dict):
        return None

    unit = str(result["jednostka"])
    if unit not in ("g", "kg", "ml", "l"):
        return None

    if result["podstawa"] not in ("100 g", "100 ml"):
        return None
    reference_unit = "g" if result["podstawa"] == "100 g" else "ml"
    nutrition = result["wartosci_na_100"]
    nutrition_keys = ("kcal", "bialko", "tluszcze", "weglowodany")
    if any(key not in nutrition for key in nutrition_keys):
        return None

    return {
        "product_name": str(result["nazwa"]),
        "amount": float(result["ilosc"]),
        "unit": unit,
        "calories": float(result["kcal"]),
        "protein": float(result["bialko"]),
        "fat": float(result["tluszcze"]),
        "carbs": float(result["weglowodany"]),
        "reference_unit": reference_unit,
        "nutrition_per_100": {
            "kcal": float(nutrition["kcal"]),
            "protein_g": float(nutrition["bialko"]),
            "fat_g": float(nutrition["tluszcze"]),
            "carbs_g": float(nutrition["weglowodany"]),
        },
    }

def _calculator_save_signature(result: dict[str, Any], selected_date: date, user_id: int) -> tuple:
    """Use the same signature as MOD-02 to avoid saving an already-saved portion twice."""
    return (
        result["product_name"],
        result["amount"],
        result["unit"],
        result["calories"],
        result["protein"],
        result["fat"],
        result["carbs"],
        selected_date.isoformat(),
        user_id,
    )



_PENDING_GOAL_WARNING_KEY = "mod04_pending_goal_warning"


def _commit_pending_diary_action(pending: dict[str, Any]) -> str:
    """Persist an add/edit action only after any required warning confirmation."""
    selected_date = date.fromisoformat(pending["selected_date"])
    user_id = int(pending["user_id"])
    kind = pending["kind"]
    data = pending["data"]

    if kind in ("quick_add", "manual_add"):
        saved = save_diary_entry(
            entry_date=selected_date,
            user_id=user_id,
            **data,
        )
        if kind == "manual_add":
            st.session_state["mod04_clear_manual_form"] = True
        return f'Dodano „{saved["product_name"]}” do dnia {selected_date.isoformat()}.'

    if kind == "calculator_transfer":
        result = data["result"]
        saved = save_calculator_entry(
            result=result,
            entry_date=selected_date,
            user_id=user_id,
        )
        signature = _calculator_save_signature(result, selected_date, user_id)
        st.session_state["mod02_saved_signature"] = signature
        st.session_state["mod02_saved_entry_id"] = saved["id"]
        st.session_state.pop("mod02_pending_goal_warning", None)
        return f'Dodano „{result["product_name"]}” do dnia {selected_date.isoformat()}.'

    if kind == "edit":
        updated = update_diary_entry(
            int(pending["entry_id"]),
            data,
            user_id,
        )
        if not updated:
            raise RuntimeError("Wpis nie istnieje lub nie należy do tego użytkownika.")
        st.session_state["mod04_editing_entry_id"] = None
        return "Zaktualizowano wpis w dzienniku."

    raise ValueError("Nieznany rodzaj operacji w dzienniku.")


def _queue_or_save_diary_action(
    kind: str,
    data: dict[str, Any],
    selected_date: date,
    user_id: int,
    *,
    exclude_entry_id: int | None = None,
) -> None:
    """Show a confirmation step only when the projected daily goals exceed tolerance."""
    nutrient_data = data["result"] if kind == "calculator_transfer" else data
    proposed_values = {
        "calories": float(nutrient_data["calories"]),
        "protein": float(nutrient_data["protein"]),
        "fat": float(nutrient_data["fat"]),
        "carbs": float(nutrient_data["carbs"]),
    }
    warnings = get_daily_goal_warnings(
        selected_date,
        proposed_values,
        user_id,
        exclude_entry_id=exclude_entry_id,
    )
    pending = {
        "kind": kind,
        "data": data,
        "selected_date": selected_date.isoformat(),
        "user_id": int(user_id),
        "warnings": warnings,
        "entry_id": exclude_entry_id,
    }

    if warnings:
        st.session_state[_PENDING_GOAL_WARNING_KEY] = pending
        st.rerun()

    try:
        message = _commit_pending_diary_action(pending)
        st.success(message)
        st.rerun()
    except (ValueError, sqlite3.Error, RuntimeError) as error:
        st.error(f"Nie udało się zapisać wpisu: {error}")


def _render_pending_goal_warning(selected_date: date, user_id: int) -> None:
    """Render the pending confirmation before any diary entry controls."""
    pending = st.session_state.get(_PENDING_GOAL_WARNING_KEY)
    if not pending:
        return

    if (
        pending.get("selected_date") != selected_date.isoformat()
        or int(pending.get("user_id", -1)) != int(user_id)
    ):
        st.session_state.pop(_PENDING_GOAL_WARNING_KEY, None)
        return

    nutrient_data = (
        pending["data"]["result"]
        if pending["kind"] == "calculator_transfer"
        else pending["data"]
    )
    try:
        refreshed_warnings = get_daily_goal_warnings(
            selected_date,
            {
                "calories": float(nutrient_data["calories"]),
                "protein": float(nutrient_data["protein"]),
                "fat": float(nutrient_data["fat"]),
                "carbs": float(nutrient_data["carbs"]),
            },
            user_id,
            exclude_entry_id=pending.get("entry_id"),
        )
    except (ValueError, sqlite3.Error) as error:
        st.error(f"Nie udało się ponownie sprawdzić celów dziennych: {error}")
        st.stop()

    if not refreshed_warnings:
        if pending["kind"] in ("manual_add", "calculator_transfer"):
            st.session_state["mod04_expand_entry_form"] = True
        st.session_state.pop(_PENDING_GOAL_WARNING_KEY, None)
        st.info(
            "Aktualny bilans nie wymaga już potwierdzenia. "
            "Możesz ponownie wybrać zapisanie porcji."
        )
        return

    pending["warnings"] = refreshed_warnings
    st.session_state[_PENDING_GOAL_WARNING_KEY] = pending

    st.warning(
        "Dodanie lub zmiana tej porcji spowoduje przekroczenie ustalonych "
        "progów dziennych:"
    )
    for item in pending["warnings"]:
        st.markdown(
            f'**{item["label"]}:** {item["projected"]:.1f} / '
            f'{item["goal"]:.1f} {item["unit"]} — przekroczenie o '
            f'{item["excess"]:.1f} {item["unit"]}.'
        )
    st.caption(
        "To informacja, a nie blokada. Możesz zapisać produkt mimo ostrzeżenia "
        "albo wrócić do edycji porcji."
    )
    confirm_col, cancel_col = st.columns(2)
    with confirm_col:
        confirm = st.button(
            "Dodaj mimo ostrzeżenia" if pending["kind"] != "edit" else "Zapisz mimo ostrzeżenia",
            type="primary",
            use_container_width=True,
            key="mod04_confirm_goal_warning",
        )
    with cancel_col:
        cancel = st.button(
            "Wróć do edycji",
            use_container_width=True,
            key="mod04_cancel_goal_warning",
        )

    if confirm:
        try:
            message = _commit_pending_diary_action(pending)
            st.session_state.pop(_PENDING_GOAL_WARNING_KEY, None)
            st.success(message)
            st.rerun()
        except (ValueError, sqlite3.Error, RuntimeError) as error:
            st.error(f"Nie udało się zapisać wpisu: {error}")
    elif cancel:
        if pending["kind"] in ("manual_add", "calculator_transfer"):
            st.session_state["mod04_expand_entry_form"] = True
        st.session_state.pop(_PENDING_GOAL_WARNING_KEY, None)
        st.rerun()

    st.stop()


def _render_goal_progress(label: str, consumed: float, goal: float, unit: str) -> None:
    safe_goal = goal if goal > 0 else 1.0
    ratio = consumed / safe_goal
    remaining = round(goal - consumed, 1)

    st.markdown(f"**{label}:** {consumed:.1f} / {goal:.1f} {unit}")
    st.progress(min(max(ratio, 0.0), 1.0))

    if remaining >= 0:
        st.caption(f"Pozostało: {remaining:.1f} {unit} ({ratio * 100:.0f}% celu)")
    else:
        st.caption(f"Przekroczono cel o {abs(remaining):.1f} {unit} ({ratio * 100:.0f}% celu)")


def _render_quick_add(selected_date: date, user_id: int) -> None:
    """Dodaj znany produkt za pomoca dwoch pol, bez przepisywania makro."""
    st.markdown("#### Dodaj z zapisanych produktów")
    try:
        products = list_products(user_id)
    except (ValueError, sqlite3.Error) as error:
        st.error(f"Nie udało się odczytać produktów: {error}")
        return

    search_query = st.text_input(
        "Wyszukaj produkt",
        value="",
        placeholder="Wpisz nazwę produktu...",
        key="mod04_product_search",
    )

    if not products:
        st.caption(
            "Brak produktów w katalogu. Dodaj produkt w kalkulatorze "
            "albo skorzystaj z ręcznego formularza poniżej."
        )
        return

    query_text = search_query.strip().casefold()
    filtered_products = (
        [p for p in products if query_text in str(p.get("name", "")).casefold()]
        if query_text
        else products
    )
    if not filtered_products:
        st.caption("Brak produktów pasujących do wyszukiwania.")
        filtered_products = products

    by_id = {int(p["id"]): p for p in filtered_products}
    product_id = st.selectbox(
        "Wybierz zapisany produkt",
        options=list(by_id),
        format_func=lambda i: f'{by_id[i]["name"]} · na 100 {by_id[i]["reference_unit"]}',
        key="mod04_quick_product",
    )
    product = by_id[product_id]
    ref = product["reference_unit"]
    try:
        product_validation = validate_nutrition_values(
            product["kcal_per_100"],
            product["protein_g_per_100"],
            product["fat_g_per_100"],
            product["carbs_g_per_100"],
            ref,
        )
    except ValueError as error:
        st.error(f"Nie można użyć tego produktu: {error}")
        return
    if product_validation["energy_warning"]:
        st.warning(
            "Wartości energetyczne tego produktu mogą być niespójne: "
            f"{product['kcal_per_100']:.1f} kcal / 100 {ref} z katalogu, "
            f"szacunek 4–4–9: {product_validation['estimated_kcal']:.1f} kcal. "
            "Sprawdź etykietę. Ostrzeżenie nie blokuje dodania porcji."
        )
    unit = st.selectbox(
        "Jednostka porcji",
        ["g", "kg"] if ref == "g" else ["ml", "l"],
        key="mod04_quick_unit",
    )
    with st.form("mod04_quick_add_form"):
        amount = st.number_input(
            f"Ilość ({unit})", min_value=0.01,
            value=100.0 if unit in ("g", "ml") else 0.1,
            step=0.1, format="%.2f", key=f"mod04_quick_amount_{unit}",
        )
        submitted = st.form_submit_button(
            "＋ Dodaj do dziennika", type="primary", use_container_width=True,
        )
    if submitted:
        try:
            calculated = przelicz_wartosci(
                product["kcal_per_100"],
                product["protein_g_per_100"],
                product["fat_g_per_100"],
                product["carbs_g_per_100"],
                amount, unit,
            )
            _queue_or_save_diary_action(
                "quick_add",
                {
                    "product_name": product["name"],
                    "amount": amount,
                    "unit": unit,
                    "calories": calculated["kcal"],
                    "protein": calculated["bialko"],
                    "fat": calculated["tluszcze"],
                    "carbs": calculated["weglowodany"],
                    "product_id": int(product_id),
                },
                selected_date,
                user_id,
            )
        except (ValueError, sqlite3.Error) as error:
            st.error(f"Nie udało się dodać produktu: {error}")


def _render_add_entry_form(selected_date: date, user_id: int) -> None:
    if st.session_state.pop("mod04_clear_manual_form", False):
        for key in (
            "mod04_product_name_manual",
            "mod04_amount_manual",
            "mod04_unit_manual",
            "mod04_calories_manual",
            "mod04_protein_manual",
            "mod04_fat_manual",
            "mod04_carbs_manual",
        ):
            st.session_state.pop(key, None)

    st.subheader("Dodaj wpis do dziennika")

    calculator_result = _calculator_result()
    if calculator_result:
        try:
            calculator_validation = validate_nutrition_values(
                calculator_result["nutrition_per_100"]["kcal"],
                calculator_result["nutrition_per_100"]["protein_g"],
                calculator_result["nutrition_per_100"]["fat_g"],
                calculator_result["nutrition_per_100"]["carbs_g"],
                calculator_result["reference_unit"],
            )
        except ValueError as error:
            st.error(
                "Wynik kalkulatora zawiera wartości, których nie można przenieść "
                f"do dziennika: {error}"
            )
            calculator_result = None
        else:
            if calculator_validation["energy_warning"]:
                st.warning(
                    "Wynik kalkulatora ma podejrzaną różnicę między kaloriami "
                    "z etykiety a szacunkiem 4–4–9: "
                    f"{calculator_validation['estimated_kcal']:.1f} kcal / 100 "
                    f"{calculator_result['reference_unit']} wobec "
                    f"{calculator_result['nutrition_per_100']['kcal']:.1f} kcal. "
                    "Sprawdź etykietę. Możesz jednak kontynuować zapis."
                )

    calculator_signature = (
        _calculator_save_signature(calculator_result, selected_date, user_id)
        if calculator_result
        else None
    )
    already_saved = (
        calculator_signature is not None
        and st.session_state.get("mod02_saved_signature") == calculator_signature
    )
    if already_saved:
        st.success("Ta porcja została już zapisana w dzienniku. Możesz dodać osobny wpis ręcznie.")

    use_calc = False
    if calculator_result and not already_saved:
        st.info("Wykryto ostatni wynik MOD-02. Możesz przenieść go do dziennika bez ponownego wpisywania wartości.")
        use_calc = st.checkbox(
            f'Użyj wyniku kalkulatora: {calculator_result["product_name"]} '
            f'({calculator_result["calories"]:.1f} kcal)',
            value=True,
            key=f"mod04_use_calculator_result_{abs(hash(calculator_signature))}",
        )

    defaults = calculator_result if use_calc and calculator_result else {
        "product_name": "",
        "amount": 100.0,
        "unit": "g",
        "calories": 0.0,
        "protein": 0.0,
        "fat": 0.0,
        "carbs": 0.0,
    }
    suffix = (
        f"calculator_{abs(hash(calculator_signature))}"
        if use_calc and calculator_result
        else "manual"
    )
    if use_calc and calculator_result:
        units = ["g", "kg"] if calculator_result["reference_unit"] == "g" else ["ml", "l"]
    else:
        units = ["g", "kg", "ml", "l"]
    unit_index = units.index(defaults["unit"]) if defaults["unit"] in units else 0

    with st.form(f"mod04_add_entry_form_{suffix}"):
        col1, col2, col3 = st.columns([3, 1.5, 1])
        with col1:
            product_name = st.text_input(
                "Nazwa produktu",
                value=defaults["product_name"],
                key=f"mod04_product_name_{suffix}",
                placeholder="np. Skyr pitny",
                disabled=use_calc,
            )
        with col2:
            amount = st.number_input(
                "Ilość",
                min_value=0.1,
                value=max(0.1, float(defaults["amount"])),
                step=10.0,
                key=f"mod04_amount_{suffix}",
                disabled=use_calc,
            )
        with col3:
            unit = st.selectbox(
                "Jednostka",
                options=units,
                index=unit_index,
                key=f"mod04_unit_{suffix}",
                disabled=use_calc,
            )

        col4, col5, col6, col7 = st.columns(4)
        with col4:
            calories = st.number_input(
                "Kalorie (kcal)", min_value=0.0,
                value=max(0.0, float(defaults["calories"])), step=10.0,
                key=f"mod04_calories_{suffix}",
                disabled=use_calc,
            )
        with col5:
            protein = st.number_input(
                "Białko (g)", min_value=0.0,
                value=max(0.0, float(defaults["protein"])), step=1.0,
                key=f"mod04_protein_{suffix}",
                disabled=use_calc,
            )
        with col6:
            fat = st.number_input(
                "Tłuszcze (g)", min_value=0.0,
                value=max(0.0, float(defaults["fat"])), step=1.0,
                key=f"mod04_fat_{suffix}",
                disabled=use_calc,
            )
        with col7:
            carbs = st.number_input(
                "Węglowodany (g)", min_value=0.0,
                value=max(0.0, float(defaults["carbs"])), step=1.0,
                key=f"mod04_carbs_{suffix}",
                disabled=use_calc,
            )

        submitted = st.form_submit_button("Zapisz w dzienniku", type="primary")
        if submitted:
            if not product_name.strip():
                st.error("Podaj nazwę produktu.")
                return

            try:
                if use_calc and calculator_result:
                    result_to_save = {
                        **calculator_result,
                        "product_name": product_name.strip(),
                        "amount": amount,
                        "unit": unit,
                        "calories": calories,
                        "protein": protein,
                        "fat": fat,
                        "carbs": carbs,
                    }
                    _queue_or_save_diary_action(
                        "calculator_transfer",
                        {"result": result_to_save},
                        selected_date,
                        user_id,
                    )
                else:
                    _queue_or_save_diary_action(
                        "manual_add",
                        {
                            "product_name": product_name.strip(),
                            "amount": amount,
                            "unit": unit,
                            "calories": calories,
                            "protein": protein,
                            "fat": fat,
                            "carbs": carbs,
                        },
                        selected_date,
                        user_id,
                    )
            except (ValueError, sqlite3.Error, RuntimeError) as error:
                st.error(f"Nie udało się zapisać wpisu w bazie danych: {error}")


def _render_entries_list(selected_date: date, user_id: int) -> None:
    st.subheader(f"Wpisy z dnia {selected_date.isoformat()}")
    try:
        entries = get_diary_entries(selected_date, user_id)
    except (ValueError, sqlite3.Error) as error:
        st.error(f"Nie udało się odczytać dziennika z bazy danych: {error}")
        return

    if not entries:
        st.info("Brak zapisanych produktów w tym dniu.")
        return

    editing_id = st.session_state.get("mod04_editing_entry_id")
    for entry in entries:
        entry_id = int(entry["id"])
        with st.container(border=True):
            top_col, edit_col, delete_col = st.columns([5, 1, 1])
            with top_col:
                st.markdown(
                    f'**{entry["product_name"]}** ({entry["amount"]:g} {entry["unit"]}) — '
                    f'**{entry["calories"]:.1f} kcal** | '
                    f'B: {entry["protein"]:.1f} g, '
                    f'T: {entry["fat"]:.1f} g, '
                    f'W: {entry["carbs"]:.1f} g'
                )
            with edit_col:
                if st.button("Edytuj", key=f"mod04_edit_{entry_id}"):
                    st.session_state["mod04_editing_entry_id"] = entry_id
                    st.rerun()
            with delete_col:
                if st.button("Usuń", key=f"mod04_delete_{entry_id}"):
                    try:
                        deleted = delete_diary_entry(entry_id, user_id)
                        if deleted:
                            if st.session_state.get("mod04_editing_entry_id") == entry_id:
                                st.session_state["mod04_editing_entry_id"] = None
                            st.success("Usunięto wpis z bazy danych.")
                            st.rerun()
                        else:
                            st.warning("Wpis nie istnieje lub nie należy do tego użytkownika.")
                    except (ValueError, sqlite3.Error) as error:
                        st.error(f"Nie udało się usunąć wpisu: {error}")

            if editing_id == entry_id:
                with st.form(f"mod04_edit_form_{entry_id}"):
                    col1, col2, col3 = st.columns([3, 1.5, 1])
                    with col1:
                        new_name = st.text_input("Nazwa", value=entry["product_name"])
                    with col2:
                        new_amount = st.number_input(
                            "Ilość", min_value=0.1,
                            value=max(0.1, float(entry["amount"])), step=10.0,
                        )
                    with col3:
                        unit_options = ["g", "kg", "ml", "l"]
                        unit_index = unit_options.index(entry["unit"]) if entry["unit"] in unit_options else 0
                        new_unit = st.selectbox("Jednostka", options=unit_options, index=unit_index)

                    m1, m2, m3, m4 = st.columns(4)
                    with m1:
                        new_kcal = st.number_input(
                            "Kalorie (kcal)", min_value=0.0,
                            value=float(entry["calories"]), step=10.0,
                        )
                    with m2:
                        new_protein = st.number_input(
                            "Białko (g)", min_value=0.0,
                            value=float(entry["protein"]), step=1.0,
                        )
                    with m3:
                        new_fat = st.number_input(
                            "Tłuszcze (g)", min_value=0.0,
                            value=float(entry["fat"]), step=1.0,
                        )
                    with m4:
                        new_carbs = st.number_input(
                            "Węglowodany (g)", min_value=0.0,
                            value=float(entry["carbs"]), step=1.0,
                        )

                    save_col, cancel_col = st.columns(2)
                    with save_col:
                        if st.form_submit_button("Zapisz zmiany"):
                            if not new_name.strip():
                                st.error("Nazwa produktu nie może być pusta.")
                            else:
                                try:
                                    _queue_or_save_diary_action(
                                        "edit",
                                        {
                                            "product_name": new_name,
                                            "amount": new_amount,
                                            "unit": new_unit,
                                            "calories": new_kcal,
                                            "protein": new_protein,
                                            "fat": new_fat,
                                            "carbs": new_carbs,
                                        },
                                        date.fromisoformat(entry["entry_date"]),
                                        user_id,
                                        exclude_entry_id=entry_id,
                                    )
                                except (ValueError, sqlite3.Error) as error:
                                    st.error(f"Nie udało się zaktualizować wpisu: {error}")
                    with cancel_col:
                        if st.form_submit_button("Anuluj"):
                            st.session_state["mod04_editing_entry_id"] = None
                            st.rerun()


def _render_goals_and_summary(selected_date: date, user_id: int) -> None:
    try:
        entries = get_diary_entries(selected_date, user_id)
        goals = get_daily_goals(user_id)
    except (ValueError, sqlite3.Error) as error:
        st.error(f"Nie udało się odczytać celów lub dziennika: {error}")
        return

    summary = calculate_daily_summary(entries)
    calories_text = (
        '<div class="ct-ring-wrap" style="flex-direction:column;gap:4px;">'
        f'<div style="font-size:1.35rem;font-weight:750;">{summary["calories"]:.1f} / {goals["calories"]:.1f} kcal</div>'
        '<div class="ct-muted">Kalorie</div>'
        '</div>'
    )
    st.html(
        '<div class="ct-card"><div class="ct-card-title">Postęp realizacji celów</div>'
        '<div class="ct-dashboard-layout">'
        + calories_text
        + macro_bars(summary, goals)
        + '</div></div>',
    )
    st.caption(
        "Wartości dla wybranego dnia. Dzienny cel jest taki sam dla każdego dnia."
    )

    with st.expander("Ustaw dzienne cele żywieniowe"):
        with st.form("mod04_goals_form"):
            goal_calories = st.number_input(
                "Cel kalorii (kcal)", min_value=100.0,
                value=float(goals["calories"]), step=50.0,
            )
            col1, col2, col3 = st.columns(3)
            with col1:
                goal_protein = st.number_input(
                    "Cel białka (g)", min_value=0.0,
                    value=float(goals["protein"]), step=5.0,
                )
            with col2:
                goal_fat = st.number_input(
                    "Cel tłuszczów (g)", min_value=0.0,
                    value=float(goals["fat"]), step=5.0,
                )
            with col3:
                goal_carbs = st.number_input(
                    "Cel węglowodanów (g)", min_value=0.0,
                    value=float(goals["carbs"]), step=5.0,
                )

            if st.form_submit_button("Zapisz cele"):
                try:
                    save_daily_goals(
                        {
                            "calories": goal_calories,
                            "protein": goal_protein,
                            "fat": goal_fat,
                            "carbs": goal_carbs,
                        },
                        user_id,
                    )
                    st.success("Cele zostały zapisane w bazie danych.")
                    st.rerun()
                except (ValueError, RuntimeError, sqlite3.Error) as error:
                    st.error(f"Nie udało się zapisać celów: {error}")


def _select_history_date(selected_day: date) -> None:
    """Update both the selected date and the keyed Streamlit date widget."""
    st.session_state["mod04_selected_date"] = selected_day
    st.session_state["mod04_date_picker"] = selected_day


def _render_history_tab(user_id: int) -> None:
    st.subheader("Historia poprzednich dni")
    days_range = st.selectbox(
        "Zakres dni wstecz",
        options=[7, 14, 30],
        index=1,
        key="mod04_history_range",
    )
    try:
        history = get_history_summaries(days_back=int(days_range), user_id=user_id)
    except (ValueError, sqlite3.Error) as error:
        st.error(f"Nie udało się pobrać historii: {error}")
        return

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
    with st.expander("Zestawienie dni i makroskładników", expanded=False):
        st.dataframe(rows, use_container_width=True, hide_index=True)

    st.caption("Wybierz dzień, aby szybko przejść do jego podglądu:")
    quick_columns = st.columns(min(5, len(history))) if history else []
    for index, row in enumerate(history[:5]):
        with quick_columns[index]:
            label = "Dzisiaj" if row["date"] == date.today() else row["date_str"][5:]
            st.button(
                label,
                key=f"mod04_history_jump_{row['date_str']}",
                on_click=_select_history_date,
                args=(row["date"],),
            )


def render_diary_module(user_id: int, section: str = "Dziennik") -> None:
    """Dziennik, cele i historia jako osobne strony bez zmiany logiki SQLite."""
    try:
        normalized_user_id = int(user_id)
    except (TypeError, ValueError) as error:
        raise ValueError("MOD-04 wymaga zalogowanego użytkownika.") from error
    if normalized_user_id <= 0:
        raise ValueError("MOD-04 wymaga zalogowanego użytkownika.")

    titles = {
        "Dziennik": ("Dziennik żywieniowy", "Dodawaj i poprawiaj produkty z wybranego dnia."),
        "Cele": ("Twoje cele", "Ustal dzienne kalorie i makroskładniki."),
        "Historia": ("Historia", "Wybierz dzień i sprawdź wcześniejsze wpisy."),
    }
    if section not in titles:
        section = "Dziennik"
    title, subtitle = titles[section]
    page_heading(title, subtitle)

    if "mod04_selected_date" not in st.session_state:
        st.session_state["mod04_selected_date"] = date.today()

    selected_date = st.date_input(
        "Dzień do wyświetlenia",
        value=st.session_state["mod04_selected_date"],
        max_value=date.today(),
        key="mod04_date_picker",
    )
    st.session_state["mod04_selected_date"] = selected_date

    if section == "Dziennik":
        _render_pending_goal_warning(selected_date, normalized_user_id)
        _render_quick_add(selected_date, normalized_user_id)
        expand_entry_form = st.session_state.pop("mod04_expand_entry_form", False)
        with st.expander(
            "Dodaj wpis ręcznie lub przenieś wynik kalkulatora",
            expanded=expand_entry_form,
        ):
            _render_add_entry_form(selected_date, normalized_user_id)
        st.divider()
        _render_entries_list(selected_date, normalized_user_id)
    elif section == "Cele":
        _render_goals_and_summary(selected_date, normalized_user_id)
    elif section == "Historia":
        # Wybrany dzien i jego wynik sa widoczne od razu; cala tabela w rozwijalnym panelu.
        try:
            entries = get_diary_entries(selected_date, normalized_user_id)
            goals = get_daily_goals(normalized_user_id)
        except (ValueError, sqlite3.Error) as error:
            st.error(f"Nie udało się odczytać historii: {error}")
            return
        summary = calculate_daily_summary(entries)
        st.html(
            '<div class="ct-card"><div class="ct-card-title">Bilans wybranego dnia</div>'
            '<div class="ct-dashboard-layout">'
            + progress_ring(summary["calories"], goals["calories"])
            + macro_bars(summary, goals)
            + '</div></div>',
        )
        # Formularz edycji z Historii również może oczekiwać na potwierdzenie
        # przekroczenia celu dziennego.
        _render_pending_goal_warning(selected_date, normalized_user_id)
        _render_entries_list(selected_date, normalized_user_id)
        st.divider()
        _render_history_tab(normalized_user_id)
