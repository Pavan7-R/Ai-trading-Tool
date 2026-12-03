@echo off
title AI TradePro - Trading Dashboard
color 0A
echo.
echo  ============================================
echo    ^>^>  AI TradePro - AI Trading Dashboard
echo  ============================================
echo.
echo  [1/2] Installing Python dependencies...
pip install -r requirements.txt --quiet
echo.
echo  [2/2] Starting server...
echo  Open browser: http://localhost:5000
echo  Press Ctrl+C to stop.
echo.
python app.py
pause
