' ---------------------------------------------------------------------------
'  AI Prompt Manager V0.1.0 - hidden launcher
'
'  start.bat hands off to this file, which runs scripts/launch.mjs with no
'  console window (wscript is a GUI-subsystem host). That keeps repeated
'  double-clicks of start.bat from leaving an extra CMD window on screen.
'
'  The launcher decides whether to start a service or only activate the
'  existing app window, and writes progress to data\launcher.log.
' ---------------------------------------------------------------------------
Option Explicit

Dim shell, fso, root, command, exitCode

Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' scripts\start-hidden.vbs -> project root
root = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
shell.CurrentDirectory = root

' 1. Node.js must be available (hidden, wait for the result).
exitCode = shell.Run("cmd /c node --version >nul 2>nul", 0, True)
If exitCode <> 0 Then
  MsgBox "Node.js not found in PATH." & vbCrLf & vbCrLf & _
         "Please install Node.js 22.5 or newer from https://nodejs.org/ and try again.", _
         vbOKOnly + vbExclamation, "AI Prompt Manager"
  WScript.Quit 1
End If

' 2. Dependencies must be installed.
If Not fso.FolderExists(root & "\node_modules") Then
  MsgBox "node_modules not found." & vbCrLf & vbCrLf & _
         "Open a terminal in the project folder and run:  npm install", _
         vbOKOnly + vbExclamation, "AI Prompt Manager"
  WScript.Quit 1
End If

' 3. Tell the launcher to detach the service and stay silent.
shell.Environment("PROCESS")("APM_DETACH") = "1"

command = "node """ & root & "\scripts\launch.mjs"""
' 0 = hidden window, False = do not wait (start.bat should return immediately)
shell.Run command, 0, False
