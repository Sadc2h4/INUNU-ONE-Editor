@echo off
setlocal

set "TOOL_ROOT=%~dp0"
for %%I in ("%TOOL_ROOT%.") do set "TOOL_ROOT=%%~fI\"
if /i "%TOOL_ROOT:~-7%"=="_tools\" (
    for %%I in ("%TOOL_ROOT%..") do set "APP_ROOT=%%~fI\"
) else (
    set "APP_ROOT=%TOOL_ROOT%"
)
set "ACTION=%~1"
set "TCL_LIBRARY="
set "TK_LIBRARY="
set "TCLLIBPATH="
set "TCL_LIBRARY_PATH="
set "TK_LIBRARY_PATH="

if "%ACTION%"=="" set "ACTION=check"

call :SETUP_ROOT
if errorlevel 1 (
    pause
    exit /b 1
)

call :SETUP_PYTHON
if errorlevel 1 (
    pause
    exit /b 1
)

cd /d "%ROOT%"

if /i "%ACTION%"=="check" goto CHECK
if /i "%ACTION%"=="build" goto BUILD
if /i "%ACTION%"=="extract" goto EXTRACT
if /i "%ACTION%"=="species" goto SPECIES
if /i "%ACTION%"=="shell" goto SHELL
if /i "%ACTION%"=="folder" goto FOLDER
if /i "%ACTION%"=="csv_export" goto CSV_EXPORT
if /i "%ACTION%"=="bulk_edit" goto BULK_EDIT
if /i "%ACTION%"=="tsv_editor" goto TSV_EDITOR

echo Unknown action: %ACTION%
echo.
pause
exit /b 1

:SETUP_ROOT
if defined DPE_PROJECT_ROOT (
    for %%I in ("%DPE_PROJECT_ROOT%") do set "ROOT=%%~fI\"
) else (
    for %%I in ("%APP_ROOT%..") do set "ROOT=%%~fI\"
)

if not exist "%ROOT%include\species.h" (
    echo DPE root is invalid.
    echo Required file was not found:
    echo %ROOT%include\species.h
    echo.
    echo Set DPE_PROJECT_ROOT to the DPE root folder or select it from INUNU One Editor.
    echo.
    exit /b 1
)

if not exist "%ROOT%scripts" (
    echo DPE root is invalid.
    echo Required folder was not found:
    echo %ROOT%scripts
    echo.
    exit /b 1
)
exit /b 0

:SETUP_PYTHON
set "PYTHON_EXE="

if defined DPE_PYTHON (
    if exist "%DPE_PYTHON%" set "PYTHON_EXE=%DPE_PYTHON%"
)

if not defined PYTHON_EXE (
    if exist "%APP_ROOT%python37\python.exe" set "PYTHON_EXE=%APP_ROOT%python37\python.exe"
)

if not defined PYTHON_EXE (
    if exist "%APP_ROOT%.python37\python.exe" set "PYTHON_EXE=%APP_ROOT%.python37\python.exe"
)

if not defined PYTHON_EXE (
    for %%P in (
        "%LOCALAPPDATA%\Programs\Python\Python37\python.exe"
        "%USERPROFILE%\Python376\python.exe"
        "%USERPROFILE%\Python37\python.exe"
        "C:\Python37\python.exe"
    ) do (
        if not defined PYTHON_EXE if exist %%~P set "PYTHON_EXE=%%~P"
    )
)

if not defined PYTHON_EXE (
    for /f "delims=" %%P in ('where python 2^>nul') do (
        if not defined PYTHON_EXE set "PYTHON_EXE=%%P"
    )
)

if not defined PYTHON_EXE (
    echo Python was not found.
    echo.
    echo Recommended options:
    echo 1. Put portable Python 3.7 in "%APP_ROOT%python37"
    echo 2. Set DPE_PYTHON to a python.exe path
    echo 3. Install Python 3.7 and add it to PATH
    echo.
    exit /b 1
)

for %%I in ("%PYTHON_EXE%") do (
    set "PYTHON_DIR=%%~dpI"
)
set "PATH=%PYTHON_DIR%;%PYTHON_DIR%Scripts;%PATH%"
"%PYTHON_EXE%" -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 7) else 1)" >nul 2>nul
if errorlevel 1 (
    echo Warning: This project expects Python 3.7.x.
    echo Selected Python:
    "%PYTHON_EXE%" --version
    echo.
)
exit /b 0

:CHECK
echo ==============================
echo DPE environment check
echo ==============================
echo Target DPE Root:
echo %CD%
echo.
"%PYTHON_EXE%" --version
echo %PYTHON_EXE%
echo.
where arm-none-eabi-gcc
echo.
if exist "BPRJ0.gba" (
    echo ROM found: BPRJ0.gba
) else (
    echo ROM missing: BPRJ0.gba
)
if exist "scripts\make.py" (
    echo Build script found: scripts\make.py
) else (
    echo Build script missing: scripts\make.py
)
if exist "test.gba" (
    echo Existing output found: test.gba
) else (
    echo Existing output not found: test.gba
)
echo.
pause
exit /b 0

:BUILD
echo ==============================
echo Build DPE
echo ==============================
"%PYTHON_EXE%" --version
echo.
if not exist "BPRJ0.gba" (
    echo Error: BPRJ0.gba was not found in this folder.
    echo %CD%
    echo.
    pause
    exit /b 1
)
"%PYTHON_EXE%" scripts\make.py
echo.
if exist "test.gba" (
    echo Success: test.gba was created or updated.
    dir test.gba
) else (
    echo Build finished without test.gba. Check the messages above.
)
echo.
pause
exit /b 0

:EXTRACT
echo ==============================
echo Run data extractor
echo ==============================
"%PYTHON_EXE%" --version
echo.
"%PYTHON_EXE%" scripts\data_extractor.py
echo.
pause
exit /b 0

:SPECIES
"%PYTHON_EXE%" "%TOOL_ROOT%dpe_species_tool.py"
if errorlevel 1 goto TOOL_FAILED
exit /b 0

:CSV_EXPORT
"%PYTHON_EXE%" "%TOOL_ROOT%dpe_csv_export.py"
if errorlevel 1 goto TOOL_FAILED
exit /b 0

:BULK_EDIT
"%PYTHON_EXE%" "%TOOL_ROOT%dpe_bulk_edit.py"
if errorlevel 1 goto TOOL_FAILED
exit /b 0

:TSV_EDITOR
"%PYTHON_EXE%" "%TOOL_ROOT%dpe_tsv_editor.py"
if errorlevel 1 goto TOOL_FAILED
exit /b 0

:TOOL_FAILED
echo.
echo Tool failed. Check the error message above.
echo Target DPE Root:
echo %ROOT%
echo.
echo Python:
echo %PYTHON_EXE%
echo.
pause
exit /b 1

:SHELL
title INUNU One Editor Python 3.7.6 Command Prompt
echo ==============================
echo INUNU One Editor Python 3.7.6 shell
echo ==============================
"%PYTHON_EXE%" --version
echo %PYTHON_EXE%
echo.
"%ComSpec%" /k
exit /b 0

:FOLDER
start "" "%ROOT%"
exit /b 0
