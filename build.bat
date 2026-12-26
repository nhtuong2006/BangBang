@echo off
rem Dong goi game thanh .exe: bam dup file nay, xong thi lay dist\BangBang.zip gui ban be.
rem Phan viec chinh nam trong tools\build_exe.py. Them "nopause" de chay tu script.
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "VENV=.venv-build\Scripts\python.exe"

if exist "%VENV%" goto install
echo [1/3] Tao moi truong rieng .venv-build ...
rem pygame 2.6.1 chi co san cho Python 3.9 - 3.13, nen khong dung bua ban moi nhat tren may
for %%V in (3.12 3.13 3.11 3.10 3.9) do (
    if not exist "%VENV%" py -%%V -m venv .venv-build >nul 2>nul
)
if exist "%VENV%" goto install
python -c "import sys; sys.exit(not (3, 9) <= sys.version_info[:2] <= (3, 13))" >nul 2>nul
if errorlevel 1 (
    echo Khong tim thay Python 3.9 - 3.13. Hay cai Python 3.12 tu python.org roi chay lai.
    goto failed
)
python -m venv .venv-build
if errorlevel 1 goto failed

:install
echo [2/3] Cai pygame va PyInstaller vao .venv-build ...
"%VENV%" -m pip install --quiet --disable-pip-version-check -r requirements.txt "pyinstaller>=6.10,<7"
if errorlevel 1 goto failed

echo [3/3] Dong goi ...
"%VENV%" tools\build_exe.py
if errorlevel 1 goto failed
if /i not "%~1"=="nopause" pause
exit /b 0

:failed
echo.
echo DONG GOI KHONG THANH CONG, xem loi o tren.
if /i not "%~1"=="nopause" pause
exit /b 1
