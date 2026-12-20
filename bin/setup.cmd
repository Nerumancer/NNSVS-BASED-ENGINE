@echo off
rem Create the private Python environment and install the engine packages.
setlocal EnableExtensions
set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"
set "VENV=%ROOT%\venv"
set "VPY=%VENV%\Scripts\python.exe"
set "TOOLS=%ROOT%\tools"

rem Use the environment when it was built from the current package list.
if not exist "%VPY%" goto setup
fc /b "%ROOT%\requirements.txt" "%VENV%\.requirements.txt" >nul 2>nul || goto setup
fc /b "%ROOT%\engine-version.txt" "%VENV%\.engine-version.txt" >nul 2>nul || goto setup
exit /b 0

:setup
set "UV="
if exist "%TOOLS%\uv\uv.exe" set "UV=%TOOLS%\uv\uv.exe"
if not defined UV if exist "%TOOLS%\uv-bin\uv.exe" set "UV=%TOOLS%\uv-bin\uv.exe"
if not defined UV (
  for /f "delims=" %%U in ('where uv 2^>nul') do if not defined UV set "UV=%%U"
)
if not defined UV (
  echo [engine] uv is not installed; downloading the uv package manager...
  set "UV_INSTALL_DIR=%TOOLS%\uv"
  set "UV_NO_MODIFY_PATH=1"
  powershell -NoProfile -ExecutionPolicy ByPass -Command "irm https://astral.sh/uv/install.ps1 | iex"
  if errorlevel 1 (
    echo [engine] could not download uv; check your internet connection
    exit /b 1
  )
  if exist "%TOOLS%\uv\uv.exe" set "UV=%TOOLS%\uv\uv.exe"
)
if not defined UV (
  echo [engine] uv was installed but was not found
  exit /b 1
)
if not exist "%VPY%" (
  echo [engine] creating the Python 3.12 environment ^(first run only^)...
  set "UV_PYTHON_INSTALL_DIR=%TOOLS%\python"
  "%UV%" venv --python 3.12 "%VENV%"
  if errorlevel 1 exit /b 1
)
echo [engine] installing engine packages ^(first run takes a few minutes^)...
"%UV%" pip install --python "%VPY%" --index-url https://download.pytorch.org/whl/cpu "torch==2.16.0"
if errorlevel 1 exit /b 1
"%UV%" pip install --python "%VPY%" -r "%ROOT%\requirements.txt"
if errorlevel 1 exit /b 1
copy /Y "%ROOT%\requirements.txt" "%VENV%\.requirements.txt" >nul
copy /Y "%ROOT%\engine-version.txt" "%VENV%\.engine-version.txt" >nul
echo [engine] setup complete.
exit /b 0
