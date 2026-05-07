@echo off
setlocal
cd /d "%~dp0"

echo Starting backend on http://localhost:5000 ...
start "Agri Nova Backend" cmd /k "cd /d ""%~dp0backend"" && ""%~dp0.venv\Scripts\python.exe"" app.py"

echo Starting frontend on http://localhost:5500 ...
start "Agri Nova Frontend" cmd /k "cd /d ""%~dp0frontend"" && ""%~dp0.venv\Scripts\python.exe"" -m http.server 5500"

echo Opening browser...
start "" "http://localhost:5500"

echo Done.
endlocal
