"""Strona główna – dzienne kalorie, cele, skróty i ostatnie wpisy."""
from datetime import date
from html import escape

import sqlite3
import streamlit as st

from modules.diary.service import get_daily_goals, get_diary_entries, calculate_daily_summary
from modules.ui_style import page_heading, progress_ring, macro_bars


def render_dashboard(user_id: int, username: str):
    today = date.today()
    page_heading(f"Cześć, {username}!", f"Twój bilans na dziś · {today:%d.%m.%Y}")

    try:
        entries = get_diary_entries(today, user_id)
        goals = get_daily_goals(user_id)
    except (ValueError, sqlite3.Error) as error:
        st.error(f"Nie udało się odczytać dzisiejszych danych: {error}")
        return
    summary = calculate_daily_summary(entries)
    consumed = summary["calories"]
    kcal_goal = goals["calories"]
    remaining = kcal_goal - consumed

    overview, quick = st.columns([1.68, 1], gap="medium")
    with overview:
        st.markdown(
            '<div class="ct-card">'
            '<div class="ct-card-title">Dzisiejsze podsumowanie</div>'
            '<div class="ct-dashboard-layout">'
            + progress_ring(consumed, kcal_goal)
            + macro_bars(summary, goals)
            + '</div></div>',
            unsafe_allow_html=True,
        )
    with quick:
        left_title = "Do celu pozostało" if remaining >= 0 else "Ponad cel"
        st.markdown(
            '<div class="ct-card">'
            '<div class="ct-card-title">Twój dzień</div>'
            '<div class="ct-metric-grid">'
            f'<div class="ct-metric-small"><div class="ct-metric-label">{left_title}</div>'
            f'<div class="ct-metric-value">{abs(remaining):.0f} kcal</div></div>'
            f'<div class="ct-metric-small"><div class="ct-metric-label">Wpisy</div>'
            f'<div class="ct-metric-value">{len(entries)}</div></div>'
            f'<div class="ct-metric-small"><div class="ct-metric-label">Cel dzienny</div>'
            f'<div class="ct-metric-value">{kcal_goal:.0f} kcal</div></div>'
            '</div></div>',
            unsafe_allow_html=True,
        )
        st.markdown("**Szybkie działania**")
        if st.button("＋ Dodaj produkt", use_container_width=True, type="primary", key="ct_dashboard_add"):
            st.session_state["ct_page"] = "Kalkulator"
            st.rerun()
        if st.button("☷ Otwórz dziennik", use_container_width=True, key="ct_dashboard_diary"):
            st.session_state["ct_page"] = "Dziennik"
            st.rerun()
        if st.button("◎ Edytuj cele", use_container_width=True, key="ct_dashboard_goals"):
            st.session_state["ct_page"] = "Cele"
            st.rerun()

    st.markdown('<div class="ct-section-label">Ostatnio dodane dzisiaj</div>', unsafe_allow_html=True)
    if not entries:
        st.info("Nie masz jeszcze wpisów na dziś. Dodaj pierwszy produkt w kalkulatorze lub dzienniku.")
    else:
        lines = ""
        for entry in entries[:6]:
            name = escape(str(entry["product_name"]))
            amount = float(entry["amount"])
            unit = escape(str(entry["unit"]))
            kcal = float(entry["calories"])
            lines += (
                '<div class="ct-meal-line">'
                f'<div><div class="ct-meal-name">{name}</div>'
                f'<div class="ct-meal-desc">{amount:g} {unit}</div></div>'
                f'<div class="ct-meal-kcal">{kcal:.0f} kcal</div></div>'
            )
        st.markdown('<div class="ct-card">' + lines + '</div>', unsafe_allow_html=True)
