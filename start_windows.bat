@echo off
setlocal
cd /d "%~dp0"
where pyw >nul 2>nul
if not errorlevel 1 (
    start "" pyw -3 "%~dp0chapter_paste.py" %*
    exit /b 0
)
for /f "delims=" %%P in ('where pythonw.exe 2^>nul') do (
    echo %%P | find /i "\Microsoft\WindowsApps\" >nul
    if errorlevel 1 (
        start "" "%%P" "%~dp0chapter_paste.py" %*
        exit /b 0
    )
)
where py >nul 2>nul
if not errorlevel 1 (
    start "" py -3 "%~dp0chapter_paste.py" %*
    exit /b 0
)
for /f "delims=" %%P in ('where python.exe 2^>nul') do (
    echo %%P | find /i "\Microsoft\WindowsApps\" >nul
    if errorlevel 1 (
        "%%P" "%~dp0chapter_paste.py" %*
        exit /b %errorlevel%
    )
)
echo Python 3 was not found. Install Python 3.8 or later and enable tkinter.
pause
exit /b 1
