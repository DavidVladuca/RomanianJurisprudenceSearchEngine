@echo off
title JurisFilter
echo.
echo  =============================================
echo   JurisFilter - Cautare Jurisprudenta
echo  =============================================
echo.

REM Check Python
python --version > nul 2>&1
if errorlevel 1 (
    echo  [EROARE] Python nu este instalat.
    echo  Descarcati Python de la https://www.python.org/downloads/
    echo  Asigurati-va ca bifati "Add Python to PATH" la instalare.
    pause
    exit /b 1
)

echo  [1/2] Instalare dependente...
pip install -r requirements.txt > nul 2>&1
echo  [2/2] Pornire server...
echo.
echo  Aplicatia va fi deschisa automat in browser.
echo  Inchideti aceasta fereastra pentru a opri aplicatia.
echo.

REM Open browser after 3 seconds (while server starts)
start /min cmd /c "timeout /t 3 /nobreak > nul && start http://localhost:5000"

python app.py
pause
