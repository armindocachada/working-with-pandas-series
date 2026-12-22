@echo off
setlocal
set "BLENDER=C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
if not exist "%BLENDER%" (
  echo Blender 5.3 was not found in Program Files.
  pause
  exit /b 1
)
start "Virtual Wind Tunnel" "%BLENDER%" --factory-startup -noaudio --python "%~dp0setup_lab.py"
