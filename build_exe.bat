@echo off
chcp 65001 >nul
echo ============================================
echo   Car Controller - Build EXE cho Windows
echo ============================================
echo.

:: Kiểm tra Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [LOI] Khong tim thay Python. Hay cai Python 3.10 hoac 3.11 truoc.
    echo      Tai tai: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/3] Cai dat thu vien can thiet...
pip install --upgrade pip >nul
pip install opencv-python mediapipe requests pyinstaller >nul
if errorlevel 1 (
    echo [LOI] Cai dat thu vien that bai.
    pause
    exit /b 1
)
echo       OK.

echo.
echo [2/3] Build CarController.exe (GUI dieu khien)...
echo       ~15MB - chi mot file duy nhat.
pyinstaller ^
    --onefile ^
    --noconsole ^
    --name CarController ^
    --distpath dist ^
    --workpath build ^
    --clean ^
    --hidden-import tkinter ^
    --hidden-import tkinter.font ^
    gui.py
if errorlevel 1 (
    echo [LOI] Build CarController that bai.
    pause
    exit /b 1
)
echo       OK.

echo.
echo [3/3] Build HandControl.exe (Dieu khien bang cu chi tay)...
echo       ~500MB - can vai giay de giai nen khi chay lan dau.
pyinstaller ^
    --onefile ^
    --noconsole ^
    --name HandControl ^
    --distpath dist ^
    --workpath build ^
    --clean ^
    --collect-all mediapipe ^
    --collect-all cv2 ^
    --hidden-import requests ^
    --add-data "hand_landmarker.task;." ^
    hand_control.py
if errorlevel 1 (
    echo [LOI] Build HandControl that bai.
    pause
    exit /b 1
)
echo       OK.

echo.
echo ============================================
echo   BUILD THANH CONG!
echo ============================================
echo.
echo   Ket qua:
echo     dist\CarController.exe   <- GUI dieu khien (~15 MB)
echo     dist\HandControl.exe     <- Dieu khien bang tay (~500 MB)
echo.
echo   Chi can copy FILE .EXE sang may khac la chay duoc,
echo   khong can cai Python hay thu vien gi them.
echo ============================================
pause
