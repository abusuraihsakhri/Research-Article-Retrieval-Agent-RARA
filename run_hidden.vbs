Option Explicit
Dim shell, fso, root, pythonExe, command
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(WScript.ScriptFullName)
pythonExe = root & "\.venv\Scripts\pythonw.exe"
If Not fso.FileExists(pythonExe) Then
  pythonExe = root & "\.venv\Scripts\python.exe"
End If
If Not fso.FileExists(pythonExe) Then
  MsgBox "Python environment not found. Run install.bat first.", 48, "Research Article Retrieval Agent (RARA)"
  WScript.Quit 1
End If
command = """" & pythonExe & """ -m app.gui"
shell.CurrentDirectory = root
' Run waits for the GUI process and exits automatically when it closes.
shell.Run command, 0, True
