"""Registration and login screens backed by the SQLite database."""
import sqlite3

import streamlit as st

from modules.database import authenticate_user, register_user


def _start_user_session(user_id: int, username: str) -> None:
    st.session_state["logged_in"] = True
    st.session_state["username"] = username
    st.session_state["user_id"] = int(user_id)
    st.session_state["show_login"] = False
    st.session_state["ct_page"] = "Strona główna"


def show_auth_page():
    """Display registration and login forms connected to MOD-03."""
    st.title("🥗 CalorieTracker")
    st.subheader("Zaloguj się lub utwórz konto, aby zarządzać swoją dietą")

    tab_login, tab_register = st.tabs(["Logowanie", "Rejestracja"])

    with tab_login:
        with st.form("login_form"):
            username = st.text_input("Nazwa użytkownika", key="login_username")
            password = st.text_input("Hasło", type="password", key="login_password")
            submitted = st.form_submit_button("Zaloguj się", type="primary")

        if submitted:
            if not username.strip() or not password:
                st.error("Wypełnij nazwę użytkownika i hasło.")
            else:
                try:
                    user = authenticate_user(username, password)
                    if user is None:
                        st.error("Nieprawidłowa nazwa użytkownika lub hasło.")
                    else:
                        _start_user_session(user["id"], user["username"])
                        st.success(f'Zalogowano jako {user["username"]}.')
                        st.rerun()
                except sqlite3.Error:
                    st.error("Wystąpił problem podczas odczytu bazy danych.")

    with tab_register:
        with st.form("register_form"):
            new_user = st.text_input("Wybierz nazwę użytkownika", key="register_username")
            new_pass = st.text_input("Hasło", type="password", key="register_password")
            confirm_pass = st.text_input("Powtórz hasło", type="password", key="register_confirm")
            reg_submitted = st.form_submit_button("Utwórz konto", type="primary")

        if reg_submitted:
            normalized_user = new_user.strip()
            if not normalized_user or not new_pass:
                st.error("Wszystkie pola są wymagane.")
            elif len(normalized_user) < 3:
                st.error("Nazwa użytkownika musi mieć co najmniej 3 znaki.")
            elif len(new_pass) < 8:
                st.error("Hasło musi mieć co najmniej 8 znaków.")
            elif new_pass != confirm_pass:
                st.error("Hasła nie są identyczne.")
            else:
                try:
                    user_id = register_user(normalized_user, new_pass)
                    _start_user_session(user_id, normalized_user)
                    st.success("Konto zostało utworzone. Jesteś już zalogowany.")
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))
                except sqlite3.Error:
                    st.error("Nie udało się zapisać konta w bazie danych.")
