@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Tworzenie srodowiska Python...
    python -m venv .venv
    if errorlevel 1 goto error
)

echo Instalowanie wymaganych bibliotek...
".venv\Scripts\python.exe" -m pip install -r modules\requirements.txt
if errorlevel 1 goto error

echo Uruchamianie CalorieTracker...
".venv\Scripts\python.exe" -m streamlit run modules\app.py
goto end

:error
echo.
echo Nie udalo sie uruchomic aplikacji. Sprawdz, czy Python jest zainstalowany.
pause

:end
endlocal
