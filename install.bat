@echo off
title RoFormer Stem Splitter - Install
echo Memeriksa Python...
python --version || (echo Python tidak ditemukan. Install Python 3.11/3.12 dari python.org dan centang "Add to PATH". & pause & exit /b 1)
echo Menginstall audio-separator (PyTorch CPU, bisa beberapa menit)...
python -m pip install --upgrade pip
python -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 (echo Instalasi gagal. Coba jalankan lagi sebagai Administrator. & pause & exit /b 1)
echo.
echo Instalasi selesai! Jalankan RoFormer-Stem-Splitter.bat
echo Membuat shortcut Desktop...
powershell -Command "$s=(New-Object -COM WScript.Shell).CreateShortcut('%USERPROFILE%\Desktop\RoFormer Stem Splitter.lnk'); $s.TargetPath='%~dp0RoFormer-Stem-Splitter.bat'; $s.WorkingDirectory='%~dp0'; $s.Save()"
pause
