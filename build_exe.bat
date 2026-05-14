@echo off
setlocal

for %%I in ("%~dp0.") do set "APP_ROOT=%%~fI"
set "APP_NAME=INUNU One Editor"
set "ICON_FILE=%APP_ROOT%\_tools\Inunuwan.ico"
set "ENTRY_FILE=%APP_ROOT%\DPE_Tool_UI.py"
set "REQ_FILE=%APP_ROOT%\_tools\requirements.txt"
set "VENDOR_DIR=%APP_ROOT%\_tools\_vendor"

set "PYTHON_EXE="
if defined DPE_PYTHON if exist "%DPE_PYTHON%" set "PYTHON_EXE=%DPE_PYTHON%"
if not defined PYTHON_EXE if exist "%APP_ROOT%\python37\python.exe" set "PYTHON_EXE=%APP_ROOT%\python37\python.exe"
if not defined PYTHON_EXE if exist "%APP_ROOT%\.python37\python.exe" set "PYTHON_EXE=%APP_ROOT%\.python37\python.exe"
if not defined PYTHON_EXE if exist "%LOCALAPPDATA%\Programs\Python\Python37\python.exe" set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python37\python.exe"
if not defined PYTHON_EXE if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
if not defined PYTHON_EXE if exist "%USERPROFILE%\Python37\python.exe" set "PYTHON_EXE=%USERPROFILE%\Python37\python.exe"
if not defined PYTHON_EXE for /f "delims=" %%P in ('where python 2^>nul') do if not defined PYTHON_EXE set "PYTHON_EXE=%%P"

if not defined PYTHON_EXE (
    echo Python was not found.
    echo Set DPE_PYTHON or place python37\python.exe under DPE_Tool.
    echo.
    pause
    exit /b 1
)

if not exist "%ENTRY_FILE%" (
    echo Entry file not found: %ENTRY_FILE%
    echo.
    pause
    exit /b 1
)

if not exist "%ICON_FILE%" (
    echo Icon file not found: %ICON_FILE%
    echo.
    pause
    exit /b 1
)

"%PYTHON_EXE%" -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
    echo PyInstaller is not installed for:
    echo %PYTHON_EXE%
    echo.
    echo Install example:
    echo   "%PYTHON_EXE%" -m pip install pyinstaller
    echo.
    pause
    exit /b 1
)

if exist "%REQ_FILE%" (
    echo Installing tool dependencies into _tools\_vendor ...
    if not exist "%VENDOR_DIR%" mkdir "%VENDOR_DIR%"
    "%PYTHON_EXE%" -m pip install --upgrade --target "%VENDOR_DIR%" -r "%REQ_FILE%"
    if errorlevel 1 (
        echo.
        echo Dependency install failed.
        echo Python:
        echo %PYTHON_EXE%
        echo.
        echo Try manually:
        echo   "%PYTHON_EXE%" -m pip install --upgrade --target "%VENDOR_DIR%" -r "%REQ_FILE%"
        echo.
        pause
        exit /b 1
    )
)

echo Building %APP_NAME%.exe ...
echo Using Python: %PYTHON_EXE%
"%PYTHON_EXE%" -m PyInstaller --noconfirm --clean --onefile --noconsole --name "%APP_NAME%" --icon "%ICON_FILE%" --distpath "%APP_ROOT%\dist" --workpath "%APP_ROOT%\build" --specpath "%APP_ROOT%" "%ENTRY_FILE%"

if errorlevel 1 (
    echo.
    echo Build failed.
    pause
    exit /b 1
)

copy /Y "%APP_ROOT%\dist\%APP_NAME%.exe" "%APP_ROOT%\%APP_NAME%.exe" >nul
echo.
echo Build completed:
echo %APP_ROOT%\%APP_NAME%.exe
echo.
pause
