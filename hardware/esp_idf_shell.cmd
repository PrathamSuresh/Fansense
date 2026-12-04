@echo off
rem Run from PowerShell with: cmd.exe /k .\hardware\esp_idf_shell.cmd
rem Override these variables before calling if ESP-IDF is installed elsewhere.
if not defined IDF_TOOLS_PATH set "IDF_TOOLS_PATH=D:\Espressif"
if not defined FANSENSE_IDF_PATH set "FANSENSE_IDF_PATH=%IDF_TOOLS_PATH%\frameworks\esp-idf-v5.5.6"
if not defined FANSENSE_IDF_PYTHON_ENV set "FANSENSE_IDF_PYTHON_ENV=%IDF_TOOLS_PATH%\python_env\idf5.5_py3.11_env"
if not exist "%FANSENSE_IDF_PATH%\export.bat" (
    echo ESP-IDF export.bat not found. Set FANSENSE_IDF_PATH to your ESP-IDF folder.
    exit /b 1
)
if not exist "%FANSENSE_IDF_PYTHON_ENV%\Scripts\python.exe" (
    echo Python environment not found. Set FANSENSE_IDF_PYTHON_ENV to your ESP-IDF Python environment.
    exit /b 1
)
set "IDF_PYTHON_ENV_PATH=%FANSENSE_IDF_PYTHON_ENV%"
set "PATH=%FANSENSE_IDF_PYTHON_ENV%\Scripts;%IDF_TOOLS_PATH%\tools\idf-git\2.44.0\cmd;%PATH%"
doskey idf.py=
call "%FANSENSE_IDF_PATH%\export.bat"
if errorlevel 1 exit /b 1
cd /d "%~dp0firmware\esp32s3_csi"
echo FanSense firmware folder: %CD%
echo Run idf.py --version to verify the environment.
