@echo off
rem ---------------------------------------------------------------------------
rem  AI Prompt Manager V0.1.0 - one-click launcher (double-click this file)
rem
rem    * first run        : starts the service + dedicated Edge app window
rem    * running already  : only activates / re-opens that app window
rem                         (no second service, no second window)
rem    * to stop          : double-click stop.bat
rem
rem  This file immediately hands off to a GUI-subsystem host, so no console
rem  window is created for the service and repeated double-clicks never leave an
rem  extra CMD window behind. All checks and error dialogs live in the launcher;
rem  progress is written to data\launcher.log.
rem ---------------------------------------------------------------------------
cd /d "%~dp0"
wscript.exe //nologo "scripts\start-hidden.vbs"
exit /b 0
