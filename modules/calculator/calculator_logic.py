
import math


def przelicz_wartosci(kcal, bialko, tluszcze, weglowodany, ilosc, jednostka):
    przeliczniki = {
        "g": 1,
        "kg": 1000,
        "ml": 1,
        "l": 1000
    }

    if jednostka not in przeliczniki:
        raise ValueError("Nieprawidłowa jednostka produktu.")

    dane = {
        "Kalorie": kcal,
        "Białko": bialko,
        "Tłuszcze": tluszcze,
        "Węglowodany": weglowodany,
        "Ilość": ilosc
    }

    for nazwa, wartosc in dane.items():
        try:
            liczba = float(wartosc)
        except (TypeError, ValueError):
            raise ValueError(f"{nazwa}: podaj poprawną liczbę.")

        if not math.isfinite(liczba):
            raise ValueError(f"{nazwa}: nieprawidłowa wartość.")

        if nazwa == "Ilość" and liczba <= 0:
            raise ValueError("Spożyta ilość musi być większa od zera.")

        if nazwa != "Ilość" and liczba < 0:
            raise ValueError(f"{nazwa}: wartość nie może być ujemna.")

    ilosc_podstawowa = ilosc * przeliczniki[jednostka]
    mnoznik = ilosc_podstawowa / 100

    return {
        "kcal": round(kcal * mnoznik, 2),
        "bialko": round(bialko * mnoznik, 2),
        "tluszcze": round(tluszcze * mnoznik, 2),
        "weglowodany": round(weglowodany * mnoznik, 2)
    }


def validate_nutrition_values(kcal, bialko, tluszcze, weglowodany, reference_unit):
    """Validate label nutrition data and estimate whether its energy looks suspicious.

    The mass check is intentionally limited to values declared per 100 g.
    For values per 100 ml, product density is unknown, so no 100 g mass
    restriction can be inferred from the entered volume.
    """
    if reference_unit not in ("g", "ml"):
        raise ValueError("Podstawa wartości musi być równa 'g' albo 'ml'.")

    raw_values = (
        ("Kalorie", kcal),
        ("Białko", bialko),
        ("Tłuszcze", tluszcze),
        ("Węglowodany", weglowodany),
    )
    normalized = []
    for name, value in raw_values:
        if isinstance(value, bool):
            raise ValueError(f"{name}: podaj poprawną liczbę.")
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{name}: podaj poprawną liczbę.")
        if not math.isfinite(number) or number < 0:
            raise ValueError(f"{name}: wartość musi być skończoną liczbą nieujemną.")
        normalized.append(number)

    calories, protein, fat, carbs = normalized
    macro_sum = protein + fat + carbs

    # Small tolerance for label rounding; values above 101 g per 100 g
    # cannot physically fit into 100 g of product.
    if reference_unit == "g" and macro_sum > 101.0:
        raise ValueError(
            "Suma białka, tłuszczów i węglowodanów wynosi "
            f"{macro_sum:.2f} g na 100 g produktu. "
            "To przekracza dopuszczalny margines 101 g. "
            "Sprawdź wartości przepisane z etykiety."
        )

    estimated_kcal = 4.0 * protein + 9.0 * fat + 4.0 * carbs
    difference_kcal = abs(calories - estimated_kcal)
    denominator = max(calories, estimated_kcal)
    difference_ratio = difference_kcal / denominator if denominator > 0 else 0.0

    return {
        "estimated_kcal": round(estimated_kcal, 2),
        "difference_kcal": round(difference_kcal, 2),
        "difference_percent": round(difference_ratio * 100.0, 1),
        "energy_warning": (
            difference_kcal >= 10.0 and difference_ratio >= 0.20
        ),
    }
