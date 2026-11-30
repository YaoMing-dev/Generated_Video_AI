@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul || (echo Chua cai Python. Tai tai https://www.python.org/downloads/ va tick "Add python.exe to PATH". & pause & exit /b 1)
if not exist .venv (
  echo Dang tao moi truong lan dau, cho mot chut...
  python -m venv .venv || (pause & exit /b 1)
)
call .venv\Scripts\activate.bat
echo Dang kiem tra thu vien...
python -m pip install -q --disable-pip-version-check -r requirements.txt || (echo Cai thu vien that bai. & pause & exit /b 1)
python -m gfa web
pause
