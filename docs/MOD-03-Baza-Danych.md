# MOD-03 – Dokumentacja bazy danych SQLite

**Projekt:** CalorieTracker  
**Moduł:** MOD-03 – Baza danych SQLite  
**Technologie:** Python, SQLite  
**Folder implementacji:** `modules/database/`  
**Powiązane zadania:** DEV-07, DEV-08, DEV-09

## 1. Cel modułu

MOD-03 odpowiada za trwałe przechowywanie danych aplikacji CalorieTracker oraz udostępnienie pozostałym modułom funkcji do ich zapisywania, odczytywania, aktualizowania i usuwania.

Warstwa bazy danych jest oddzielona od interfejsu Streamlit. Pozostałe moduły mogą korzystać z funkcji Pythona bez konieczności samodzielnego budowania zapytań SQL.

## 2. Zakres zrealizowanych funkcjonalności

| Zadanie | Zakres | Rezultat |
|---|---|---|
| DEV-07 | Schemat lokalnej bazy SQLite | Tabele użytkowników, produktów, wpisów żywieniowych i celów |
| DEV-08 | Operacje CRUD | Funkcje tworzenia, odczytu, edycji i usuwania danych |
| DEV-09 | Powiązanie danych z użytkownikiem | Klucze obce, filtrowanie po użytkowniku i kontrola własności danych |

Moduł udostępnia:
- inicjalizację bazy i tworzenie schematu;
- rejestrację użytkowników oraz weryfikację danych logowania;
- zarządzanie produktami użytkownika;
- zarządzanie wpisami dziennika żywieniowego;
- tworzenie, odczyt, aktualizację i usuwanie dziennych celów żywieniowych.

## 3. Struktura bazy danych

Domyślny plik bazy danych to `calorietracker.db`, umieszczany w głównym folderze projektu. Schemat jest tworzony przez `init_db()`. Inicjalizacja jest bezpieczna do ponownego wywołania, ponieważ tabele, indeksy i wyzwalacze powstają z użyciem `IF NOT EXISTS`.

### 3.1 Tabele

#### `users` – użytkownicy

| Kolumna | Znaczenie |
|---|---|
| `id` | Klucz główny użytkownika |
| `username` | Nazwa użytkownika, unikalna bez rozróżniania wielkości liter |
| `password_hash` | Hash hasła, nigdy zwykły tekst |
| `created_at` | Data utworzenia konta |

#### `products` – produkty użytkownika

| Kolumna | Znaczenie |
|---|---|
| `id` | Klucz główny produktu |
| `user_id` | Właściciel produktu – klucz obcy do `users` |
| `name` | Nazwa produktu |
| `reference_unit` | Jednostka wartości z etykiety: `g` albo `ml` |
| `kcal_per_100` | Kalorie na 100 g lub 100 ml |
| `protein_g_per_100` | Białko na 100 g lub 100 ml |
| `fat_g_per_100` | Tłuszcze na 100 g lub 100 ml |
| `carbs_g_per_100` | Węglowodany na 100 g lub 100 ml |
| `created_at`, `updated_at` | Daty utworzenia i ostatniej aktualizacji |

#### `food_entries` – wpisy dziennika żywieniowego

| Kolumna | Znaczenie |
|---|---|
| `id` | Klucz główny wpisu |
| `user_id` | Właściciel wpisu – klucz obcy do `users` |
| `product_id` | Opcjonalne powiązanie z produktem |
| `product_name` | Nazwa produktu zapisana we wpisie |
| `consumed_on` | Data spożycia w formacie `RRRR-MM-DD` |
| `quantity`, `unit` | Ilość i jednostka: `g`, `kg`, `ml` albo `l` |
| `kcal` | Kalorie dla całej zapisanej porcji |
| `protein_g`, `fat_g`, `carbs_g` | Makroskładniki dla całej zapisanej porcji |
| `created_at`, `updated_at` | Daty utworzenia i ostatniej aktualizacji |

Wartości odżywcze we wpisie są **migawką (snapshotem) dla całej spożytej porcji**, a nie wartościami na 100 g/ml. Dzięki temu wcześniejszy wpis zachowuje zapisane wartości także wtedy, gdy później zmieni się produkt w katalogu.

#### `daily_goals` – dzienne cele użytkownika

| Kolumna | Znaczenie |
|---|---|
| `id` | Klucz główny zestawu celów |
| `user_id` | Użytkownik, do którego należą cele; kolumna jest unikalna |
| `calories` | Cel kalorii |
| `protein_g` | Cel białka |
| `fat_g` | Cel tłuszczów |
| `carbs_g` | Cel węglowodanów |
| `created_at`, `updated_at` | Daty utworzenia i ostatniej aktualizacji |

W aktualnym modelu jeden użytkownik ma **jeden bieżący zestaw celów dziennych**. Cele nie są osobną historią przypisaną do poszczególnych dat.

### 3.2 Relacje między tabelami

```mermaid
erDiagram
    users ||--o{ products : posiada
    users ||--o{ food_entries : zapisuje
    users ||--o| daily_goals : ustawia
    products o|--o{ food_entries : "opcjonalne powiązanie"
```

- Jeden użytkownik może mieć wiele produktów.
- Jeden użytkownik może mieć wiele wpisów żywieniowych.
- Jeden użytkownik może mieć zero lub jeden zestaw celów.
- Wpis może wskazywać produkt, ale może też zawierać wyłącznie zapisane dane produktu.

## 4. Integralność i bezpieczeństwo danych

Schemat i funkcje warstwy bazy danych stosują następujące zabezpieczenia:

- **Klucze obce** – produkty, wpisy i cele są powiązane z istniejącym użytkownikiem.
- **Izolacja użytkowników** – operacje odczytu, edycji i usuwania danych sprawdzają identyfikator właściciela.
- **Ograniczenia CHECK** – baza odrzuca m.in. puste nazwy, nieobsługiwane jednostki, ilość równą zero i ujemne wartości odżywcze.
- **Unikalność** – nazwa użytkownika jest unikalna bez względu na wielkość liter; jeden użytkownik może mieć jeden zestaw celów.
- **Haszowanie haseł** – hasła są przetwarzane za pomocą PBKDF2-HMAC-SHA256 z losową solą (16 bajtów) i 600 000 iteracji. Funkcja logowania nie zwraca hasha hasła.
- **Wyzwalacze SQLite** – baza blokuje powiązanie wpisu z produktem należącym do innego użytkownika oraz niezgodne pary jednostek, np. produktu o jednostce referencyjnej `g` z wpisem w `ml`.
- **Usuwanie produktu** – po usunięciu produktu jego wcześniejsze wpisy zachowują migawkę danych, a `product_id` zostaje ustawione na `NULL`.
- **Usuwanie użytkownika** – powiązane produkty, wpisy i cele są usuwane kaskadowo.

Dodatkowo utworzone są indeksy przyspieszające wyszukiwanie produktów użytkownika, wpisów według użytkownika i daty oraz wpisów według identyfikatora produktu.

## 5. Organizacja kodu

| Plik | Odpowiedzialność |
|---|---|
| `modules/database/db.py` | Ścieżka do bazy, połączenie SQLite, schemat i inicjalizacja |
| `modules/database/users.py` | Rejestracja i uwierzytelnianie użytkowników |
| `modules/database/products.py` | Operacje CRUD na produktach |
| `modules/database/entries.py` | Operacje CRUD na wpisach dziennika |
| `modules/database/goals.py` | Operacje CRUD na celach |
| `modules/database/__init__.py` | Publiczne funkcje dostępne przez pakiet `modules.database` |

Połączenie SQLite włącza kontrolę kluczy obcych (`PRAGMA foreign_keys = ON`), ustawia wiersze jako obiekty dostępne po nazwach kolumn i konfiguruje limit oczekiwania na blokadę. Funkcje zapisujące korzystają z transakcji.

## 6. Publiczne API modułu

Funkcje są eksportowane z pakietu `modules.database`.

### 6.1 Połączenie i inicjalizacja

| Funkcja | Działanie |
|---|---|
| `init_db(db_path=None)` | Tworzy tabele, indeksy i wyzwalacze, jeśli ich jeszcze nie ma |
| `get_connection(db_path=None)` | Otwiera skonfigurowane połączenie SQLite |
| `DB_PATH` | Domyślna ścieżka do pliku bazy |

Parametr `db_path` pozwala wskazać inną lokalizację pliku bazy.

### 6.2 Użytkownicy

| Funkcja | Działanie |
|---|---|
| `register_user(username, password, db_path=None)` | Rejestruje konto i zwraca jego identyfikator |
| `authenticate_user(username, password, db_path=None)` | Zwraca słownik z `id` i `username` albo `None` dla błędnych danych |

### 6.3 Produkty

| Funkcja | Działanie |
|---|---|
| `create_product(...)` | Dodaje produkt i zwraca jego identyfikator |
| `get_product(user_id, product_id, ...)` | Pobiera produkt należący do użytkownika |
| `list_products(user_id, search=None, ...)` | Zwraca produkty użytkownika; opcjonalnie filtruje nazwę |
| `update_product(user_id, product_id, ...)` | Aktualizuje przekazane pola produktu |
| `delete_product(user_id, product_id, ...)` | Usuwa produkt użytkownika |

Podczas tworzenia produktu wartości odżywcze są podawane na 100 g albo 100 ml, zgodnie z `reference_unit`.

### 6.4 Wpisy żywieniowe

| Funkcja | Działanie |
|---|---|
| `create_food_entry(...)` | Dodaje wpis i zwraca jego identyfikator |
| `get_food_entry(user_id, entry_id, ...)` | Pobiera wpis należący do użytkownika |
| `list_food_entries(user_id, consumed_on=None, ...)` | Zwraca wpisy użytkownika, opcjonalnie dla wybranej daty |
| `update_food_entry(user_id, entry_id, ...)` | Aktualizuje przekazane pola wpisu |
| `delete_food_entry(user_id, entry_id, ...)` | Usuwa wpis użytkownika |

Wpis przechowuje wartości odżywcze dla całej porcji. **Przeliczenie wartości po zmianie ilości wykonuje kod wywołujący**, a następnie przekazuje nowe wartości do `update_food_entry()`. Sama funkcja bazy aktualizuje tylko te pola, które otrzyma.

### 6.5 Cele żywieniowe

| Funkcja | Działanie |
|---|---|
| `create_daily_goals(...)` | Tworzy zestaw celów użytkownika |
| `get_daily_goals(user_id, ...)` | Pobiera cele albo zwraca `None` |
| `update_daily_goals(user_id, ...)` | Aktualizuje przekazane wartości celów |
| `delete_daily_goals(user_id, ...)` | Usuwa zestaw celów użytkownika |

Wartość `None` w aktualizacji oznacza pozostawienie pola bez zmian; zero jest poprawną wartością celu.

### 6.6 Sposób zwracania wyników i błędy

- Funkcje `create_...` zwracają identyfikator nowego rekordu.
- Funkcje `get_...` zwracają słownik albo `None`, gdy rekordu nie ma lub nie należy do wskazanego użytkownika.
- Funkcje `list_...` zwracają listę słowników.
- Funkcje `update_...` i `delete_...` zwracają `True`, gdy zmieniono/usunięto rekord, albo `False`, gdy rekord nie istnieje lub nie należy do użytkownika.
- Niepoprawne dane wejściowe są zgłaszane jako `ValueError`.
- Próba utworzenia drugiego konta o tej samej nazwie lub drugiego zestawu celów dla użytkownika również kończy się `ValueError`.

## 7. Przykład użycia

Poniższy przykład pokazuje kolejność wywołań warstwy bazy danych. Jest to przykład kodu dla innych modułów, a nie osobny interfejs użytkownika.

```python
from pathlib import Path

from modules.database import (
    init_db,
    register_user,
    create_product,
    create_food_entry,
    list_food_entries,
    create_daily_goals,
    get_daily_goals,
)

# Oddzielny plik demonstracyjny – nie używamy danych aplikacji.
demo_db = Path("calorietracker-demo.db")

# 1. Przygotowanie struktury demonstracyjnej bazy.
init_db(db_path=demo_db)

# 2. Rejestracja użytkownika – zapamiętujemy zwrócone ID.
user_id = register_user(
    "jan_demo",
    "PrzykladoweHaslo123",
    db_path=demo_db,
)

# 3. Zapis produktu z wartościami na 100 g.
product_id = create_product(
    user_id=user_id,
    name="Płatki owsiane",
    reference_unit="g",
    kcal_per_100=370,
    protein_g_per_100=13,
    fat_g_per_100=7,
    carbs_g_per_100=62,
    db_path=demo_db,
)

# 4. Zapis porcji. Wpis zawiera wartości dla całych 50 g.
create_food_entry(
    user_id=user_id,
    product_id=product_id,
    product_name="Płatki owsiane",
    consumed_on="2026-11-30",
    quantity=50,
    unit="g",
    kcal=185,
    protein_g=6.5,
    fat_g=3.5,
    carbs_g=31,
    db_path=demo_db,
)

# 5. Odczyt wpisów użytkownika z wybranego dnia.
entries = list_food_entries(
    user_id,
    consumed_on="2026-11-30",
    db_path=demo_db,
)

# 6. Zapis i odczyt dziennych celów.
create_daily_goals(
    user_id=user_id,
    calories=2200,
    protein_g=140,
    fat_g=70,
    carbs_g=250,
    db_path=demo_db,
)
goals = get_daily_goals(user_id, db_path=demo_db)
```

Przykład zapisuje dane do osobnego pliku `calorietracker-demo.db`, aby nie zmieniać właściwej bazy aplikacji. Uruchom go pierwszy raz na nowym pliku; ponowne wykonanie rejestracji z tą samą nazwą użytkownika zwróci błąd o zajętej nazwie. Przed kolejną próbą można użyć nowej nazwy użytkownika albo usunąć wyłącznie plik demonstracyjny.

## 8. Uruchomienie modułu

1. Otwórz główny folder projektu w terminalu.
2. Aktywuj środowisko wirtualne projektu.
3. Upewnij się, że dostępny jest Python.
4. Zainicjalizuj bazę z poziomu kodu:

```python
from modules.database import init_db

init_db()
```

Po inicjalizacji w głównym folderze projektu pojawi się plik `calorietracker.db`. Plik ten zawiera lokalne dane aplikacji i nie powinien być ręcznie edytowany podczas normalnej pracy programu.

## 9. Granice odpowiedzialności i dalsza integracja

MOD-03 dostarcza warstwę trwałego zapisu i odczytu danych. Sam moduł nie zawiera formularzy Streamlit ani ekranów aplikacji.

Do dalszego etapu projektu pozostaje:
- podłączenie rejestracji i logowania z MOD-01 do `register_user()` i `authenticate_user()`;
- podłączenie kalkulatora MOD-02 z zapisem produktu i wpisu;
- wykorzystanie funkcji wpisów i celów w dzienniku MOD-04;
- uruchomienie wspólnych testów integracyjnych zgodnie z zadaniem TEST-01.

Warstwa bazy nie wylicza automatycznie kalorii i makroskładników na podstawie ilości – przyjmuje już przeliczone wartości. W przypadku edycji ilości wpisu moduł wywołujący powinien ponownie wykonać obliczenia i przesłać nowe wartości.

## 10. Weryfikacja i status

Podczas prac nad MOD-03 przeprowadzono lokalną weryfikację funkcji schematu, użytkowników, produktów, wpisów i celów. Ostatni wynik przed usunięciem pomocniczych plików testowych wynosił **46 zaliczonych testów oraz 17 zaliczonych podtestów**.

Pliki testów jednostkowych zostały następnie usunięte z gałęzi MOD-03, ponieważ nie są wymienione jako osobny rezultat DEV-07–DEV-09 i nie występowały w katalogach analogicznych gałęzi MOD-01/MOD-02. Nie oznacza to rezygnacji z testowania całej aplikacji: zadanie zespołowe **TEST-01** z dokumentu Dev Tasks nadal obejmuje m.in. sprawdzenie zapisu i odczytu danych podczas integracji.

## 11. Przygotowanie do prezentacji modułu

### Proponowana kolejność prezentacji (około 5–7 minut)

1. **Cel (30–45 s):** wyjaśnij, że baza przechowuje konta, katalog produktów, wpisy żywieniowe i cele.
2. **Schemat (1–2 min):** pokaż cztery tabele i relacje. Wskaż, że użytkownik jest właścicielem swoich produktów, wpisów i celów.
3. **Bezpieczeństwo i spójność (1 min):** pokaż hashowanie haseł, klucze obce, ograniczenia CHECK oraz wyzwalacze weryfikujące właściciela produktu i jednostki.
4. **Operacje (1–2 min):** pokaż API: utworzenie użytkownika, zapis produktu, zapis wpisu i odczyt wpisów.
5. **Granica modułu (30–45 s):** powiedz, że baza zapisuje gotowe wartości odżywcze, a obliczenia wykonuje kalkulator; połączenie ekranów aplikacji będzie częścią integracji.

### Najważniejsze zdania do zapamiętania

- SQLite jest lokalną bazą plikową – nie wymaga uruchamiania osobnego serwera.
- Każdy rekord produktu, wpisu i celu jest powiązany z identyfikatorem użytkownika.
- Wpis żywieniowy przechowuje migawkę wartości dla zjedzonej porcji, więc późniejsza zmiana produktu nie zmienia historii.
- Klucze obce i wyzwalacze chronią spójność relacji.
- Warstwa bazy udostępnia funkcje Pythona, dzięki czemu pozostałe moduły nie muszą pisać własnych zapytań SQL.

### Pytania, które może zadać prowadzący

**Dlaczego SQLite?**  
Ponieważ aplikacja ma działać lokalnie, a SQLite przechowuje dane w jednym pliku i nie wymaga osobnego serwera bazy danych.

**Jak zapobiegacie dostępowi do cudzych danych?**  
Operacje odczytu, edycji i usuwania filtrują dane zarówno po identyfikatorze rekordu, jak i identyfikatorze użytkownika. Dodatkowo relacje w bazie oraz wyzwalacze kontrolują powiązania.

**Dlaczego zapisujecie wartości odżywcze także we wpisie, skoro istnieje tabela produktów?**  
Wpis jest historyczną migawką porcji z danego dnia. Zmiana danych produktu w przyszłości nie powinna zmienić historii spożycia.

**Co dzieje się po usunięciu produktu?**  
Produkt znika z katalogu, ale wpisy historyczne zachowują nazwę i wartości odżywcze; powiązanie `product_id` zostaje wyzerowane do `NULL`.

**Czy baza sama oblicza kalorie dla porcji?**  
Nie. Kalkulator wykonuje obliczenie, a baza zapisuje otrzymane wartości. To celowy podział odpowiedzialności pomiędzy modułami.

**Czy cele mają historię dla każdego dnia?**  
Nie w aktualnym schemacie. Jeden użytkownik ma jeden bieżący zestaw celów dziennych.

**Czy cały projekt jest już zintegrowany?**  
Nie. MOD-03 udostępnia gotowe funkcje bazy danych. Połączenie ich z interfejsem logowania, kalkulatorem i dziennikiem oraz końcowa weryfikacja są osobnym etapem zespołowym.

---
**Status MOD-03:** funkcjonalna warstwa bazy danych i jej API są przygotowane. Integracja z pozostałymi modułami oraz testy końcowe TEST-01 pozostają poza zakresem samodzielnego MOD-03.
