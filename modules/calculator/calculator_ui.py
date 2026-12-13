"""Responsywny kalkulator wartości odżywczych CalorieTracker (MOD-02)."""

from datetime import date
from html import escape
import sqlite3

import streamlit as st

from modules.calculator.calculator_logic import przelicz_wartosci, validate_nutrition_values
from modules.database import create_food_entry, create_product, list_products, update_product
from modules.diary.service import get_daily_goal_warnings


def formatuj(liczba):
    return f"{liczba:.2f}".replace(".", ",").rstrip("0").rstrip(",")


def wyczysc_wynik():
    st.session_state.pop("mod02_wynik", None)
    st.session_state["mod02_widok"] = "formularz"


def _find_existing_product(wynik):
    """Znajdz zapisany produkt tego uzytkownika."""
    user_id = int(st.session_state["user_id"])
    reference_unit = "g" if wynik["podstawa"] == "100 g" else "ml"
    return next(
        (
            p for p in list_products(user_id)
            if p["name"].casefold() == wynik["nazwa"].casefold()
            and p["reference_unit"] == reference_unit
        ),
        None,
    )


def _nutrition_values(wynik):
    nutrition = wynik["wartosci_na_100"]
    return {
        "kcal_per_100": float(nutrition["kcal"]),
        "protein_g_per_100": float(nutrition["bialko"]),
        "fat_g_per_100": float(nutrition["tluszcze"]),
        "carbs_g_per_100": float(nutrition["weglowodany"]),
    }


def _validate_wynik(wynik):
    """Waliduj dane z etykiety zapisane w formacie wyniku MOD-02."""
    reference_unit = "g" if wynik["podstawa"] == "100 g" else "ml"
    nutrition = wynik["wartosci_na_100"]
    return validate_nutrition_values(
        nutrition["kcal"],
        nutrition["bialko"],
        nutrition["tluszcze"],
        nutrition["weglowodany"],
        reference_unit,
    )


def _warning_energy_text(wynik, validation):
    reference = wynik["podstawa"]
    entered_kcal = float(wynik["wartosci_na_100"]["kcal"])
    return (
        f"Kalorie z etykiety ({entered_kcal:.1f} kcal / {reference}) "
        f"różnią się od szacunku 4–4–9 "
        f"({validation['estimated_kcal']:.1f} kcal / {reference}) "
        f"o {validation['difference_kcal']:.1f} kcal "
        f"({validation['difference_percent']:.1f}%). "
        "Sprawdź dane z opakowania. Różnica może wynikać także z błonnika, "
        "polioli lub innych składników energetycznych. "
        "Możesz kontynuować zapis, jeżeli wartości zostały poprawnie przepisane."
    )


def _save_product_to_catalog(wynik):
    """Zapis do products bez tworzenia wpisu w food_entries."""
    _validate_wynik(wynik)
    user_id = int(st.session_state["user_id"])
    product = _find_existing_product(wynik)
    values = _nutrition_values(wynik)
    if product is not None:
        product_id = int(product["id"])
        if not update_product(user_id, product_id, **values):
            raise RuntimeError("Nie udało się zaktualizować produktu.")
        return product_id
    ref = "g" if wynik["podstawa"] == "100 g" else "ml"
    return create_product(user_id=user_id, name=wynik["nazwa"], reference_unit=ref, **values)


def _save_result_to_diary(wynik, consumed_on):
    """Zapis samej porcji do food_entries, bez dopisywania do katalogu."""
    _validate_wynik(wynik)
    user_id = int(st.session_state["user_id"])
    product = _find_existing_product(wynik)
    product_id = None
    if product is not None and all(
        abs(float(product[key]) - value) < 0.00001
        for key, value in _nutrition_values(wynik).items()
    ):
        product_id = int(product["id"])
    return create_food_entry(
        user_id=user_id,
        product_id=product_id,
        product_name=wynik["nazwa"],
        consumed_on=consumed_on.isoformat(),
        quantity=float(wynik["ilosc"]),
        unit=wynik["jednostka"],
        kcal=float(wynik["kcal"]),
        protein_g=float(wynik["bialko"]),
        fat_g=float(wynik["tluszcze"]),
        carbs_g=float(wynik["weglowodany"]),
    )


def _catalog_signature(wynik):
    return (
        int(st.session_state["user_id"]),
        wynik["nazwa"].casefold(),
        wynik["podstawa"],
        *(_nutrition_values(wynik).values()),
    )


def _powrot_do_formularza():
    st.session_state["mod02_widok"] = "formularz"


def _nowy_produkt():
    """Usuwa robocze dane, aby rozpocząć kolejne obliczenie."""
    for klucz in [
        "mod02_wynik", "mod02_draft", "mod02_przywroc_edycje",
        "mod02_saved_product", "mod02_saved_query", "mod02_saved_unit",
        "mod02_saved_amount_g", "mod02_saved_amount_kg",
        "mod02_saved_amount_ml", "mod02_saved_amount_l",
        "mod02_saved_entry_id", "mod02_saved_signature",
        "mod02_saved_catalog_signature", "mod02_data_spozycia",
        "mod02_podstawa", "mod02_jednostka", "mod02_nazwa",
        "mod02_kcal", "mod02_bialko", "mod02_tluszcze",
        "mod02_weglowodany", "mod02_ilosc_g", "mod02_ilosc_kg",
        "mod02_ilosc_ml", "mod02_ilosc_l",
    ]:
        st.session_state.pop(klucz, None)
    st.session_state["mod02_widok"] = "formularz"
    st.session_state["mod02_source"] = "etykieta"


def _style():
    """Spokojna paleta również w ciemnym motywie; kolory makro mają stałą semantykę."""
    st.markdown("""
        <style>
        .stMainBlockContainer { max-width: 1180px !important; }

        .ct-page-title {
            margin: 6px 0 2px;
            font-size: clamp(1.7rem, 3.2vw, 2.25rem);
            line-height: 1.16;
            letter-spacing: -.035em;
            font-weight: 780;
        }
        .ct-page-subtitle { opacity: .7; font-size: .93rem; margin: 5px 0 22px; }
        .ct-intro-label {
            color: #0d9488;
            text-transform: uppercase;
            letter-spacing: .11em;
            font-weight: 750;
            font-size: .73rem;
            margin-bottom: 5px;
        }
        .ct-panel-title { font-size: 1.13rem; font-weight: 740; margin: 0 0 4px; }
        .ct-panel-desc { opacity: .64; font-size: .85rem; margin-bottom: 15px; }

        .st-key-mod02_formularz {
            border-radius: 20px;
            border: 1px solid rgba(123, 140, 157, .20);
            background: rgba(130, 146, 160, .045);
            padding: 21px 23px 15px;
        }
        .st-key-mod02_formularz [data-testid="stForm"] {
            border: none !important;
            padding: 0 !important;
            background: transparent !important;
        }
        .st-key-mod02_formularz [data-testid="stVerticalBlock"] {
            gap: .65rem;
        }
        .st-key-mod02_formularz button[kind="primary"] {
            border: 0 !important;
            background: linear-gradient(110deg, #0d9488, #2563eb) !important;
            color: #fff !important;
            font-weight: 700;
        }
        .st-key-mod02_formularz button[kind="primary"]:hover {
            filter: brightness(.96);
        }
        .st-key-mod02_wyniki {
            border-radius: 20px;
            border: 1px solid rgba(123, 140, 157, .19);
            padding: 22px;
            background: rgba(130, 146, 160, .035);
        }
        .ct-empty {
            min-height: 245px;
            padding: 42px 12px;
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
            justify-content: center;
            gap: 12px;
        }
        .ct-empty-symbol {
            font-size: 1.8rem; color: #0d9488;
            width: 62px; height: 62px; border-radius: 18px;
            background: rgba(13, 148, 136, .09);
            display: flex; justify-content: center; align-items: center;
        }
        .ct-empty-title { font-weight: 720; font-size: 1.1rem; }
        .ct-empty-description { max-width: 30ch; opacity: .65; font-size: .9rem; }
        .ct-result-heading {
            font-size: clamp(1.28rem, 2.8vw, 1.65rem);
            font-weight: 760; letter-spacing: -.02em; overflow-wrap: anywhere;
        }
        .ct-portion { margin: 5px 0 17px; opacity: .66; font-size: .9rem; }
        .ct-calories {
            background: linear-gradient(115deg, rgba(13, 148, 136, .14), rgba(37, 99, 235, .09));
            border: 1px solid rgba(13, 148, 136, .2);
            border-radius: 18px;
            padding: 23px 24px;
            margin-bottom: 18px;
        }
        .ct-calories-label { font-weight: 630; font-size: .88rem; opacity: .8; }
        .ct-calories-value {
            font-size: clamp(2.35rem, 5vw, 3.15rem);
            line-height: 1.18; letter-spacing: -.045em;
            font-weight: 780; font-variant-numeric: tabular-nums;
            margin-top: 6px;
        }
        .ct-calories-unit { font-size: 1rem; font-weight: 600; opacity: .75; }
        .ct-macro-list { display: grid; gap: 10px; }
        .ct-macro {
            display: grid;
            grid-template-columns: minmax(0, 1fr) auto;
            column-gap: 12px; row-gap: 11px;
            background: rgba(130, 146, 160, .055);
            border: 1px solid rgba(126, 142, 159, .12);
            border-radius: 13px;
            padding: 14px 16px;
        }
        .ct-macro-name { font-weight: 670; font-size: .92rem; }
        .ct-macro-name:before {
            content: ""; width: 10px; height: 10px;
            border-radius: 50%; display: inline-block;
            margin-right: 10px;
        }
        .ct-macro-value { font-weight: 740; font-variant-numeric: tabular-nums; }
        .ct-macro-line { width: 100%; height: 4px; border-radius: 4px; grid-column: 1 / -1; opacity: .85; }
        .ct-protein .ct-macro-name:before, .ct-protein .ct-macro-line { background: #3b82f6; }
        .ct-fat .ct-macro-name:before, .ct-fat .ct-macro-line { background: #f59e0b; }
        .ct-carbs .ct-macro-name:before, .ct-carbs .ct-macro-line { background: #a855f7; }

        /* Tryb wyniku na telefonie: nie trzeba przewijać ponownie całego formularza. */
        @media (max-width: 640px) {
            .stMainBlockContainer { padding-left: 1rem !important; padding-right: 1rem !important; }
            .ct-page-subtitle { margin-bottom: 14px; }
            .st-key-mod02_formularz { padding: 16px 16px 10px; border-radius: 16px; }
            .st-key-mod02_wyniki { padding: 16px; border-radius: 16px; }
            .ct-calories { padding: 20px; }
            .st-key-mod02_layout_wynik .st-key-mod02_formularz { display: none !important; }
            .st-key-mod02_layout_formularz .st-key-mod02_wyniki { display: none !important; }
        }

        /* Wyrownanie paneli w widoku desktop i brak pozornych paskow postepu. */
        @media (min-width: 641px) {
            .st-key-mod02_formularz, .st-key-mod02_wyniki {
                min-height: 590px;
                box-sizing: border-box;
            }
        }
        .ct-macro-list { grid-template-columns: repeat(3, minmax(0,1fr)); gap: 9px; }
        .ct-macro {
            min-width: 0;
            display: block;
            padding: 14px 12px;
            border: 1px solid rgba(126,142,159,.16);
            background: rgba(130,146,160,.045);
        }
        .ct-macro-name { font-size: .79rem; white-space: nowrap; }
        .ct-macro-name:before { width: 8px; height: 8px; margin-right: 6px; vertical-align: 1px; }
        .ct-macro-value { font-size: 1.27rem; margin-top: 11px; }
        .ct-macro-line { display: none; }
        .ct-calories {
            background: linear-gradient(115deg, rgba(13,148,136,.17), rgba(37,99,235,.10));
            border-color: rgba(13,148,136,.2);
        }
        /* Streamlit ma w ustawieniach domyslny czerwony akcent.
           Ujednolicamy podstawowe przyciski niezaleznie od motywu uzytkownika. */
        .stApp button[data-testid^="stBaseButton-primary"],
        .stApp [data-testid="stFormSubmitButton"] button {
            background: #0d9488 !important;
            border-color: #0d9488 !important;
            color: white !important;
            box-shadow: none !important;
        }
        .stApp button[data-testid^="stBaseButton-primary"]:hover,
        .stApp [data-testid="stFormSubmitButton"] button:hover {
            background: #0f766e !important;
            border-color: #0f766e !important;
        }
        /* Natywne segmented_control, bez kolorowania tekstu radiobuttonow. */
        .st-key-mod02_podstawa button[aria-pressed="true"] { border-color:#0d9488 !important; background:rgba(13,148,136,.12) !important; }
        .st-key-mod02_edytuj { display:none; }
        @media (max-width:640px) { .st-key-mod02_edytuj { display:block; } }
        /* Trzy proste kafle wyboru sposobu dodawania produktu. */
        .st-key-mod02_source [data-testid="stButton"] button {
            width: 100%;
            min-height: 66px;
            background: rgba(130,146,160,.035);
            border: 1px solid rgba(126,142,159,.22);
            border-radius: 14px;
            color: inherit;
            font-size: .9rem;
            font-weight: 650;
            padding: 10px 6px;
        }
        .st-key-mod02_source [data-testid="stButton"] button:hover {
            border-color: rgba(13,148,136,.6);
            color: inherit;
        }
        .st-key-mod02_source [class*="st-key-mod02_mode_active"] button {
            background: rgba(13,148,136,.11) !important;
            border-color: rgba(13,148,136,.65) !important;
            color: inherit !important;
        }
        @media (min-width: 641px) and (max-width: 950px) {
            .ct-macro-list { grid-template-columns: 1fr; }
        }
        @media (max-width: 640px) {
            .st-key-mod02_source [data-testid="stButton"] button {
                min-height: 53px;
                font-size: .78rem;
                padding: 8px 4px;
            }
            .ct-macro-list { grid-template-columns: 1fr; }
            .ct-macro {
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            .ct-macro-value { margin-top: 0; font-size: 1.15rem; }
        }
        </style>
    """, unsafe_allow_html=True)


def _wynik():
    """Pokazuje wynik lub czytelną informację przed pierwszym obliczeniem."""
    wynik = st.session_state.get("mod02_wynik")
    with st.container(key="mod02_wyniki"):
        if not wynik:
            st.markdown("""
                <div class="ct-empty">
                    <div class="ct-empty-symbol" aria-hidden="true">∑</div>
                    <div class="ct-empty-title">Twój wynik pojawi się tutaj</div>
                    <div class="ct-empty-description">
                        Uzupełnij dane produktu, wybierz porcję i kliknij „Oblicz”.
                    </div>
                </div>
            """, unsafe_allow_html=True)
            return

        try:
            nutrition_validation = _validate_wynik(wynik)
        except ValueError as error:
            nutrition_validation = None
            st.error(f"Nie można zapisać tych danych: {error}")
        else:
            if nutrition_validation["energy_warning"]:
                st.warning(_warning_energy_text(wynik, nutrition_validation))

        produkt = escape(str(wynik["nazwa"]))
        porcja = escape(f"{formatuj(wynik['ilosc'])} {wynik['jednostka']}")
        st.markdown(
            '<div class="ct-intro-label">Obliczona porcja</div>'
            f'<div class="ct-result-heading">{produkt}</div>'
            f'<div class="ct-portion">{porcja} · wartości dla całej porcji</div>',
            unsafe_allow_html=True,
        )
        st.markdown(f"""
            <div class="ct-calories">
                <div class="ct-calories-label">Kalorie</div>
                <div class="ct-calories-value">{formatuj(wynik['kcal'])}
                    <span class="ct-calories-unit">kcal</span>
                </div>
            </div>
            <div class="ct-macro-list" aria-label="Makroskładniki">
                <div class="ct-macro ct-protein">
                    <div class="ct-macro-name">Białko</div>
                    <div class="ct-macro-value">{formatuj(wynik['bialko'])} g</div>
                </div>
                <div class="ct-macro ct-fat">
                    <div class="ct-macro-name">Tłuszcze</div>
                    <div class="ct-macro-value">{formatuj(wynik['tluszcze'])} g</div>
                </div>
                <div class="ct-macro ct-carbs">
                    <div class="ct-macro-name">Węglowodany</div>
                    <div class="ct-macro-value">{formatuj(wynik['weglowodany'])} g</div>
                </div>
            </div>
        """, unsafe_allow_html=True)

        st.caption(
            "Wartości dla wybranej porcji — nie na 100 g/ml. "
            "Ostrzeżenia o celach dziennych są sprawdzane dla tej porcji przy dodawaniu do dziennika."
        )
        if st.session_state.get("logged_in") and st.session_state.get("user_id"):
            st.markdown("#### Co chcesz zapisać?")
            catalog_signature = _catalog_signature(wynik)
            saved_to_catalog = (
                st.session_state.get("mod02_saved_catalog_signature")
                == catalog_signature
            )
            if saved_to_catalog:
                st.success("Produkt zapisany w „Z zapisanych”.")

            if st.button(
                "Zapisz w moich produktach",
                use_container_width=True,
                disabled=saved_to_catalog or nutrition_validation is None,
                key="mod02_save_catalog",
            ):
                try:
                    _save_product_to_catalog(wynik)
                    st.session_state["mod02_saved_catalog_signature"] = catalog_signature
                    st.rerun()
                except (ValueError, sqlite3.Error, RuntimeError) as error:
                    st.error(f"Nie udało się zapisać produktu: {error}")
            st.caption(
                "Zapisuje na Twoim koncie do ponownego użycia. "
                "Nie dolicza kalorii do dnia."
            )

            consumed_on = st.date_input(
                "Dzień spożycia", value=date.today(), key="mod02_data_spozycia",
            )
            save_signature = (
                wynik["nazwa"], wynik["ilosc"], wynik["jednostka"],
                wynik["kcal"], wynik["bialko"], wynik["tluszcze"],
                wynik["weglowodany"], consumed_on.isoformat(),
                st.session_state.get("user_id"),
            )
            saved_to_diary = (
                st.session_state.get("mod02_saved_signature") == save_signature
            )
            if saved_to_diary:
                st.success(f"Porcja dodana do dziennika na {consumed_on:%d.%m.%Y}.")
                st.session_state.pop("mod02_pending_goal_warning", None)
            pending_goal_warning = st.session_state.get("mod02_pending_goal_warning")
            if (
                pending_goal_warning
                and pending_goal_warning.get("signature") != save_signature
            ):
                st.session_state.pop("mod02_pending_goal_warning", None)
                pending_goal_warning = None

            goal_check_failed = False
            if pending_goal_warning:
                try:
                    refreshed_warnings = get_daily_goal_warnings(
                        consumed_on,
                        {
                            "calories": float(wynik["kcal"]),
                            "protein": float(wynik["bialko"]),
                            "fat": float(wynik["tluszcze"]),
                            "carbs": float(wynik["weglowodany"]),
                        },
                        int(st.session_state["user_id"]),
                    )
                except (ValueError, sqlite3.Error) as error:
                    st.error(f"Nie udało się ponownie sprawdzić celów dziennych: {error}")
                    refreshed_warnings = pending_goal_warning["warnings"]
                    goal_check_failed = True

                if not refreshed_warnings:
                    st.session_state.pop("mod02_pending_goal_warning", None)
                    pending_goal_warning = None
                    st.info(
                        "Aktualny bilans nie wymaga już potwierdzenia. "
                        "Kliknij ponownie, aby dodać porcję."
                    )
                else:
                    pending_goal_warning["warnings"] = refreshed_warnings
                    st.session_state["mod02_pending_goal_warning"] = pending_goal_warning

            if pending_goal_warning:
                st.warning(
                    "Dodanie tej porcji spowoduje przekroczenie ustalonych "
                    "progów dziennych:"
                )
                for item in pending_goal_warning["warnings"]:
                    st.markdown(
                        f'**{item["label"]}:** {item["projected"]:.1f} / '
                        f'{item["goal"]:.1f} {item["unit"]} — przekroczenie o '
                        f'{item["excess"]:.1f} {item["unit"]}.'
                    )
                st.caption(
                    "To informacja, a nie blokada. Możesz dodać porcję mimo "
                    "ostrzeżenia albo wrócić bez zapisywania."
                )
                confirm_col, cancel_col = st.columns(2)
                with confirm_col:
                    confirm_warning = st.button(
                        "Dodaj mimo ostrzeżenia",
                        type="primary",
                        use_container_width=True,
                        key="mod02_confirm_goal_warning",
                        disabled=goal_check_failed,
                    )
                with cancel_col:
                    cancel_warning = st.button(
                        "Wróć bez zapisywania",
                        use_container_width=True,
                        key="mod02_cancel_goal_warning",
                    )

                if confirm_warning:
                    try:
                        entry_id = _save_result_to_diary(wynik, consumed_on)
                        st.session_state["mod02_saved_entry_id"] = entry_id
                        st.session_state["mod02_saved_signature"] = save_signature
                        st.session_state.pop("mod02_pending_goal_warning", None)
                        st.rerun()
                    except (ValueError, sqlite3.Error, RuntimeError) as error:
                        st.error(f"Nie udało się dodać porcji do dziennika: {error}")
                elif cancel_warning:
                    st.session_state.pop("mod02_pending_goal_warning", None)
                    st.rerun()
            elif st.button(
                "Dodaj porcję do dziennika",
                type="primary",
                use_container_width=True,
                disabled=saved_to_diary or nutrition_validation is None,
                key="mod02_zapisz_do_dziennika",
            ):
                try:
                    warnings = get_daily_goal_warnings(
                        consumed_on,
                        {
                            "calories": float(wynik["kcal"]),
                            "protein": float(wynik["bialko"]),
                            "fat": float(wynik["tluszcze"]),
                            "carbs": float(wynik["weglowodany"]),
                        },
                        int(st.session_state["user_id"]),
                    )
                    if warnings:
                        st.session_state["mod02_pending_goal_warning"] = {
                            "signature": save_signature,
                            "warnings": warnings,
                        }
                        st.rerun()

                    entry_id = _save_result_to_diary(wynik, consumed_on)
                    st.session_state["mod02_saved_entry_id"] = entry_id
                    st.session_state["mod02_saved_signature"] = save_signature
                    st.rerun()
                except (ValueError, sqlite3.Error, RuntimeError) as error:
                    st.error(f"Nie udało się dodać porcji do dziennika: {error}")
            st.caption(
                "Dolicza porcję do wybranego dnia, "
                "ale nie dodaje jej do katalogu produktów."
            )
        else:
            st.info(
                "Tryb gościa: obliczenia są dostępne bez konta, ale zapisywanie "
                "do dziennika wymaga zalogowania."
            )


        st.button(
            "← Wróć do formularza", key="mod02_edytuj",
            use_container_width=True, on_click=_powrot_do_formularza,
        )
        st.button(
            "Nowy produkt", key="mod02_nowy", type="primary",
            use_container_width=True, on_click=_nowy_produkt,
        )


def _saved_products_view():
    """Ponowne przeliczanie produktu zapisanego w SQLite."""
    if not (st.session_state.get("logged_in") and st.session_state.get("user_id")):
        st.info("Zaloguj się, aby zobaczyć produkty zapisane na swoim koncie.")
        return

    try:
        user_id = int(st.session_state["user_id"])
        products = list_products(user_id)
    except (ValueError, sqlite3.Error) as error:
        st.error(f"Nie udało się odczytać produktów: {error}")
        return
    if not products:
        st.info(
            "Nie masz jeszcze produktów w katalogu. Wpisz produkt z etykiety "
            "i użyj przycisku „Zapisz w moich produktach”."
        )
        return

    st.markdown("#### Twoje zapisane produkty")
    search = st.text_input(
        "Wyszukaj produkt", placeholder="Np. skyr",
        key="mod02_saved_query",
    ).strip().casefold()
    visible = [p for p in products if search in p["name"].casefold()]
    if not visible:
        st.warning("Nie znaleziono produktu.")
        return
    by_id = {int(p["id"]): p for p in visible}
    left, right = st.columns([1.08, .92], gap="large", vertical_alignment="top")
    with left:
        with st.container(key="mod02_formularz"):
            selected = st.selectbox(
                "Produkt", options=list(by_id),
                format_func=lambda i: (
                    f'{by_id[i]["name"]} · na 100 {by_id[i]["reference_unit"]}'
                ),
                key="mod02_saved_product",
            )
            product = by_id[selected]
            reference = product["reference_unit"]
            unit = st.selectbox(
                "Jednostka porcji",
                ["g", "kg"] if reference == "g" else ["ml", "l"],
                key="mod02_saved_unit",
            )
            with st.form("mod02_saved_form"):
                amount = st.number_input(
                    f"Wielkość porcji ({unit})",
                    min_value=0.01, value=100.0 if unit in ("g", "ml") else 0.1,
                    step=0.1, format="%.2f",
                    key=f"mod02_saved_amount_{unit}",
                )
                submitted = st.form_submit_button(
                    "Oblicz porcję", type="primary", use_container_width=True,
                )
            if submitted:
                try:
                    validate_nutrition_values(
                        product["kcal_per_100"],
                        product["protein_g_per_100"],
                        product["fat_g_per_100"],
                        product["carbs_g_per_100"],
                        reference,
                    )
                    calculated = przelicz_wartosci(
                        product["kcal_per_100"],
                        product["protein_g_per_100"],
                        product["fat_g_per_100"],
                        product["carbs_g_per_100"],
                        amount, unit,
                    )
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.session_state["mod02_wynik"] = {
                        "nazwa": product["name"], "ilosc": amount,
                        "jednostka": unit,
                        "podstawa": "100 g" if reference == "g" else "100 ml",
                        "wartosci_na_100": {
                            "kcal": product["kcal_per_100"],
                            "bialko": product["protein_g_per_100"],
                            "tluszcze": product["fat_g_per_100"],
                            "weglowodany": product["carbs_g_per_100"],
                        },
                        **calculated,
                    }
                    st.session_state.pop("mod02_saved_entry_id", None)
                    st.session_state.pop("mod02_saved_signature", None)
                    st.session_state["mod02_widok"] = "wynik"
                    st.rerun()
    with right:
        _wynik()


def show_calculator():
    """Główny widok: po lewej formularz, po prawej wynik; na telefonie kolejno."""
    if "mod02_widok" not in st.session_state:
        st.session_state["mod02_widok"] = "formularz"
    if st.session_state.pop("mod02_przywroc_edycje", False):
        for klucz, wartosc in st.session_state.get("mod02_draft", {}).items():
            st.session_state[klucz] = wartosc

    _style()
    st.markdown("""
        <div class="ct-intro-label">CalorieTracker / kalkulator</div>
        <div class="ct-page-title">Policz swoją porcję</div>
        <div class="ct-page-subtitle">
            Wpisz wartości z etykiety, a kalkulator przeliczy je na wybraną ilość.
        </div>
    """, unsafe_allow_html=True)

    # Trzy sposoby dodawania. Baza i skan sa przygotowane jako widoki informacyjne.
    if "mod02_source" not in st.session_state:
        st.session_state["mod02_source"] = "etykieta"

    with st.container(key="mod02_source"):
        kolumny = st.columns(3, gap="small")
        for kolumna, kod, etykieta in zip(
            kolumny,
            ("etykieta", "baza", "skan"),
            ("✍️ Z etykiety", "📚 Z zapisanych", "📷 Skan etykiety"),
        ):
            with kolumna:
                aktywny = st.session_state["mod02_source"] == kod
                with st.container(key=f"mod02_mode_{'active' if aktywny else 'other'}_{kod}"):
                    if st.button(
                        etykieta,
                        key=f"mod02_switch_{kod}",
                        use_container_width=True,
                    ):
                        st.session_state["mod02_source"] = kod
                        st.session_state["mod02_widok"] = "formularz"
                        st.rerun()

    with st.container(key=f"mod02_layout_{st.session_state['mod02_widok']}"):
        if st.session_state["mod02_source"] == "etykieta":
            lewa, prawa = st.columns([1.08, .92], gap="large", vertical_alignment="top")

            with lewa:
                with st.container(key="mod02_formularz"):
                    st.markdown(
                        '<div class="ct-panel-title">Dane produktu</div>'
                        '<div class="ct-panel-desc">Podaj informacje z opakowania.</div>',
                        unsafe_allow_html=True,
                    )

                    opcja, wybrana_jednostka = st.columns([1.5, 1], gap="small")
                    with opcja:
                        podstawa = st.segmented_control(
                            "Wartości z etykiety dotyczą",
                            ["100 g", "100 ml"],
                            default="100 g",
                            key="mod02_podstawa",
                            on_change=wyczysc_wynik,
                        )
                    jednostki = ["g", "kg"] if podstawa == "100 g" else ["ml", "l"]
                    if st.session_state.get("mod02_jednostka") not in jednostki:
                        st.session_state["mod02_jednostka"] = jednostki[0]
                    with wybrana_jednostka:
                        jednostka = st.selectbox(
                            "Jednostka porcji", jednostki,
                            key="mod02_jednostka",
                            on_change=wyczysc_wynik,
                        )

                    with st.form("mod02_form"):
                        nazwa = st.text_input(
                            "Nazwa produktu",
                            placeholder="Np. skyr pitny waniliowy",
                            key="mod02_nazwa",
                        )
                        st.markdown(f"**Wartości na {podstawa}**")
                        st.caption(
                            "Te dane są sprawdzane niezależnie od wielkości porcji. "
                            "Zmiana gramatury nie zmienia wartości zapisanych na 100 g/ml."
                        )
                        c1, c2 = st.columns(2, gap="small")
                        with c1:
                            kcal = st.number_input(
                                "Kalorie (kcal)", min_value=0.0, step=1.0,
                                format="%.2f", key="mod02_kcal",
                            )
                            bialko = st.number_input(
                                "Białko (g)", min_value=0.0, step=0.1,
                                format="%.2f", key="mod02_bialko",
                            )
                        with c2:
                            tluszcze = st.number_input(
                                "Tłuszcze (g)", min_value=0.0, step=0.1,
                                format="%.2f", key="mod02_tluszcze",
                            )
                            weglowodany = st.number_input(
                                "Węglowodany (g)", min_value=0.0, step=0.1,
                                format="%.2f", key="mod02_weglowodany",
                            )

                        ilosc_key = f"mod02_ilosc_{jednostka}"
                        if ilosc_key not in st.session_state:
                            st.session_state[ilosc_key] = (
                                100.0 if jednostka in ["g", "ml"] else 0.1
                            )
                        ilosc = st.number_input(
                            f"Wielkość porcji ({jednostka})",
                            min_value=0.01, step=0.1, format="%.2f",
                            key=ilosc_key,
                        )
                        st.caption(
                            "Po obliczeniu wartości zostaną przeliczone dla całej porcji. "
                            "Ostrzeżenia o celach dziennych sprawdzimy dopiero przy dodawaniu "
                            "porcji do dziennika."
                        )

                        oblicz = st.form_submit_button(
                            "Oblicz porcję", type="primary",
                            use_container_width=True,
                        )

                    if oblicz:
                        if not nazwa.strip():
                            st.error("Wprowadź nazwę produktu.")
                            wyczysc_wynik()
                        else:
                            try:
                                validate_nutrition_values(
                                    kcal, bialko, tluszcze, weglowodany,
                                    "g" if podstawa == "100 g" else "ml",
                                )
                                wyniki = przelicz_wartosci(
                                    kcal, bialko, tluszcze, weglowodany,
                                    ilosc, jednostka,
                                )
                                st.session_state["mod02_wynik"] = {
                                    "nazwa": nazwa.strip(),
                                    "ilosc": ilosc,
                                    "jednostka": jednostka,
                                    "podstawa": podstawa,
                                    "wartosci_na_100": {
                                        "kcal": float(kcal),
                                        "bialko": float(bialko),
                                        "tluszcze": float(tluszcze),
                                        "weglowodany": float(weglowodany),
                                    },
                                    **wyniki,
                                }
                                st.session_state["mod02_draft"] = {
                                    "mod02_podstawa": podstawa,
                                    "mod02_jednostka": jednostka,
                                    "mod02_nazwa": nazwa,
                                    "mod02_kcal": kcal,
                                    "mod02_bialko": bialko,
                                    "mod02_tluszcze": tluszcze,
                                    "mod02_weglowodany": weglowodany,
                                    ilosc_key: ilosc,
                                }
                                st.session_state.pop("mod02_saved_entry_id", None)
                                st.session_state.pop("mod02_saved_signature", None)
                                st.session_state.pop("mod02_saved_catalog_signature", None)
                                st.session_state["mod02_widok"] = "wynik"
                                st.rerun()
                            except ValueError as blad:
                                st.error(str(blad))
                                wyczysc_wynik()

            with prawa:
                _wynik()

        elif st.session_state["mod02_source"] == "baza":
            _saved_products_view()
        else:
            st.info(
                "Skanowanie etykiet planujemy dodać w kolejnym etapie. "
                "Ta funkcja jeszcze nie rozpoznaje zdjęć."
            )


if __name__ == "__main__":
    show_calculator()
