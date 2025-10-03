REM Set the path to the Python executable in the subdirectory
set PYTHON_PATH=%~dp0python3.13.5\python.exe

REM Check if the Python executable exists
if not exist "%PYTHON_PATH%" (
    echo Python not found at: %PYTHON_PATH%
    exit /b 1
)

REM Use the specified Python to print the version
"%PYTHON_PATH%" mri_scan_processing.py

