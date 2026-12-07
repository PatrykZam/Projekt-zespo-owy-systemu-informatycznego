"""Główna aplikacja CalorieTracker – spójna nawigacja Sprintu 2."""

import streamlit as st

from modules.auth.auth import show_auth_page
from modules.calculator.calculator_ui import show_calculator
from modules.dashboard import render_dashboard
from modules.database import init_db
from modules.diary import render_diary_module
from modules.ui_style import apply_app_style, page_heading


st.set_page_config(
    page_title="CalorieTracker",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = ("Strona główna", "Kalkulator", "Dziennik", "Cele", "Historia", "Ustawienia")
LABELS = {
    "Strona główna": "⌂  Strona główna",
    "Kalkulator": "▦  Kalkulator",
    "Dziennik": "☷  Dziennik żywieniowy",
    "Cele": "◎  Cele",
    "Historia": "◷  Historia",
    "Ustawienia": "⚙  Ustawienia",
}


@st.cache_resource
def initialize_database():
    init_db()
    return True


def wyloguj():
    st.session_state["logged_in"] = False
    st.session_state["username"] = None
    st.session_state["user_id"] = None
    st.session_state["show_login"] = False
    st.session_state["ct_page"] = "Kalkulator"
    for key in list(st.session_state):
        if key.startswith(("mod02_", "mod04_")):
            st.session_state.pop(key, None)
    st.rerun()


def _set_page(page):
    st.session_state["ct_page"] = page


def _navigation():
    """Pionowe menu na komputerze i poziome menu na telefonie."""
    with st.sidebar:
        st.markdown(
            '<div class="ct-brand"><div class="ct-logo">CT</div><div>'
            '<div class="ct-brand-text">CalorieTracker</div>'
            '<div class="ct-brand-sub">Twój dzienny bilans</div></div></div>',
            unsafe_allow_html=True,
        )
        for page in PAGES:
            st.button(
                LABELS[page],
                key=f"ct_sidebar_{PAGES.index(page)}",
                type="primary" if st.session_state["ct_page"] == page else "secondary",
                use_container_width=True,
                on_click=_set_page,
                args=(page,),
            )
        st.divider()
        st.caption(f'Zalogowano jako: {st.session_state["username"]}')
        st.caption("Wszystkie wpisy są zapisywane lokalnie w SQLite.")

    # Cztery najważniejsze strony obok siebie na telefonie.
    # Cele pozostają pod przyciskiem na stronie głównej, ustawienia pod ikoną profilu.
    with st.container(key="ct_mobile_navigation"):
        cols = st.columns(4, gap="small")
        for col, (page, label) in zip(
            cols,
            (
                ("Strona główna", "⌂ Start"),
                ("Kalkulator", "▦ Kalkulator"),
                ("Dziennik", "☷ Dziennik"),
                ("Historia", "◷ Historia"),
            ),
        ):
            with col:
                st.button(
                    label,
                    key=f"ct_mobile_{PAGES.index(page)}",
                    use_container_width=True,
                    type="primary" if st.session_state["ct_page"] == page else "secondary",
                    on_click=_set_page,
                    args=(page,),
                )



def _account_settings():
    """Proste ustawienia konta bez udawanych opcji i bez zmiany bazy."""
    page_heading("Ustawienia konta", "Twój profil i najważniejsze działania.")
    with st.container(border=True):
        st.markdown("#### Profil")
        st.write("Nazwa użytkownika:", st.session_state.get("username") or "—")
        st.caption("Produkty, wpisy i cele są przypisane do Twojego konta.")
        if st.button("Edytuj moje cele", key="ct_settings_goals", use_container_width=True):
            _set_page("Cele")
            st.rerun()
    with st.container(border=True):
        st.markdown("#### Wylogowanie")
        st.caption("Po wylogowaniu kalkulator pozostanie dostępny w trybie gościa.")
        if st.button("Wyloguj się", key="ct_settings_logout", use_container_width=True):
            wyloguj()


def main():
    apply_app_style()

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
    if "ct_page" not in st.session_state:
        st.session_state["ct_page"] = "Strona główna" if logged_in else "Kalkulator"

    if not logged_in and st.session_state["show_login"]:
        if st.button("← Wróć do kalkulatora"):
            st.session_state["show_login"] = False
            st.rerun()
        show_auth_page()
        return

    with st.container(key="ct_top_header"):
        left, right = st.columns([5, 1.3], vertical_alignment="center")
        with left:
            st.markdown(
                '<div class="ct-brand"><div class="ct-logo">CT</div>'
                '<div><div class="ct-brand-text">CalorieTracker</div>'
                '<div class="ct-brand-sub">Prosto licz kalorie i makroskładniki</div>'
                '</div></div>',
                unsafe_allow_html=True,
            )
        with right:
            if logged_in:
                st.button(
                    "👤", key="ct_account_header",
                    help="Otwórz ustawienia konta",
                    use_container_width=True,
                    on_click=_set_page, args=("Ustawienia",),
                )
            elif st.button("Zaloguj się", type="primary", use_container_width=True):
                st.session_state["show_login"] = True
                st.rerun()

    if not logged_in:
        st.markdown(
            '<div class="ct-nav-guest">Tryb gościa · Obliczenia bez konta. '
            'Zaloguj się, aby zapisywać produkty i prowadzić dziennik.</div>',
            unsafe_allow_html=True,
        )
        show_calculator()
        return

    user_id = st.session_state.get("user_id")
    if user_id is None:
        st.error("Sesja logowania nie zawiera identyfikatora użytkownika. Zaloguj się ponownie.")
        st.session_state["logged_in"] = False
        st.stop()

    _navigation()
    page = st.session_state["ct_page"]
    if page == "Strona główna":
        render_dashboard(int(user_id), str(st.session_state["username"]))
    elif page == "Kalkulator":
        show_calculator()
    elif page in ("Dziennik", "Cele", "Historia"):
        render_diary_module(int(user_id), section=page)
    elif page == "Ustawienia":
        _account_settings()
    else:
        _set_page("Strona główna")
        st.rerun()


if __name__ == "__main__":
    main()
