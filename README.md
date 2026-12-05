# CalorieTracker

**Prosta i intuicyjna aplikacja do liczenia kalorii oraz makroskładników.**

## O projekcie

CalorieTracker to aplikacja tworzona przez czteroosobowy zespół studentów informatyki w ramach zajęć **„Projekt zespołowy systemu informatycznego”**.

Naszym celem jest stworzenie prostego narzędzia do codziennego monitorowania diety, które będzie wygodną alternatywą dla rozbudowanych aplikacji dietetycznych, kalkulatora i tradycyjnego notatnika.

Stawiamy na **prostotę i wygodę użytkowania**. Aplikacja pozwoli szybko przeliczać wartości odżywcze produktów na dowolną porcję, zapisywać spożyte posiłki oraz kontrolować własne cele żywieniowe — bez zbędnych funkcji i skomplikowanej obsługi.

## Technologie

- **Python + Streamlit** – logika i interfejs aplikacji.
- **SQLite** – lokalna baza danych.
- **GitHub** – zarządzanie projektem i współpraca zespołowa.

## Dokumentacja

Szczegółowy opis projektu oraz wymagania funkcjonalne i niefunkcjonalne:

[Opis projektu i wymagania](docs/wymagania.md)

[User Stories](docs/ORG-02-User-Stories.md)

[Harmonogram](docs/harmonogram.md)

[MOD-03 – Dokumentacja bazy danych SQLite](docs/MOD-03-Baza-Danych.md)

[Integracja MOD-01, MOD-02, MOD-03 i MOD-04](docs/INTEGRACJA-MOD-01-02-03-04.md)

## Uruchomienie aplikacji

Z głównego folderu repozytorium:

```powershell
python -m pip install -r modules/requirements.txt
python -m streamlit run modules/app.py
```

Na Windows możesz również uruchomić plik `Uruchom_CalorieTracker.bat`, który tworzy środowisko `.venv`, instaluje zależności i startuje aplikację.

Przy pierwszym uruchomieniu aplikacja automatycznie utworzy plik `calorietracker.db` w głównym folderze projektu. Plik bazy jest lokalny i nie jest dodawany do repozytorium.

Po zalogowaniu można korzystać z pełnego modułu MOD-04: zapisywać, przeglądać, edytować i usuwać wpisy dziennika, ustawiać cele żywieniowe oraz przeglądać historię. Szczegóły integracji i scenariusz ręcznej weryfikacji znajdują się w [dokumentacji integracji MOD-01–MOD-04](docs/INTEGRACJA-MOD-01-02-03-04.md).

## Status projektu

**W trakcie realizacji**

Planowany termin ukończenia: **22 stycznia 2027 r.**

Projekt ma charakter edukacyjny i demonstracyjny.
