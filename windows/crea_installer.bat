@echo off
setlocal
title Testo Mutante - creazione installer
call "%~dp0crea_exe.bat" nopausa
if errorlevel 1 goto errore
cd /d "%~dp0.."
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC goto senzainno
echo.
echo Creo l'installer...
"%ISCC%" "windows\installer.iss" || goto errore
for %%F in (dist\TestoMutante_Setup_*.exe) do powershell -NoProfile -Command "$h=(Get-FileHash -Algorithm SHA256 '%%F').Hash.ToLower(); Set-Content -Encoding ascii '%%F.sha256.txt' ($h + '  %%~nxF')"
echo.
echo FATTO: installer nella cartella dist
dir /b dist\TestoMutante_Setup_*
pause
exit /b 0
:senzainno
echo.
echo Inno Setup 6 non e' installato. Scaricalo da https://jrsoftware.org/isdl.php
echo oppure, da un prompt: winget install JRSoftware.InnoSetup
echo L'EXE portatile e' comunque pronto in dist\TestoMutante.exe
pause
exit /b 1
:errore
echo.
echo ERRORE durante la creazione.
pause
exit /b 1
