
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

    # Styl dotyczy tylko kalkulatora - nie zmienia widokow innych modulow.
    st.markdown("""
        <style>
        @keyframes ct-mark-entrance {
            from { opacity: 0; transform: translateY(8px) scale(.93); }
            to { opacity: 1; transform: translateY(0) scale(1); }
        }
        @keyframes ct-mark-breathe {
            0%, 100% { box-shadow: 0 7px 22px rgba(13, 144, 95, .19); }
            50% { box-shadow: 0 9px 28px rgba(13, 144, 95, .32); }
        }
        .ct-hero {
            padding: 22px 24px;
            border: 1px solid rgba(73, 159, 119, .23);
            border-radius: 22px;
            background: linear-gradient(125deg, rgba(28, 155, 101, .12), rgba(54, 118, 188, .055));
            margin: 8px 0 20px;
        }
        .ct-hero-top { display: flex; align-items: center; gap: 16px; }
        .ct-mark {
            width: 58px; height: 58px; flex-shrink: 0;
            border-radius: 18px;
            display: flex; align-items: center; justify-content: center;
            color: #fff; font-size: 19px; font-weight: 850; letter-spacing: -1px;
            background: linear-gradient(140deg, #117c55, #3acc91);
            animation: ct-mark-entrance .55s ease-out both,
                       ct-mark-breathe 3s ease-in-out .55s infinite;
        }
        .ct-eyebrow { font-size: .73rem; font-weight: 750; letter-spacing: .13em; color: #16835d; }
        .ct-heading { font-size: clamp(1.35rem, 3.5vw, 2rem); font-weight: 800; line-height: 1.16; margin: 4px 0 0; }
        .ct-description { font-size: .95rem; line-height: 1.55; opacity: .8; margin: 14px 0 0; max-width: 62ch; }
        .st-key-mod02_formularz [data-testid="stForm"] {
            border: 1px solid rgba(110, 180, 140, .25);
            border-radius: 18px;
            padding: 24px;
            background: rgba(91, 156, 123, .035);
        }
        .st-key-mod02_wyniki [data-testid="stMetric"] {
            background: rgba(70, 150, 110, .085);
            border: 1px solid rgba(110, 180, 140, .22);
            border-radius: 16px;
            padding: 18px;
        }
        .st-key-mod02_wyniki [data-testid="stMetricValue"] {
            font-weight: 750;
        }
        .st-key-mod02_energia [data-testid="stMetric"] {
            background: linear-gradient(125deg, rgba(35, 169, 105, .17), rgba(35, 169, 105, .07));
            border-color: rgba(35, 169, 105, .35);
            padding: 22px;
        }
        .st-key-mod02_energia [data-testid="stMetricValue"] {
            font-size: clamp(1.9rem, 4vw, 2.5rem);
        }
        @media (max-width: 640px) {
            .ct-hero { padding: 17px; border-radius: 17px; margin-top: 2px; }
            .ct-hero-top { gap: 11px; }
            .ct-mark { width: 46px; height: 46px; border-radius: 14px; font-size: 16px; }
            .ct-description { font-size: .87rem; margin-top: 11px; }
            .st-key-mod02_formularz [data-testid="stForm"] { padding: 14px; }
            .st-key-mod02_wyniki [data-testid="stMetric"] { padding: 12px; }
        }
        @media (prefers-reduced-motion: reduce) {
            .ct-mark { animation: none !important; }
        }
        </style>
    """, unsafe_allow_html=True)

    # Lekki, animowany znak CT. Bez zewnetrznych bibliotek i JavaScript.
    st.markdown("""
        <section class="ct-hero" aria-label="Kalkulator CalorieTracker">
          <div class="ct-hero-top">
            <div class="ct-mark" aria-hidden="true">CT</div>
            <div>
              <div class="ct-eyebrow">CALORIETRACKER / KALKULATOR</div>
              <div class="ct-heading">Policz swoją porcję</div>
            </div>
          </div>
          <p class="ct-description">Wpisz wartości z etykiety, ustaw wielkość porcji
          i od razu zobacz kalorie oraz makroskładniki.</p>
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
            st.caption("GOTOWE / WARTOŚCI TWOJEJ PORCJI")
            st.subheader(wynik["nazwa"])
            st.caption(
                f"Wartości dla porcji: {formatuj(wynik['ilosc'])} "
                f"{wynik['jednostka']}"
            )

            with st.container(key="mod02_energia"):
                st.metric(
                    "🔥 Kalorie w porcji",
                    f"{formatuj(wynik['kcal'])} kcal"
                )

            kol1, kol2, kol3 = st.columns(3)
            with kol1:
                st.metric("🥩 Białko", f"{formatuj(wynik['bialko'])} g")
            with kol2:
                st.metric("🥑 Tłuszcze", f"{formatuj(wynik['tluszcze'])} g")
            with kol3:
                st.metric(
                    "🌾 Węglowodany",
                    f"{formatuj(wynik['weglowodany'])} g"
                )

            st.caption("Wszystkie wartości dotyczą wybranej porcji, nie 100 g/ml.")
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
        st.subheader("1. Dane produktu")

        podstawa = st.radio(
            "Wartości na etykiecie podane dla:",
            ["100 g", "100 ml"],
            horizontal=True,
            key="mod02_podstawa",
            on_change=wyczysc_wynik
        )

        st.subheader("2. Wielkość porcji")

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

            st.caption(f"Przepisz wartości z etykiety na {podstawa}")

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
                f"Spożyta ilość ({jednostka})",
                min_value=0.01,
                step=0.1,
                format="%.2f",
                key=ilosc_key
            )

            oblicz = st.form_submit_button(
                "Oblicz moją porcję →",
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
