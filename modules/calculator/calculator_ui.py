
from html import escape

import streamlit as st
from modules.calculator.calculator_logic import przelicz_wartosci


def formatuj(liczba):
    return f"{liczba:.2f}".replace(".", ",").rstrip("0").rstrip(",")


def wyczysc_wynik():
    st.session_state.pop("mod02_wynik", None)


def show_calculator():
    if "mod02_widok" not in st.session_state:
        st.session_state["mod02_widok"] = "formularz"

    # Streamlit usuwa stan pól, które nie są wyświetlane.
    # Po wejściu w edycję przywracamy dane z niezależnej kopii.
    if st.session_state.pop("mod02_przywroc_edycje", False):
        for klucz, wartosc in st.session_state.get("mod02_draft", {}).items():
            st.session_state[klucz] = wartosc

    # Jedna spokojna paleta dla motywu jasnego i ciemnego.
    # Bialko: niebieski, tluszcz: pomaranczowy, weglowodany: fiolet.
    # Kalorie: subtelny gradient turkus -> niebieski (bez neonowych poswiat).
    st.markdown("""
        <style>
        @keyframes ct-appear {
            from { opacity: 0; transform: translateY(5px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .stMainBlockContainer {
            max-width: 1080px !important;
        }
        .ct-title-row {
            display: flex;
            align-items: center;
            gap: 16px;
            padding: 5px 0 16px;
            margin: 0 0 20px;
            border-bottom: 1px solid rgba(126, 142, 159, .18);
            animation: ct-appear .35s ease-out both;
        }
        .ct-mark {
            width: 52px; height: 52px; flex-shrink: 0;
            border-radius: 15px;
            display: flex; align-items: center; justify-content: center;
            color: white; font-size: 17px; font-weight: 800; letter-spacing: -.05em;
            background: linear-gradient(135deg, #0d9488, #2563eb);
        }
        .ct-overline {
            color: #0d9488;
            font-size: .73rem;
            letter-spacing: .10em;
            text-transform: uppercase;
            font-weight: 750;
            margin-bottom: 4px;
        }
        .ct-heading {
            font-size: clamp(1.55rem, 3.2vw, 2.15rem);
            font-weight: 780;
            line-height: 1.15;
            letter-spacing: -.035em;
            margin: 0;
        }
        .ct-subtitle { opacity: .73; font-size: .93rem; margin-top: 6px; line-height: 1.45; }
        .st-key-mod02_formularz [data-testid="stForm"] {
            border: 1px solid rgba(126, 142, 159, .20);
            border-radius: 18px;
            padding: 25px;
            background: rgba(130, 146, 160, .045);
        }
        .st-key-mod02_formularz button[role="tab"][aria-selected="true"] {
            color: #0d9488;
        }
        .st-key-mod02_formularz [data-baseweb="tab-highlight"] {
            background: #0d9488;
        }
        .st-key-mod02_formularz button[kind="primary"],
        .st-key-mod02_wyniki button[kind="primary"] {
            border: 0;
            background: linear-gradient(105deg, #0d9488, #2563eb);
            color: white;
        }
        .st-key-mod02_formularz button[kind="primary"]:hover,
        .st-key-mod02_wyniki button[kind="primary"]:hover {
            filter: brightness(.96);
        }
        .ct-result-name {
            font-size: clamp(1.3rem, 3vw, 1.9rem);
            font-weight: 760; letter-spacing: -.02em;
            overflow-wrap: anywhere;
        }
        .ct-result-portion { opacity: .68; margin: 3px 0 18px; font-size: .91rem; }
        .ct-energy-panel {
            padding: 26px 26px;
            border-radius: 20px;
            border: 1px solid rgba(13, 148, 136, .24);
            background: linear-gradient(110deg, rgba(13, 148, 136, .125), rgba(37, 99, 235, .09));
            margin-bottom: 15px;
        }
        .ct-energy-label {
            font-size: .85rem;
            letter-spacing: .01em;
            font-weight: 650;
            opacity: .8;
            margin-bottom: 9px;
        }
        .ct-energy-number {
            font-size: clamp(2.35rem, 5vw, 3.2rem);
            font-weight: 800; line-height: 1.05;
            letter-spacing: -.045em;
            font-variant-numeric: tabular-nums;
        }
        .ct-energy-unit { font-size: 1.15rem; font-weight: 550; opacity: .8; }
        .ct-energy-note { font-size: .81rem; opacity: .67; margin-top: 10px; }
        .ct-macro-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
        .ct-macro {
            border: 1px solid rgba(126, 142, 159, .19);
            border-radius: 16px;
            background: rgba(130, 146, 160, .045);
            padding: 17px 18px;
            min-width: 0;
        }
        .ct-macro-header { display: flex; align-items: center; gap: 9px; font-size: .89rem; opacity: .82; }
        .ct-macro-dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
        .ct-macro-value { font-size: 1.62rem; font-weight: 770; letter-spacing: -.035em; margin-top: 10px; }
        .ct-macro-unit { font-size: .9rem; font-weight: 500; opacity: .7; }
        .ct-protein .ct-macro-dot { background: #3b82f6; }
        .ct-fat .ct-macro-dot { background: #f59e0b; }
        .ct-carbs .ct-macro-dot { background: #a855f7; }
        .ct-macro-line { width: 36px; height: 3px; border-radius: 5px; margin-top: 13px; }
        .ct-protein .ct-macro-line { background: #3b82f6; }
        .ct-fat .ct-macro-line { background: #f59e0b; }
        .ct-carbs .ct-macro-line { background: #a855f7; }
        .ct-source-hint { font-size: .83rem; opacity: .7; margin: 4px 0 16px; }
        @media (max-width: 650px) {
            .stMainBlockContainer { padding-left: 1rem !important; padding-right: 1rem !important; }
            .ct-title-row { gap: 11px; margin-bottom: 15px; }
            .ct-mark { width: 43px; height: 43px; border-radius: 12px; }
            .ct-subtitle { font-size: .83rem; }
            .st-key-mod02_formularz [data-testid="stForm"] { padding: 14px; }
            .ct-energy-panel { padding: 21px; border-radius: 16px; }
            .ct-macro-grid { grid-template-columns: 1fr; gap: 9px; }
            .ct-macro { display: grid; grid-template-columns: 1fr auto; align-items: center; padding: 13px 15px; }
            .ct-macro-value { margin-top: 0; font-size: 1.4rem; }
            .ct-macro-line { grid-column: 1 / -1; margin-top: 7px; }
        }
        @media (prefers-reduced-motion: reduce) {
            .ct-title-row { animation: none; }
        }
        </style>
    """, unsafe_allow_html=True)

    st.markdown("""
        <section class="ct-title-row" aria-label="Kalkulator CalorieTracker">
          <div class="ct-mark" aria-hidden="true">CT</div>
          <div>
            <div class="ct-overline">CalorieTracker / kalkulator</div>
            <div class="ct-heading">Policz swoją porcję</div>
            <div class="ct-subtitle">Wartości z etykiety, przeliczone na Twoją porcję.</div>
          </div>
        </section>
    """, unsafe_allow_html=True)

    # Na telefonie i komputerze wynik ma własny widok,
    # zamiast pojawiać się pod długim formularzem.
    if (
        st.session_state["mod02_widok"] == "wynik"
        and "mod02_wynik" in st.session_state
    ):
        wynik = st.session_state["mod02_wynik"]

        with st.container(key="mod02_wyniki"):
            # Escape product name before rendering HTML.
            produkt = escape(str(wynik["nazwa"]))
            porcja = escape(f"{formatuj(wynik['ilosc'])} {wynik['jednostka']}")

            st.markdown(
                '<div class="ct-overline">Gotowe / wynik obliczeń</div>'
                f'<div class="ct-result-name">{produkt}</div>'
                f'<div class="ct-result-portion">Wartości dla porcji: {porcja}</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f"""
                <div class="ct-energy-panel">
                    <div class="ct-energy-label">Kalorie w porcji</div>
                    <div class="ct-energy-number">{formatuj(wynik['kcal'])}
                        <span class="ct-energy-unit">kcal</span>
                    </div>
                    <div class="ct-energy-note">Obliczono na podstawie wartości z etykiety</div>
                </div>
                <div class="ct-macro-grid" aria-label="Makroskładniki porcji">
                    <div class="ct-macro ct-protein">
                        <div class="ct-macro-header"><span class="ct-macro-dot"></span>Białko</div>
                        <div class="ct-macro-value">{formatuj(wynik['bialko'])}
                            <span class="ct-macro-unit">g</span>
                        </div>
                        <div class="ct-macro-line"></div>
                    </div>
                    <div class="ct-macro ct-fat">
                        <div class="ct-macro-header"><span class="ct-macro-dot"></span>Tłuszcze</div>
                        <div class="ct-macro-value">{formatuj(wynik['tluszcze'])}
                            <span class="ct-macro-unit">g</span>
                        </div>
                        <div class="ct-macro-line"></div>
                    </div>
                    <div class="ct-macro ct-carbs">
                        <div class="ct-macro-header"><span class="ct-macro-dot"></span>Węglowodany</div>
                        <div class="ct-macro-value">{formatuj(wynik['weglowodany'])}
                            <span class="ct-macro-unit">g</span>
                        </div>
                        <div class="ct-macro-line"></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.caption("Wyniki dotyczą wybranej porcji, nie 100 g/ml.")
            st.divider()
            edycja, nowy = st.columns(2)

            with edycja:
                if st.button(
                    "✏️ Edytuj produkt",
                    use_container_width=True,
                    key="mod02_edytuj"
                ):
                    st.session_state["mod02_widok"] = "formularz"
                    st.session_state["mod02_przywroc_edycje"] = True
                    st.rerun()

            with nowy:
                if st.button(
                    "➕ Nowy produkt",
                    use_container_width=True,
                    type="primary",
                    key="mod02_nowy"
                ):
                    wyczysc_wynik()
                    st.session_state.pop("mod02_draft", None)
                    st.session_state.pop("mod02_przywroc_edycje", None)
                    for klucz in [
                        "mod02_podstawa", "mod02_jednostka",
                        "mod02_nazwa", "mod02_kcal", "mod02_bialko",
                        "mod02_tluszcze", "mod02_weglowodany",
                        "mod02_ilosc_g", "mod02_ilosc_kg",
                        "mod02_ilosc_ml", "mod02_ilosc_l"
                    ]:
                        st.session_state.pop(klucz, None)
                    st.session_state["mod02_widok"] = "formularz"
                    st.rerun()

        return

    with st.container(key="mod02_formularz"):
        z_etykiety, z_bazy, skan = st.tabs(
            ["✍️ Z etykiety", "📚 Z bazy", "📷 Skan etykiety"]
        )
        with z_bazy:
            st.info(
                "Wyszukiwanie zapisanych produktów udostępnimy po integracji "
                "katalogu użytkownika z bazą SQLite."
            )
        with skan:
            st.info(
                "Skanowanie etykiety ze zdjęcia jest planowane. "
                "Na razie przepisz wartości ręcznie."
            )
        with z_etykiety:
            st.markdown(
                '<div class="ct-source-hint">Podaj dane z opakowania i ilość produktu.</div>',
                unsafe_allow_html=True,
            )
            st.markdown("#### Jednostka wartości z etykiety")

            podstawa = st.radio(
                "Wartości na etykiecie podane dla:",
                ["100 g", "100 ml"],
                horizontal=True,
                key="mod02_podstawa",
                on_change=wyczysc_wynik
            )

            st.markdown("#### Jednostka porcji")

            if podstawa == "100 g":
                jednostki = ["g", "kg"]
            else:
                jednostki = ["ml", "l"]

            jednostka = st.selectbox(
                "Jednostka spożytej ilości",
                jednostki,
                key="mod02_jednostka",
                on_change=wyczysc_wynik
            )

            with st.form("mod02_form"):
                nazwa = st.text_input(
                    "Nazwa produktu",
                    placeholder="Np. Skyr pitny waniliowy",
                    key="mod02_nazwa"
                )

                st.markdown(f"**Wartości odżywcze na {podstawa}**")

                col1, col2 = st.columns(2)

                with col1:
                    kcal = st.number_input(
                        "Kalorie (kcal)",
                        key="mod02_kcal",
                        min_value=0.0,
                        step=1.0,
                        format="%.2f"
                    )
                    bialko = st.number_input(
                        "Białko (g)",
                        key="mod02_bialko",
                        min_value=0.0,
                        step=0.1,
                        format="%.2f"
                    )

                with col2:
                    tluszcze = st.number_input(
                        "Tłuszcze (g)",
                        key="mod02_tluszcze",
                        min_value=0.0,
                        step=0.1,
                        format="%.2f"
                    )
                    weglowodany = st.number_input(
                        "Węglowodany (g)",
                        key="mod02_weglowodany",
                        min_value=0.0,
                        step=0.1,
                        format="%.2f"
                    )

                domyslna_ilosc = (
                    100.0 if jednostka in ["g", "ml"] else 0.1
                )

                ilosc_key = f"mod02_ilosc_{jednostka}"
                if ilosc_key not in st.session_state:
                    st.session_state[ilosc_key] = domyslna_ilosc

                ilosc = st.number_input(
                    f"Ilość produktu ({jednostka})",
                    min_value=0.01,
                    step=0.1,
                    format="%.2f",
                    key=ilosc_key
                )

                oblicz = st.form_submit_button(
                    "Oblicz wartości porcji →",
                    type="primary",
                    use_container_width=True
                )

    if oblicz:
        if not nazwa.strip():
            st.error("Wprowadź nazwę produktu.")
            wyczysc_wynik()
        else:
            try:
                wyniki = przelicz_wartosci(
                    kcal,
                    bialko,
                    tluszcze,
                    weglowodany,
                    ilosc,
                    jednostka
                )

                st.session_state["mod02_wynik"] = {
                    "nazwa": nazwa.strip(),
                    "ilosc": ilosc,
                    "jednostka": jednostka,
                    "podstawa": podstawa,
                    **wyniki
                }
                # Kopia oryginalnych danych pozwala później edytować produkt.
                # To osobny stan, niepowiązany z polami formularza.
                st.session_state["mod02_draft"] = {
                    "mod02_podstawa": podstawa,
                    "mod02_jednostka": jednostka,
                    "mod02_nazwa": nazwa,
                    "mod02_kcal": kcal,
                    "mod02_bialko": bialko,
                    "mod02_tluszcze": tluszcze,
                    "mod02_weglowodany": weglowodany,
                    f"mod02_ilosc_{jednostka}": ilosc
                }
                st.session_state["mod02_widok"] = "wynik"
                st.rerun()

            except ValueError as blad:
                st.error(str(blad))
                wyczysc_wynik()



if __name__ == "__main__":
    show_calculator()
