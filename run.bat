@echo off
REM 建立虛擬環境並安裝依賴
python -m venv venv
call venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt

REM 啟動程式（你的主程式為 main_app.py）
python main_app.py

pause
