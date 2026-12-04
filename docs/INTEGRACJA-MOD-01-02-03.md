# Integracja MOD-01, MOD-02 i MOD-03

## Co zostało połączone

- Aplikacja inicjalizuje lokalną bazę SQLite przy uruchomieniu.
- Rejestracja tworzy użytkownika w tabeli `users`; hasło jest zapisywane jako hash PBKDF2.
- Logowanie weryfikuje hasło za pomocą `authenticate_user()` i zapisuje prawdziwy identyfikator konta w sesji Streamlit.
- Kalkulator zachowuje tryb gościa. Zalogowany użytkownik może zapisać obliczoną porcję do `food_entries`.
- Dane produktu są tworzone lub aktualizowane w tabeli `products`, a wpis dziennika zawiera migawkę wartości odżywczych dla porcji.
- Dziennik pokazuje wpisy bieżącego użytkownika, sumuje makroskładniki dla daty i pozwala usuwać własne wpisy.
- Ekran celów zapisuje cele użytkownika, pokazuje dzisiejszy postęp i ostatnią historię.

## Lokalizacja bazy danych

Domyślna lokalizacja pliku jest ustawiona w `modules/database/db.py`:

`calorietracker.db` w głównym folderze repozytorium.

Plik jest wykluczony z Git przez reguły `.gitignore` dla plików `.db`, `.sqlite` i `.sqlite3`.

## Uruchomienie

Z głównego folderu projektu:

```bash
python -m pip install -r modules/requirements.txt
streamlit run modules/app.py
```

Przy pierwszym uruchomieniu tabele zostaną utworzone automatycznie.

## Ręczny test integracyjny

1. Uruchom aplikację i załóż konto.
2. Wyloguj się i spróbuj zalogować z błędnym hasłem — logowanie powinno zostać odrzucone.
3. Zaloguj się poprawnie.
4. W kalkulatorze wprowadź produkt i porcję, a następnie użyj przycisku „Zapisz produkt w dzienniku”.
5. Otwórz „Dziennik żywieniowy” i sprawdź, czy wpis jest widoczny dla wybranej daty.
6. Otwórz „Cele i historia”, zapisz cele i sprawdź podsumowanie.
7. Zamknij i uruchom aplikację ponownie, zaloguj się i potwierdź, że wpisy oraz cele nadal są dostępne.
8. Załóż drugie konto i potwierdź, że nie widzi danych pierwszego użytkownika.

## Zakres

To jest warstwa integracyjna MOD-01/MOD-02/MOD-03 wraz z prostymi ekranami do weryfikacji wpisów i celów. Rozbudowane edytowanie wpisów i pełny MOD-04 mogą być rozwijane osobno.
