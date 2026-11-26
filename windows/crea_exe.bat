@echo off
setlocal
title Testo Mutante - creazione EXE
cd /d "%~dp0.."
set "RADICE=%CD%"
echo Installo/aggiorno le librerie...
python -m pip install --upgrade -r requirements.txt pyinstaller || goto errore
echo.
echo Creo l'EXE portatile...
python -m PyInstaller --noconfirm --clean --onefile --windowed --name TestoMutante --icon "%RADICE%\windows\icona.ico" --add-data "%RADICE%\windows\icona.ico;." --paths "%RADICE%\src" --collect-all customtkinter --distpath "%RADICE%\dist" --workpath "%RADICE%\build" --specpath "%RADICE%\build" "%RADICE%\src\testo_mutante.py" || goto errore
powershell -NoProfile -Command "$h=(Get-FileHash -Algorithm SHA256 'dist\TestoMutante.exe').Hash.ToLower(); Set-Content -Encoding ascii 'dist\TestoMutante.exe.sha256.txt' ($h + '  TestoMutante.exe')" || goto errore
echo.
echo FATTO: dist\TestoMutante.exe
type dist\TestoMutante.exe.sha256.txt
if /i not "%~1"=="nopausa" pause
exit /b 0
:errore
echo.
echo ERRORE: controlla che Python sia installato e nel PATH.
if /i not "%~1"=="nopausa" pause
exit /b 1
