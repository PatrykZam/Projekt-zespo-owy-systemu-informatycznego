# Integracja MOD-01, MOD-02, MOD-03 i MOD-04

## Zakres integracji

Ta gałąź łączy istniejące moduły logowania (MOD-01), kalkulatora (MOD-02), SQLite (MOD-03) i dziennika (MOD-04). MOD-03 pozostaje warstwą dostępu do danych; MOD-04 dopasowuje do niej swój model i interfejs.

- MOD-01 rejestruje i uwierzytelnia użytkowników w SQLite. Po zalogowaniu `st.session_state["user_id"]` przechowuje numeryczny identyfikator konta.
- MOD-02 oblicza wartości odżywcze porcji. Zalogowany użytkownik może zapisać produkt i porcję bezpośrednio z widoku kalkulatora.
- MOD-04 udostępnia dziennik, edycję i usuwanie wpisów, cele dzienne, podsumowanie i historię.
- `modules/app.py` uruchamia bazę i udostępnia jeden ekran MOD-04 z zakładkami „Dziennik”, „Cele dzienne” i „Historia”. Uproszczone, zduplikowane ekrany dziennika i celów z poprzedniej wersji `app.py` zostały zastąpione właściwym widokiem MOD-04.

## Granica MOD-03 / MOD-04

Pliki `modules/database/` nie zostały zmienione w ramach tej integracji. MOD-04 korzysta z publicznych funkcji MOD-03 przez `modules/diary/service.py`.

| Funkcja MOD-04 | Funkcja MOD-03 |
|---|---|
| Odczyt wpisów dnia | `list_food_entries(user_id, consumed_on=...)` |
| Dodanie wpisu | `create_food_entry(...)` |
| Edycja wpisu | `update_food_entry(user_id, entry_id, ...)` |
| Usunięcie wpisu | `delete_food_entry(user_id, entry_id)` |
| Odczyt celów | `get_daily_goals(user_id)` |
| Utworzenie celów | `create_daily_goals(...)` |
| Aktualizacja celów | `update_daily_goals(user_id, ...)` |
| Katalog produktów przy przekazaniu wyniku z kalkulatora | `list_products`, `create_product`, `update_product` |

MOD-04 mapuje nazwy pól pomiędzy widokiem a SQLite:

| Widok MOD-04 | Kolumna MOD-03 |
|---|---|
| `entry_date` | `consumed_on` |
| `amount` | `quantity` |
| `calories` | `kcal` |
| `protein` | `protein_g` |
| `fat` | `fat_g` |
| `carbs` | `carbs_g` |

Wpisy mają liczbowe identyfikatory SQLite. Każda operacja odczytu, edycji i usuwania otrzymuje `user_id` aktualnie zalogowanego użytkownika. MOD-04 nie używa nazwy użytkownika, `demo_user`, UUID ani magazynu awaryjnego w `st.session_state`.

Błędy odczytu i zapisu są pokazywane w interfejsie jako komunikaty. Nie są po cichu zamieniane na zapis demonstracyjny w pamięci.

## Przekazanie wyniku MOD-02 do MOD-04

Wynik kalkulatora znajduje się w `st.session_state["mod02_wynik"]`. MOD-04 rozpoznaje ten format i umożliwia przeniesienie porcji do dziennika bez ponownego wpisywania wartości.

Podczas takiego przekazania:
1. MOD-04 odczytuje nazwę, ilość, jednostkę, wartości porcji oraz wartości odżywcze na 100 g/ml.
2. W katalogu `products` wyszukuje produkt tego użytkownika o tej samej nazwie i jednostce referencyjnej.
3. Jeśli produkt istnieje, aktualizuje jego wartości; w przeciwnym razie tworzy produkt.
4. Tworzy wpis `food_entries` powiązany z produktem i zapisuje wartości odżywcze jako migawkę całej porcji.

Można również użyć przycisku zapisu bezpośrednio w MOD-02. MOD-02 i MOD-04 używają wspólnej sygnatury zapisu (produkt, porcja, makroskładniki, data i użytkownik), aby po przejściu do dziennika nie proponować drugi raz tej samej porcji zapisanej w tej samej dacie przez kalkulator. Osobny, ręczny wpis nadal można dodać niezależnie.

## Dziennik, edycja, cele i historia

- Dziennik odczytuje wpisy dla wybranej daty i zalogowanego użytkownika.
- Wpis można edytować i usuwać; operacje są ograniczone przez `user_id`.
- Wartości odżywcze wpisu są migawką dla całej porcji. Jeśli użytkownik zmienia ilość podczas edycji, formularz pozwala również zmienić wartości odżywcze; warstwa bazy zapisuje podane wartości, nie przelicza ich samodzielnie.
- Jeden użytkownik ma jeden bieżący zestaw celów dziennych. Pierwszy zapis tworzy zestaw, kolejne zapisy aktualizują go.
- Historia agreguje zapisane wpisy według daty z wybranego zakresu (7, 14 lub 30 dni).

Jeśli użytkownik nie ma jeszcze zapisanych celów, interfejs pokazuje wartości domyślne. Są one zapisywane trwale dopiero po użyciu przycisku „Zapisz cele”.

## Lokalizacja bazy i uruchomienie

Domyślny plik SQLite to `calorietracker.db` w głównym folderze repozytorium. Aplikacja wywołuje `init_db()` przy starcie i automatycznie tworzy brakujące tabele. Plik lokalnej bazy jest wykluczony z Git przez `.gitignore`.

Z głównego folderu projektu:

```powershell
python -m pip install -r modules/requirements.txt
python -m streamlit run modules/app.py
```

Na Windows można też uruchomić `Uruchom_CalorieTracker.bat`.

## Ręczna weryfikacja integracji

1. Załóż konto i sprawdź, czy można zalogować się ponownie przy użyciu poprawnego hasła.
2. Zaloguj się jako pierwszy użytkownik i oblicz porcję w MOD-02.
3. Zapisz porcję bezpośrednio w kalkulatorze; sprawdź ją w MOD-04 w zakładce „Dziennik”.
4. Oblicz nową porcję, przejdź do MOD-04 i przenieś wynik kalkulatora z formularza dziennika.
5. Sprawdź, czy w `products` jest produkt, a w `food_entries` odpowiadający mu wpis z `product_id`.
6. Edytuj wpis, usuń wpis i sprawdź, czy podsumowanie dnia oraz historia aktualizują się.
7. Zapisz cele, zmień je i sprawdź, czy po ponownym uruchomieniu aplikacji są nadal dostępne.
8. Załóż drugie konto i potwierdź, że nie widzi produktów, wpisów ani celów pierwszego użytkownika.
9. Sprawdź, czy błędne logowanie jest odrzucane, a błędy bazy wyświetlają komunikat zamiast pozornego zapisu w pamięci.

## Status

Implementacja MOD-03 pozostaje bez zmian. MOD-04 został podłączony do API MOD-03 i głównej nawigacji aplikacji. Integracja jest przygotowana na wskazanej gałęzi do ręcznej weryfikacji; samo uruchomienie Streamlit i przejście pełnego scenariusza na komputerze użytkownika nie zostało przeprowadzone w ramach tej zmiany.