@echo off
chcp 65001 >nul
title He thong on luyen cho sinh vien tich hop AI
echo ================================================
echo   He thong on luyen cho sinh vien tich hop AI
echo ================================================
echo.

rem --- [0/3] Tu do ban Python co tren may ---
set PY=
py -3.11 -c "import sys" >nul 2>&1 && set PY=py -3.11
if not defined PY py -3 -c "import sys" >nul 2>&1 && set PY=py -3
if not defined PY python -c "import sys" >nul 2>&1 && set PY=python
if not defined PY (
  echo [LOI] Khong tim thay Python tren may nay.
  echo       Hay cai Python 3.11 tai https://www.python.org/downloads/
  echo       va nho tich chon "Add python.exe to PATH" khi cai.
  pause
  exit /b 1
)
echo Dung trinh thong dich: %PY%
echo.

echo [1/3] Cai thu vien...
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo [LOI] Cai thu vien that bai. Kiem tra ket noi mang roi chay lai.
  pause
  exit /b 1
)
cd backend
echo.
echo [2/3] Nhap du lieu mau (bo qua neu da co)...
%PY% seed.py
echo.
echo [3/3] Khoi dong server...
echo.
echo   Mo trinh duyet: http://127.0.0.1:8000
echo   Khoa API doc tu tep .env o thu muc goc
echo   Nhan Ctrl+C de dung server
echo.
%PY% -m uvicorn main:app --reload
pause
