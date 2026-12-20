@echo off
rem NNSVS-based engine renderer with a NEUTRINO-compatible command line.
setlocal EnableExtensions
set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"
if "%1"=="--setup" (
  call "%~dp0setup.cmd"
  exit /b %ERRORLEVEL%
)
call "%~dp0setup.cmd"
if errorlevel 1 exit /b 1
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PYTHONPATH=%ROOT%;%ROOT%\vendor;%PYTHONPATH%"
"%ROOT%\venv\Scripts\python.exe" -m nnsvs_engine.neutrino %*
exit /b %ERRORLEVEL%
