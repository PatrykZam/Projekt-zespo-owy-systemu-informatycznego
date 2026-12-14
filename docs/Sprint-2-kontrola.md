# Sprint 2 – stan i kontrola przed oddaniem (7.12.2026)

## Zrealizowane w aktualnym `main`
- **MOD-03 / SQLite:** funkcje przechowywania użytkowników, produktów, wpisów i celów; plik `calorietracker.db` tworzy się automatycznie.
- **MOD-01:** formularze prawdziwej rejestracji/logowania, hashowanie haseł, sesja z numerycznym `user_id`.
- **MOD-02:** przeliczanie kcal i makro dla gramów, kilogramów, mililitrów i litrów; dla zalogowanego użytkownika zapis produktu i porcji do SQLite.
- **MOD-04:** dziennik, edycja i usuwanie wpisów, cele, historia (7/14/30 dni), przesyłanie wyniku z kalkulatora.
- Integrację MOD-01–04 zawiera scalony PR #33.

## Zmiany GUI w tym PR
- Nowa strona główna z **rzeczywistym** bilansem dnia pobranym z SQLite: kółko kalorii, trzy paski makro, ostatnie wpisy i szybkie akcje.
- Osobne strony **Kalkulator, Dziennik, Cele i Historia**, obsługiwane z menu bocznego oraz uproszczonej nawigacji mobilnej.
- Nowy dwukolumnowy układ kalkulatora na komputerze (formularz + wynik); tryb mobilny formularza i wyniku.
- Prosta paleta jasna/ciemna; kalorie turkus/niebieski, białko niebieskie, tłuszcze pomarańczowe, węglowodany fioletowe.
- Trzy widoki sposobu dodawania: ręcznie z etykiety, z zapisanych (działa, również wcześniejsze wpisy ręczne), skan etykiety (na razie informacja).
- W celach i historii: kółko kalorii, paski makroskładników oraz wybór konkretnej daty.
- Zachowane funkcje z aktualnego `main`: zapis do SQLite, `wartosci_na_100`, status zapisu, edycja i reset formularza.
- Dodane testy `unittest` obliczeń i warstwy bazy danych.

## Kontrola przed scaleniem
Z głównego folderu projektu:

```powershell
.\.venv\Scripts\python.exe -m compileall -q modules
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m streamlit run modules/app.py
```

W przeglądarce przetestować:
1. Gość otwiera kalkulator, oblicza 250 g produktu z etykiety (100 g).
2. Zmienia `g` na `kg` oraz `100 g` na `100 ml` i sprawdza poprawność wyników.
3. Po obliczeniu klika `Edytuj`; wartości nadal są w polach.
4. Rejestruje nowe konto, wylogowuje się, sprawdza błędne hasło, loguje ponownie poprawnie.
5. Oblicza porcję i zapisuje ją przyciskiem w kalkulatorze; sprawdza wpis i produkt w SQLite przez interfejs.
6. Zapisuje kolejną porcję, przechodzi do dziennika i korzysta z przejęcia wyniku kalkulatora.
7. Dodaje, edytuje i usuwa wpis w dzienniku; sprawdza odświeżenie dziennych sum.
8. Zapisuje i aktualizuje cele; sprawdza historię oraz zmianę daty.
9. Restartuje aplikację i ponownie loguje się — dane powinny pozostać.
10. Tworzy drugie konto i sprawdza, czy nie widzi produktów ani wpisów pierwszego.
11. Sprawdza interfejs i przyciski na telefonie połączonym z tą samą siecią (jasny i ciemny motyw).
12. Po zalogowaniu otwiera stronę główną: kółko i paski powinny odzwierciedlać sumę dzisiejszych wpisów z SQLite.
13. Z menu przechodzi osobno do Kalkulatora, Dziennika, Celów i Historii; na telefonie sprawdza widoczną krótszą nawigację.
14. W historii zmienia datę na poprzedni dzień; widok powinien pokazać dane z tej daty, a nie dzisiejsze.
15. Sprawdza, czy historia i cele nie powodują wyjątków Streamlit przy zmianie daty i przechodzeniu między stronami.

## Istotne informacje
- Na ten moment **nie przeprowadzono w tym środowisku testów aplikacji w działającym Streamlit** — wymagany lokalny smoke test.
- `feature/mod-02-responsive-ui` jest starym branchem, sprzed integracji SQLite; **nie scalać go bezpośrednio do main**.
- Funkcje: skanowanie AI i ponowne używanie zapisanych produktów z katalogu, to kolejne etapy. Nie należy prezentować ich jako działających.
- Przed oddaniem dołączyć zrzuty ekranów: kalkulator desktop, kalkulator telefon, ekran zalogowanego użytkownika i zapis do dziennika.

## Dodatkowe kontrole po 7 grudnia
- **Nowy produkt** czyści nazwę, kcal, trzy makro, porcję i wynik (w tym po zapisie do bazy).
- Wybór jednostki **100 g / 100 ml** nie daje prostokąta ani czerwonych zaznaczeń.
- **Z zapisanych** znajduje również wpis ręczny, np. „Test”; wybór produktu i porcji przelicza wartości.
- W **Dzienniku** szybki zapis z katalogu działa bez ręcznego podawania makro; formularz ręczny pozostaje opcjonalny.
- Na telefonie działa powrót z wyniku do formularza. Sprawdzić przewijanie i nagłówek.
