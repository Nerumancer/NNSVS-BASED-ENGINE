@echo off
rem MusicXML to HTS labels, with the command line Neutron expects from NEUTRINO.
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
"%ROOT%\venv\Scripts\python.exe" -m nnsvs_engine.musicxml2label %*
exit /b %ERRORLEVEL%
